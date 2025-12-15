# ats_resume_optimizer.py - LOCAL AI RESUME OPTIMIZER (2025 Edition)
# Unlimited - Private - No Internet/API Needed - Powered by Ollama
# By Kade Meyer

import os
import sys
import time
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from PyPDF2 import PdfReader
import ollama
import json
import re
from copy import deepcopy

# ============================================================================
# CONFIGURATION
# ============================================================================

DEFAULT_MODEL = "qwen2.5:7b"  # 7B is ~2x faster than 14B with similar quality
MAX_RETRIES = 2
RETRY_DELAY = 1
AI_TIMEOUT = 180  # 3 minutes timeout
NUM_PREDICT = 2000  # Reduced for speed - still enough for good output

# Color scheme
COLORS = {
    "bg": "#1a1a2e",
    "surface": "#16213e",
    "primary": "#0f3460",
    "accent": "#e94560",
    "text": "#eaeaea",
    "text_dim": "#a0a0a0",
    "success": "#00d26a",
    "warning": "#ffc107",
    "error": "#dc3545"
}

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_available_models():
    """Get list of available Ollama models."""
    try:
        result = ollama.list()
        models = result.get('models', [])
        if hasattr(result, 'models'):
            models = result.models
        model_names = []
        for m in models:
            if hasattr(m, 'model'):
                model_names.append(m.model)
            elif isinstance(m, dict):
                model_names.append(m.get('name', m.get('model', '')))
        return model_names
    except Exception:
        return []


def check_ollama_connection(model_name=None):
    """Verify Ollama is running and model is available."""
    try:
        model_names = get_available_models()
        if not model_names:
            return False, "No models available", []

        if model_name:
            # Check if specified model is available
            model_available = any(model_name.split(':')[0] in name for name in model_names)
            if not model_available:
                return False, f"Model '{model_name}' not found", model_names

        return True, "Connected", model_names
    except Exception as e:
        return False, f"Ollama not running: {str(e)}", []


def extract_text_from_pdf(path):
    """Extract text from PDF with improved handling."""
    try:
        with open(path, 'rb') as f:
            reader = PdfReader(f)
            text_parts = []
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
            return "\n\n".join(text_parts)
    except Exception as e:
        raise ValueError(f"Failed to read PDF: {str(e)}")


def extract_text_from_docx(path):
    """Extract text from DOCX preserving structure."""
    try:
        doc = docx.Document(path)
        text_parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        # Also extract from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    text_parts.append(row_text)
        return "\n".join(text_parts)
    except Exception as e:
        raise ValueError(f"Failed to read DOCX: {str(e)}")


def extract_resume_text(path):
    """Extract text from resume file."""
    ext = os.path.splitext(path)[1].lower()
    if ext == '.pdf':
        return extract_text_from_pdf(path)
    elif ext == '.docx':
        return extract_text_from_docx(path)
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def parse_json_response(text):
    """Robustly parse JSON from AI response."""
    original_text = text

    # Remove markdown code blocks (multiple patterns)
    text = re.sub(r'```json\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find the outermost JSON object
    # Find the first { and last }
    start_idx = text.find('{')
    end_idx = text.rfind('}')
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        json_text = text[start_idx:end_idx + 1]
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            pass

        # Try fixing common issues on extracted JSON
        fixed = json_text

        # Fix trailing commas before } or ]
        fixed = re.sub(r',\s*}', '}', fixed)
        fixed = re.sub(r',\s*]', ']', fixed)

        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass

        # Fix single quotes to double quotes
        fixed = fixed.replace("'", '"')
        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass

        # Fix unescaped newlines in strings
        fixed = re.sub(r'(?<!\\)\n(?!["\s\]}])', '\\n', json_text)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass

    # Try to find JSON array
    start_idx = text.find('[')
    end_idx = text.rfind(']')
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        try:
            return json.loads(text[start_idx:end_idx + 1])
        except json.JSONDecodeError:
            pass

    # Last resort: try to extract key-value pairs manually
    result = {}
    patterns = [
        (r'"match_score"\s*:\s*(\d+)', 'match_score', int),
        (r'"summary"\s*:\s*"([^"]*)"', 'summary', str),
    ]
    for pattern, key, converter in patterns:
        match = re.search(pattern, original_text)
        if match:
            try:
                result[key] = converter(match.group(1))
            except (ValueError, IndexError):
                pass

    if result:
        # Try to extract arrays
        for key in ['matched_keywords', 'missing_keywords', 'strength_areas', 'gap_areas', 'ats_issues']:
            array_match = re.search(rf'"{key}"\s*:\s*\[(.*?)\]', original_text, re.DOTALL)
            if array_match:
                items = re.findall(r'"([^"]+)"', array_match.group(1))
                result[key] = items

        if 'match_score' in result or 'summary' in result:
            return result

    raise ValueError(f"Could not parse JSON from AI response. Response was: {original_text[:500]}...")


def call_ollama_with_retry(prompt, model=DEFAULT_MODEL, max_retries=MAX_RETRIES, progress_callback=None):
    """Call Ollama with retry logic and proper error handling."""
    last_error = None

    for attempt in range(max_retries):
        try:
            if progress_callback:
                if attempt == 0:
                    progress_callback(f"AI processing with {model}...")
                else:
                    progress_callback(f"Retry attempt {attempt + 1}/{max_retries}...")

            response = ollama.generate(
                model=model,
                prompt=prompt,
                options={
                    "temperature": 0.2,  # Lower temperature for more consistent JSON
                    "num_predict": NUM_PREDICT,
                    "top_p": 0.9,
                    "repeat_penalty": 1.1
                }
            )

            result = response.get('response', '')
            if hasattr(response, 'response'):
                result = response.response

            if not result or len(result.strip()) < 10:
                raise ValueError("Empty or too short response from AI")

            return result.strip()

        except Exception as e:
            last_error = e
            error_str = str(e).lower()

            # Check for specific recoverable errors
            if 'connection' in error_str or 'timeout' in error_str:
                if progress_callback:
                    progress_callback(f"Connection issue, retrying in {RETRY_DELAY}s...")

            if attempt < max_retries - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))  # Exponential backoff

    raise RuntimeError(f"AI call failed after {max_retries} attempts: {last_error}")


# ============================================================================
# AI ANALYSIS PROMPTS
# ============================================================================

ANALYSIS_PROMPT = """Analyze resume vs job. Return JSON only.

JOB: {job_desc}

RESUME: {resume_text}

Return this exact JSON structure:
{{"match_score":75,"matched_keywords":["kw1","kw2","kw3","kw4","kw5"],"missing_keywords":["kw1","kw2","kw3","kw4","kw5","kw6","kw7","kw8"],"strength_areas":["strength1","strength2"],"gap_areas":["gap1","gap2"],"ats_issues":[],"summary":"2 sentence assessment"}}

JSON:"""

OPTIMIZATION_PROMPT = """Optimize resume for this job. Return JSON only.

JOB: {job_desc}

RESUME: {resume_text}

ADD KEYWORDS: {missing_keywords}

Return JSON:
{{"professional_summary":"3 sentence summary","optimized_experience":[{{"original":"old text","optimized":"new text with metrics","keywords_added":["kw1"]}}],"skills_section":{{"technical":["skill1","skill2"],"soft_skills":["skill1"],"tools":["tool1"]}},"additional_suggestions":["tip1","tip2"]}}

Rules: Use action verbs, add metrics (X%, $X), include missing keywords naturally. Give 4-6 optimized bullets.

JSON:"""


# ============================================================================
# MODERN GUI APPLICATION
# ============================================================================

class ModernButton(tk.Button):
    """Custom styled button."""
    def __init__(self, parent, text, command=None, style="primary", **kwargs):
        colors = {
            "primary": (COLORS["accent"], "#ff6b8a", "white"),
            "secondary": (COLORS["primary"], COLORS["surface"], COLORS["text"]),
            "success": (COLORS["success"], "#00ff7f", "white")
        }
        bg, hover, fg = colors.get(style, colors["primary"])

        super().__init__(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            relief=tk.FLAT,
            cursor="hand2",
            font=("Segoe UI", 11, "bold"),
            padx=20,
            pady=10,
            **kwargs
        )

        self.default_bg = bg
        self.hover_bg = hover
        self.bind("<Enter>", lambda e: self.config(bg=self.hover_bg))
        self.bind("<Leave>", lambda e: self.config(bg=self.default_bg))


class ATSOptimizerApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AI Resume Optimizer - Local & Private")
        self.root.geometry("1100x800")
        self.root.minsize(900, 700)
        self.root.configure(bg=COLORS["bg"])

        # Data
        self.job_description = ""
        self.resume_path = ""
        self.resume_text = ""
        self.analysis_result = None
        self.optimization_result = None
        self.available_models = []
        self.selected_model = tk.StringVar(value=DEFAULT_MODEL)
        self.is_processing = False

        # Set up styles
        self.setup_styles()

        # Build UI
        self.create_header()
        self.create_main_content()
        self.create_footer()

        # Check Ollama on startup
        self.root.after(500, self.check_connection)

    def setup_styles(self):
        """Configure ttk styles."""
        style = ttk.Style()
        style.theme_use('clam')

        style.configure("TFrame", background=COLORS["bg"])
        style.configure("Surface.TFrame", background=COLORS["surface"])
        style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"], font=("Segoe UI", 11))
        style.configure("Header.TLabel", font=("Segoe UI", 24, "bold"), foreground=COLORS["accent"])
        style.configure("Subheader.TLabel", font=("Segoe UI", 12), foreground=COLORS["text_dim"])
        style.configure("Status.TLabel", font=("Segoe UI", 10), foreground=COLORS["text_dim"])

        style.configure("TProgressbar",
                       background=COLORS["accent"],
                       troughcolor=COLORS["surface"],
                       borderwidth=0,
                       lightcolor=COLORS["accent"],
                       darkcolor=COLORS["accent"])

        style.configure("TNotebook", background=COLORS["bg"], borderwidth=0)
        style.configure("TNotebook.Tab",
                       background=COLORS["surface"],
                       foreground=COLORS["text"],
                       padding=[20, 10],
                       font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab",
                 background=[("selected", COLORS["primary"])],
                 foreground=[("selected", COLORS["accent"])])

    def create_header(self):
        """Create application header."""
        header_frame = ttk.Frame(self.root, style="Surface.TFrame")
        header_frame.pack(fill=tk.X, padx=20, pady=(20, 10))

        title = ttk.Label(header_frame, text="AI Resume Optimizer", style="Header.TLabel")
        title.pack(pady=(15, 5))

        subtitle = ttk.Label(header_frame,
                            text="100% Local & Private - Powered by Ollama",
                            style="Subheader.TLabel")
        subtitle.pack(pady=(0, 10))

        # Model selection row
        model_frame = ttk.Frame(header_frame, style="Surface.TFrame")
        model_frame.pack(pady=(0, 10))

        ttk.Label(model_frame, text="Model:", style="Status.TLabel").pack(side=tk.LEFT, padx=(0, 8))

        self.model_combo = ttk.Combobox(
            model_frame,
            textvariable=self.selected_model,
            state="readonly",
            width=25,
            font=("Segoe UI", 10)
        )
        self.model_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.model_combo['values'] = [DEFAULT_MODEL]

        self.refresh_btn = ModernButton(model_frame, text="Refresh", command=self.refresh_models, style="secondary")
        self.refresh_btn.pack(side=tk.LEFT)

        # Status indicator
        self.status_frame = ttk.Frame(header_frame, style="Surface.TFrame")
        self.status_frame.pack(pady=(10, 15))

        self.status_dot = tk.Canvas(self.status_frame, width=12, height=12,
                                   bg=COLORS["surface"], highlightthickness=0)
        self.status_dot.pack(side=tk.LEFT, padx=(0, 8))
        self.status_dot.create_oval(2, 2, 10, 10, fill=COLORS["warning"], outline="")

        self.status_label = ttk.Label(self.status_frame, text="Checking Ollama...",
                                     style="Status.TLabel")
        self.status_label.pack(side=tk.LEFT)

    def create_main_content(self):
        """Create main content area with tabs."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Tab 1: Input
        self.input_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.input_tab, text="  1. Input  ")
        self.create_input_tab()

        # Tab 2: Analysis
        self.analysis_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.analysis_tab, text="  2. Analysis  ")
        self.create_analysis_tab()

        # Tab 3: Optimization
        self.optimization_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.optimization_tab, text="  3. Results  ")
        self.create_optimization_tab()

    def create_input_tab(self):
        """Create the input tab content."""
        # Top section: Resume file + Buttons (always visible)
        top_frame = ttk.Frame(self.input_tab, style="Surface.TFrame")
        top_frame.pack(fill=tk.X, padx=15, pady=(10, 5))

        # Resume selection row
        resume_row = ttk.Frame(top_frame, style="Surface.TFrame")
        resume_row.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(resume_row, text="Resume:", font=("Segoe UI", 11, "bold")).pack(side=tk.LEFT, padx=(5, 10))

        self.file_label = ttk.Label(resume_row, text="No file selected", style="Status.TLabel")
        self.file_label.pack(side=tk.LEFT, padx=(0, 10))

        ModernButton(resume_row, text="Browse...", command=self.select_resume, style="secondary").pack(side=tk.LEFT, padx=(0, 20))

        # Action buttons in same row
        self.analyze_btn = ModernButton(resume_row, text="Analyze Resume", command=self.start_analysis, style="primary")
        self.analyze_btn.pack(side=tk.LEFT, padx=5)

        self.clear_btn = ModernButton(resume_row, text="Clear All", command=self.clear_all, style="secondary")
        self.clear_btn.pack(side=tk.LEFT, padx=5)

        # Job Description Section (takes remaining space)
        jd_frame = ttk.Frame(self.input_tab, style="Surface.TFrame")
        jd_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(5, 15))

        jd_label = ttk.Label(jd_frame, text="Job Description", font=("Segoe UI", 13, "bold"))
        jd_label.pack(anchor=tk.W, padx=15, pady=(10, 5))

        jd_hint = ttk.Label(jd_frame, text="Paste the complete job posting below", style="Status.TLabel")
        jd_hint.pack(anchor=tk.W, padx=15, pady=(0, 5))

        self.jd_text = scrolledtext.ScrolledText(
            jd_frame,
            width=80,
            height=15,
            font=("Consolas", 10),
            bg=COLORS["bg"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            selectbackground=COLORS["accent"],
            wrap=tk.WORD,
            relief=tk.FLAT,
            padx=10,
            pady=10
        )
        self.jd_text.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 10))

    def create_analysis_tab(self):
        """Create the analysis results tab."""
        # Top section: Progress + Buttons (always visible)
        top_frame = ttk.Frame(self.analysis_tab, style="Surface.TFrame")
        top_frame.pack(fill=tk.X, padx=15, pady=(10, 5))

        # Progress row
        progress_row = ttk.Frame(top_frame, style="Surface.TFrame")
        progress_row.pack(fill=tk.X, padx=10, pady=5)

        self.progress_label = ttk.Label(progress_row, text="Ready to analyze", style="Status.TLabel")
        self.progress_label.pack(side=tk.LEFT, padx=(5, 20))

        self.progress_bar = ttk.Progressbar(progress_row, mode='indeterminate', length=200)
        self.progress_bar.pack(side=tk.LEFT, padx=(0, 20))

        # Action buttons in same row
        self.optimize_btn = ModernButton(progress_row, text="Optimize Resume", command=self.start_optimization, style="success")
        self.optimize_btn.pack(side=tk.LEFT, padx=5)
        self.optimize_btn.config(state=tk.DISABLED)

        self.copy_analysis_btn = ModernButton(progress_row, text="Copy Results",
                                             command=lambda: self.copy_to_clipboard(self.analysis_results), style="secondary")
        self.copy_analysis_btn.pack(side=tk.LEFT, padx=5)
        self.copy_analysis_btn.config(state=tk.DISABLED)

        # Results section (takes remaining space)
        self.analysis_results = scrolledtext.ScrolledText(
            self.analysis_tab,
            width=80,
            height=25,
            font=("Consolas", 10),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            wrap=tk.WORD,
            relief=tk.FLAT,
            padx=15,
            pady=15,
            state=tk.DISABLED
        )
        self.analysis_results.pack(fill=tk.BOTH, expand=True, padx=20, pady=(5, 15))

    def create_optimization_tab(self):
        """Create the optimization results tab."""
        # Top section: Buttons (always visible)
        top_frame = ttk.Frame(self.optimization_tab, style="Surface.TFrame")
        top_frame.pack(fill=tk.X, padx=15, pady=(10, 5))

        btn_row = ttk.Frame(top_frame, style="Surface.TFrame")
        btn_row.pack(fill=tk.X, padx=10, pady=10)

        self.save_resume_btn = ModernButton(btn_row, text="Save Optimized Resume",
                                           command=self.save_optimized_resume, style="success")
        self.save_resume_btn.pack(side=tk.LEFT, padx=5)
        self.save_resume_btn.config(state=tk.DISABLED)

        self.save_report_btn = ModernButton(btn_row, text="Save Report",
                                           command=self.save_report, style="secondary")
        self.save_report_btn.pack(side=tk.LEFT, padx=5)
        self.save_report_btn.config(state=tk.DISABLED)

        self.copy_opt_btn = ModernButton(btn_row, text="Copy Results",
                                        command=lambda: self.copy_to_clipboard(self.optimization_results),
                                        style="secondary")
        self.copy_opt_btn.pack(side=tk.LEFT, padx=5)
        self.copy_opt_btn.config(state=tk.DISABLED)

        # Results section (takes remaining space)
        self.optimization_results = scrolledtext.ScrolledText(
            self.optimization_tab,
            width=80,
            height=28,
            font=("Consolas", 10),
            bg=COLORS["surface"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            wrap=tk.WORD,
            relief=tk.FLAT,
            padx=15,
            pady=15,
            state=tk.DISABLED
        )
        self.optimization_results.pack(fill=tk.BOTH, expand=True, padx=20, pady=(5, 15))

    def create_footer(self):
        """Create application footer."""
        footer = ttk.Frame(self.root)
        footer.pack(fill=tk.X, padx=20, pady=10)

        credit = ttk.Label(footer, text="By Kade Meyer - 2025 Edition",
                          style="Status.TLabel")
        credit.pack(side=tk.RIGHT)

    def check_connection(self):
        """Check Ollama connection status."""
        current_model = self.selected_model.get()
        connected, message, models = check_ollama_connection(current_model)

        self.status_dot.delete("all")
        if connected:
            self.status_dot.create_oval(2, 2, 10, 10, fill=COLORS["success"], outline="")
            self.status_label.config(text=f"Connected - {current_model}")
            self.available_models = models
            self.model_combo['values'] = models
            # Set default model if available
            if current_model not in models and models:
                self.selected_model.set(models[0])
        else:
            self.status_dot.create_oval(2, 2, 10, 10, fill=COLORS["error"], outline="")
            self.status_label.config(text=message)
            if models:
                self.available_models = models
                self.model_combo['values'] = models
            messagebox.showerror("Connection Error",
                               f"Could not connect to Ollama.\n\n{message}\n\n"
                               "Please ensure Ollama is running and the model is pulled.")

    def refresh_models(self):
        """Refresh the list of available models."""
        models = get_available_models()
        if models:
            self.available_models = models
            self.model_combo['values'] = models
            self.status_dot.delete("all")
            self.status_dot.create_oval(2, 2, 10, 10, fill=COLORS["success"], outline="")
            self.status_label.config(text=f"Found {len(models)} models")
            messagebox.showinfo("Models Refreshed", f"Found {len(models)} models:\n" + "\n".join(models[:10]))
        else:
            self.status_dot.delete("all")
            self.status_dot.create_oval(2, 2, 10, 10, fill=COLORS["error"], outline="")
            self.status_label.config(text="No models found")
            messagebox.showerror("Error", "Could not find any Ollama models. Is Ollama running?")

    def clear_all(self):
        """Clear all inputs and results."""
        if self.is_processing:
            messagebox.showwarning("Processing", "Please wait for the current operation to complete.")
            return

        # Clear inputs
        self.jd_text.delete("1.0", tk.END)
        self.resume_path = ""
        self.resume_text = ""
        self.file_label.config(text="No file selected")

        # Clear results
        self.analysis_result = None
        self.optimization_result = None

        self.analysis_results.config(state=tk.NORMAL)
        self.analysis_results.delete("1.0", tk.END)
        self.analysis_results.config(state=tk.DISABLED)

        self.optimization_results.config(state=tk.NORMAL)
        self.optimization_results.delete("1.0", tk.END)
        self.optimization_results.config(state=tk.DISABLED)

        # Reset buttons
        self.optimize_btn.config(state=tk.DISABLED)
        self.copy_analysis_btn.config(state=tk.DISABLED)
        self.save_resume_btn.config(state=tk.DISABLED)
        self.save_report_btn.config(state=tk.DISABLED)
        self.copy_opt_btn.config(state=tk.DISABLED)

        # Reset progress
        self.progress_label.config(text="Ready to analyze")
        self.progress_bar.stop()

        # Go back to input tab
        self.notebook.select(0)

        messagebox.showinfo("Cleared", "All inputs and results have been cleared.")

    def copy_to_clipboard(self, text_widget):
        """Copy text widget content to clipboard."""
        try:
            content = text_widget.get("1.0", tk.END).strip()
            if content:
                self.root.clipboard_clear()
                self.root.clipboard_append(content)
                self.root.update()  # Required for clipboard to work
                messagebox.showinfo("Copied", "Content copied to clipboard!")
            else:
                messagebox.showwarning("Empty", "No content to copy.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to copy: {str(e)}")

    def select_resume(self):
        """Open file dialog to select resume."""
        path = filedialog.askopenfilename(
            title="Select Your Resume",
            filetypes=[
                ("Resume Files", "*.pdf *.docx"),
                ("PDF Files", "*.pdf"),
                ("Word Documents", "*.docx")
            ]
        )

        if path:
            self.resume_path = path
            filename = os.path.basename(path)
            self.file_label.config(text=filename)

            try:
                self.resume_text = extract_resume_text(path)
                if len(self.resume_text.strip()) < 100:
                    raise ValueError("Resume appears to be empty or too short")
                messagebox.showinfo("Success", f"Resume loaded: {filename}")
            except Exception as e:
                self.resume_path = ""
                self.resume_text = ""
                self.file_label.config(text="No file selected")
                messagebox.showerror("Error", f"Failed to read resume:\n{str(e)}")

    def update_progress(self, message):
        """Update progress label (thread-safe)."""
        self.root.after(0, lambda: self.progress_label.config(text=message))

    def start_analysis(self):
        """Start the analysis process."""
        if self.is_processing:
            messagebox.showwarning("Processing", "Please wait for the current operation to complete.")
            return

        # Validate inputs
        self.job_description = self.jd_text.get("1.0", tk.END).strip()

        if len(self.job_description) < 50:
            messagebox.showerror("Error", "Please paste a job description (at least 50 characters).")
            return

        if not self.resume_text:
            messagebox.showerror("Error", "Please select a resume file first.")
            return

        # Check model is selected
        if not self.selected_model.get():
            messagebox.showerror("Error", "Please select an AI model first.")
            return

        # Switch to analysis tab
        self.notebook.select(1)

        # Set processing flag and disable buttons
        self.is_processing = True
        self.analyze_btn.config(state=tk.DISABLED)
        self.clear_btn.config(state=tk.DISABLED)
        self.progress_bar.start(10)
        self.update_progress("Starting AI analysis...")

        # Run analysis in background thread
        thread = threading.Thread(target=self.run_analysis, daemon=True)
        thread.start()

    def run_analysis(self):
        """Run the AI analysis (in background thread)."""
        try:
            model = self.selected_model.get()
            prompt = ANALYSIS_PROMPT.format(
                job_desc=self.job_description[:2000],  # Reduced for speed
                resume_text=self.resume_text[:2500]    # Reduced for speed
            )

            self.update_progress(f"Analyzing with {model}...")
            response = call_ollama_with_retry(
                prompt,
                model=model,
                progress_callback=self.update_progress
            )
            self.analysis_result = parse_json_response(response)

            # Validate result has required fields
            if not self.analysis_result.get('match_score'):
                self.analysis_result['match_score'] = 50  # Default score

            # Update UI on main thread
            self.root.after(0, self.display_analysis)

        except Exception as e:
            self.root.after(0, lambda: self.handle_analysis_error(str(e)))

    def display_analysis(self):
        """Display analysis results."""
        self.progress_bar.stop()
        self.update_progress("Analysis complete!")

        result = self.analysis_result

        # Format results
        output = []
        output.append("=" * 60)
        output.append("                 RESUME ANALYSIS REPORT")
        output.append("=" * 60)
        output.append("")

        score = result.get('match_score', 0)
        score_bar = "=" * (score // 5) + "-" * (20 - score // 5)
        output.append(f"  MATCH SCORE: {score}%  [{score_bar}]")
        output.append("")

        output.append("-" * 60)
        output.append("SUMMARY")
        output.append("-" * 60)
        output.append(result.get('summary', 'No summary available'))
        output.append("")

        output.append("-" * 60)
        output.append("KEYWORDS FOUND IN YOUR RESUME")
        output.append("-" * 60)
        for kw in result.get('matched_keywords', []):
            output.append(f"  + {kw}")
        output.append("")

        output.append("-" * 60)
        output.append("MISSING KEYWORDS (Add These!)")
        output.append("-" * 60)
        for kw in result.get('missing_keywords', []):
            output.append(f"  - {kw}")
        output.append("")

        output.append("-" * 60)
        output.append("STRENGTH AREAS")
        output.append("-" * 60)
        for area in result.get('strength_areas', []):
            output.append(f"  * {area}")
        output.append("")

        output.append("-" * 60)
        output.append("GAP AREAS (Needs Improvement)")
        output.append("-" * 60)
        for area in result.get('gap_areas', []):
            output.append(f"  ! {area}")
        output.append("")

        if result.get('ats_issues'):
            output.append("-" * 60)
            output.append("ATS COMPATIBILITY ISSUES")
            output.append("-" * 60)
            for issue in result['ats_issues']:
                output.append(f"  [!] {issue}")
            output.append("")

        output.append("=" * 60)
        output.append("Click 'Optimize Resume' to get AI-enhanced content")
        output.append("=" * 60)

        # Display in text widget
        self.analysis_results.config(state=tk.NORMAL)
        self.analysis_results.delete("1.0", tk.END)
        self.analysis_results.insert(tk.END, "\n".join(output))
        self.analysis_results.config(state=tk.DISABLED)

        # Enable buttons and reset processing flag
        self.is_processing = False
        self.optimize_btn.config(state=tk.NORMAL)
        self.copy_analysis_btn.config(state=tk.NORMAL)
        self.analyze_btn.config(state=tk.NORMAL)
        self.clear_btn.config(state=tk.NORMAL)

    def handle_analysis_error(self, error):
        """Handle analysis error."""
        self.is_processing = False
        self.progress_bar.stop()
        self.update_progress("Analysis failed - click Analyze to retry")
        self.analyze_btn.config(state=tk.NORMAL)
        self.clear_btn.config(state=tk.NORMAL)
        messagebox.showerror("Analysis Error", f"Failed to analyze resume:\n\n{error}\n\nTry selecting a different model or check if Ollama is running.")

    def start_optimization(self):
        """Start the optimization process."""
        if self.is_processing:
            messagebox.showwarning("Processing", "Please wait for the current operation to complete.")
            return

        self.is_processing = True
        self.optimize_btn.config(state=tk.DISABLED)
        self.copy_analysis_btn.config(state=tk.DISABLED)
        self.clear_btn.config(state=tk.DISABLED)
        self.progress_bar.start(10)
        self.update_progress("Generating optimized content...")

        # Run optimization in background thread
        thread = threading.Thread(target=self.run_optimization, daemon=True)
        thread.start()

    def run_optimization(self):
        """Run the AI optimization (in background thread)."""
        try:
            model = self.selected_model.get()
            missing_keywords = self.analysis_result.get('missing_keywords', [])

            prompt = OPTIMIZATION_PROMPT.format(
                job_desc=self.job_description[:1500],  # Reduced for speed
                resume_text=self.resume_text[:2000],   # Reduced for speed
                missing_keywords=", ".join(missing_keywords[:10])  # Top 10 keywords
            )

            self.update_progress(f"Optimizing with {model}...")
            response = call_ollama_with_retry(
                prompt,
                model=model,
                progress_callback=self.update_progress
            )
            self.optimization_result = parse_json_response(response)

            # Validate result has required fields
            if not self.optimization_result.get('professional_summary'):
                self.optimization_result['professional_summary'] = "Summary could not be generated. Please try again."

            # Update UI on main thread
            self.root.after(0, self.display_optimization)

        except Exception as e:
            self.root.after(0, lambda: self.handle_optimization_error(str(e)))

    def display_optimization(self):
        """Display optimization results."""
        self.progress_bar.stop()
        self.update_progress("Optimization complete!")

        # Switch to results tab
        self.notebook.select(2)

        result = self.optimization_result

        # Format results
        output = []
        output.append("=" * 60)
        output.append("           OPTIMIZED RESUME CONTENT")
        output.append("=" * 60)
        output.append("")

        output.append("-" * 60)
        output.append("PROFESSIONAL SUMMARY (Copy to your resume)")
        output.append("-" * 60)
        output.append(result.get('professional_summary', 'Summary not generated'))
        output.append("")

        output.append("-" * 60)
        output.append("OPTIMIZED EXPERIENCE BULLETS")
        output.append("-" * 60)
        for i, item in enumerate(result.get('optimized_experience', []), 1):
            output.append(f"\n[{i}] ORIGINAL:")
            output.append(f"    {item.get('original', 'N/A')}")
            output.append(f"    OPTIMIZED:")
            output.append(f"    {item.get('optimized', 'N/A')}")
            keywords = item.get('keywords_added', [])
            if keywords:
                output.append(f"    Keywords added: {', '.join(keywords)}")
        output.append("")

        skills = result.get('skills_section', {})
        output.append("-" * 60)
        output.append("SKILLS SECTION (Customize for your resume)")
        output.append("-" * 60)

        if skills.get('technical'):
            output.append("\nTechnical Skills:")
            output.append("  " + " | ".join(skills['technical']))

        if skills.get('tools'):
            output.append("\nTools & Technologies:")
            output.append("  " + " | ".join(skills['tools']))

        if skills.get('soft_skills'):
            output.append("\nSoft Skills:")
            output.append("  " + " | ".join(skills['soft_skills']))
        output.append("")

        if result.get('additional_suggestions'):
            output.append("-" * 60)
            output.append("ADDITIONAL SUGGESTIONS")
            output.append("-" * 60)
            for suggestion in result['additional_suggestions']:
                output.append(f"  > {suggestion}")
            output.append("")

        output.append("=" * 60)
        output.append("Use the buttons below to save your optimized resume")
        output.append("=" * 60)

        # Display in text widget
        self.optimization_results.config(state=tk.NORMAL)
        self.optimization_results.delete("1.0", tk.END)
        self.optimization_results.insert(tk.END, "\n".join(output))
        self.optimization_results.config(state=tk.DISABLED)

        # Enable buttons and reset processing flag
        self.is_processing = False
        self.save_resume_btn.config(state=tk.NORMAL)
        self.save_report_btn.config(state=tk.NORMAL)
        self.copy_opt_btn.config(state=tk.NORMAL)
        self.optimize_btn.config(state=tk.NORMAL)
        self.copy_analysis_btn.config(state=tk.NORMAL)
        self.clear_btn.config(state=tk.NORMAL)

    def handle_optimization_error(self, error):
        """Handle optimization error."""
        self.is_processing = False
        self.progress_bar.stop()
        self.update_progress("Optimization failed - click Optimize to retry")
        self.optimize_btn.config(state=tk.NORMAL)
        self.copy_analysis_btn.config(state=tk.NORMAL)
        self.clear_btn.config(state=tk.NORMAL)
        messagebox.showerror("Optimization Error", f"Failed to optimize resume:\n\n{error}\n\nTry selecting a different model or check if Ollama is running.")

    def save_optimized_resume(self):
        """Save the optimized resume as a DOCX file."""
        if not self.optimization_result:
            messagebox.showerror("Error", "No optimization results to save.")
            return

        # Ask where to save
        save_path = filedialog.asksaveasfilename(
            title="Save Optimized Resume",
            defaultextension=".docx",
            filetypes=[("Word Document", "*.docx")],
            initialfile="Optimized_Resume.docx"
        )

        if not save_path:
            return

        try:
            doc = docx.Document()

            # Set default font
            style = doc.styles['Normal']
            style.font.name = 'Calibri'
            style.font.size = Pt(11)

            # Title placeholder
            title = doc.add_heading("YOUR NAME", 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER

            contact = doc.add_paragraph("Email | Phone | LinkedIn | Location")
            contact.alignment = WD_ALIGN_PARAGRAPH.CENTER

            doc.add_paragraph()

            # Professional Summary
            doc.add_heading("Professional Summary", level=1)
            doc.add_paragraph(self.optimization_result.get('professional_summary', ''))

            # Experience section with optimized bullets
            doc.add_heading("Professional Experience", level=1)
            doc.add_paragraph("[Company Name] - [Job Title]", style='Heading 2')
            doc.add_paragraph("[Start Date] - [End Date]")

            for item in self.optimization_result.get('optimized_experience', []):
                optimized_text = item.get('optimized', '')
                if optimized_text:
                    # Clean up bullet formatting
                    optimized_text = optimized_text.lstrip('- *')
                    doc.add_paragraph(optimized_text, style='List Bullet')

            # Skills Section
            skills = self.optimization_result.get('skills_section', {})
            doc.add_heading("Skills", level=1)

            if skills.get('technical'):
                p = doc.add_paragraph()
                p.add_run("Technical: ").bold = True
                p.add_run(" | ".join(skills['technical']))

            if skills.get('tools'):
                p = doc.add_paragraph()
                p.add_run("Tools: ").bold = True
                p.add_run(" | ".join(skills['tools']))

            if skills.get('soft_skills'):
                p = doc.add_paragraph()
                p.add_run("Soft Skills: ").bold = True
                p.add_run(" | ".join(skills['soft_skills']))

            # Note about customization
            doc.add_paragraph()
            note = doc.add_paragraph(
                "NOTE: This resume was optimized using local AI. "
                "Please edit with your personal information, full work history, "
                "and education before submitting."
            )
            note.italic = True

            doc.save(save_path)
            messagebox.showinfo("Success", f"Optimized resume saved to:\n{save_path}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save resume:\n{str(e)}")

    def save_report(self):
        """Save the full analysis and optimization report."""
        if not self.analysis_result:
            messagebox.showerror("Error", "No analysis results to save.")
            return

        # Ask where to save
        save_path = filedialog.asksaveasfilename(
            title="Save Report",
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt")],
            initialfile="ATS_Optimization_Report.txt"
        )

        if not save_path:
            return

        try:
            report = []
            report.append("=" * 70)
            report.append("           ATS RESUME OPTIMIZATION REPORT")
            report.append("           Generated by Local AI Resume Optimizer")
            report.append("=" * 70)
            report.append("")
            report.append(f"Original Resume: {os.path.basename(self.resume_path)}")
            report.append(f"Match Score: {self.analysis_result.get('match_score', 'N/A')}%")
            report.append("")

            # Analysis section
            report.append("-" * 70)
            report.append("ANALYSIS SUMMARY")
            report.append("-" * 70)
            report.append(self.analysis_result.get('summary', 'No summary available'))
            report.append("")

            report.append("Keywords Found:")
            for kw in self.analysis_result.get('matched_keywords', []):
                report.append(f"  + {kw}")
            report.append("")

            report.append("Missing Keywords (Add These!):")
            for kw in self.analysis_result.get('missing_keywords', []):
                report.append(f"  - {kw}")
            report.append("")

            report.append("Strength Areas:")
            for area in self.analysis_result.get('strength_areas', []):
                report.append(f"  * {area}")
            report.append("")

            report.append("Gap Areas:")
            for area in self.analysis_result.get('gap_areas', []):
                report.append(f"  ! {area}")
            report.append("")

            # Optimization section
            if self.optimization_result:
                report.append("-" * 70)
                report.append("OPTIMIZED CONTENT")
                report.append("-" * 70)
                report.append("")
                report.append("Professional Summary:")
                report.append(self.optimization_result.get('professional_summary', 'N/A'))
                report.append("")

                report.append("Optimized Experience Bullets:")
                for i, item in enumerate(self.optimization_result.get('optimized_experience', []), 1):
                    report.append(f"\n  [{i}] Original: {item.get('original', 'N/A')}")
                    report.append(f"      Optimized: {item.get('optimized', 'N/A')}")
                report.append("")

                skills = self.optimization_result.get('skills_section', {})
                report.append("Skills to Highlight:")
                if skills.get('technical'):
                    report.append(f"  Technical: {', '.join(skills['technical'])}")
                if skills.get('tools'):
                    report.append(f"  Tools: {', '.join(skills['tools'])}")
                if skills.get('soft_skills'):
                    report.append(f"  Soft Skills: {', '.join(skills['soft_skills'])}")

            report.append("")
            report.append("=" * 70)
            report.append("Generated by Local AI Resume Optimizer - By Kade Meyer")
            report.append("=" * 70)

            with open(save_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(report))

            messagebox.showinfo("Success", f"Report saved to:\n{save_path}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save report:\n{str(e)}")

    def run(self):
        """Start the application."""
        self.root.mainloop()


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("     LOCAL AI ATS RESUME OPTIMIZER")
    print("     100% Private - Powered by Ollama")
    print("     By Kade Meyer - 2025 Edition")
    print("=" * 60)
    print("\nStarting application...")

    app = ATSOptimizerApp()
    app.run()
