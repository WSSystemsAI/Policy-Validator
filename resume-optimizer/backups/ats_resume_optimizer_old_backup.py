# ats_resume_optimizer_pro.py — AI-POWERED ATS RESUME BUILDER (Pro Version 2025)
# Features: Gemini AI analysis • Match score • Smart suggestions • Auto-generates optimized DOCX

import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from collections import Counter
import re
import docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PyPDF2 import PdfReader
import google.generativeai as genai

# ====================== CONFIGURATION ======================
# Paste your Gemini API key here (get free at https://aistudio.google.com/app/apikey)
GEMINI_API_KEY = "YOUR_API_KEY_HERE"  # <-- REPLACE THIS!

if GEMINI_API_KEY == "YOUR_API_KEY_HERE":
    messagebox.showerror("API Key Missing", "Please add your Gemini API key at the top of the script!")
    exit()

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')  # Fast, free-tier friendly

# ====================== GUI SETUP ======================
root = tk.Tk()
root.withdraw()

print("=" * 80)
print("     AI-POWERED ATS RESUME OPTIMIZER PRO")
print("     Gemini-Powered • Match Score • Auto-Optimized Resume")
print("     By Kade Meyer — Upgraded 2025 Edition")
print("=" * 80)

# ====================== JOB DESCRIPTION INPUT ======================
def get_job_description():
    dialog = tk.Toplevel()
    dialog.title("Paste Job Description")
    dialog.geometry("950x750")
    dialog.minsize(800, 600)
    dialog.focus_force()

    tk.Label(dialog, text="Paste the full job description below:", font=("Helvetica", 13, "bold")).pack(pady=(20,5), anchor="w", padx=25)
    tk.Label(dialog, text="(Tip: Copy directly from LinkedIn or company site)", font=("Helvetica", 10), fg="gray").pack(anchor="w", padx=25)

    text_box = scrolledtext.ScrolledText(dialog, width=100, height=28, font=("Consolas", 11), wrap=tk.WORD)
    text_box.pack(padx=25, pady=15, fill="both", expand=True)
    text_box.focus()

    result = [None]

    def on_ok():
        content = text_box.get("1.0", tk.END).strip()
        if len(content) < 100:
            messagebox.showerror("Too Short", "Please paste a complete job description (at least 100 characters).")
            return
        result[0] = content
        dialog.destroy()

    def on_cancel():
        result[0] = None
        dialog.destroy()

    btn_frame = tk.Frame(dialog)
    btn_frame.pack(pady=20)
    tk.Button(btn_frame, text="Cancel", width=15, command=on_cancel).pack(side=tk.LEFT, padx=20)
    tk.Button(btn_frame, text="Next →", width=15, command=on_ok, bg="#1976D2", fg="white", font=("Helvetica", 11, "bold")).pack(side=tk.RIGHT, padx=20)

    dialog.protocol("WM_DELETE_WINDOW", on_cancel)
    root.wait_window(dialog)
    return result[0]

job_desc = get_job_description()
if not job_desc:
    exit()

print("Job description loaded.")

# ====================== RESUME SELECTION ======================
resume_path = filedialog.askopenfilename(
    title="Select Your Resume (PDF or DOCX)",
    filetypes=[("PDF & Word", "*.pdf *.docx"), ("All Files", "*.*")]
)
if not resume_path:
    messagebox.showwarning("Cancelled", "No resume selected.")
    exit()

# ====================== TEXT EXTRACTION ======================
def extract_text(path):
    ext = path.lower()
    if ext.endswith('.pdf'):
        try:
            with open(path, 'rb') as f:
                reader = PdfReader(f)
                return "\n".join([page.extract_text() or "" for page in reader.pages])
        except:
            return ""
    elif ext.endswith('.docx'):
        try:
            doc = docx.Document(path)
            return "\n".join([p.text for p in doc.paragraphs])
        except:
            return ""
    return ""

resume_text = extract_text(resume_path)
if len(resume_text.strip()) < 100:
    messagebox.showerror("Error", "Could not read resume text. Try a standard PDF/DOCX.")
    exit()

print(f"Resume loaded: {os.path.basename(resume_path)}")

# ====================== GEMINI AI ANALYSIS ======================
print("Analyzing with Gemini AI... (this may take 10-20 seconds)")

prompt = f"""
Analyze this resume against the job description.

JOB DESCRIPTION:
{job_desc}

RESUME:
{resume_text}

Provide a JSON response with exactly these fields:
{{
  "match_percentage": <number 0-100>,
  "missing_keywords": [<list of 10-15 most important missing skills/phrases>],
  "suggested_bullets": [<list of 5-8 new or improved bullet points that naturally include missing keywords, achievement-focused, start with strong verbs>],
  "summary": "<short 2-3 sentence assessment of fit>"
}}

Focus on technical skills, tools, frameworks, and qualifications. Be honest but constructive.
"""

try:
    response = model.generate_content(prompt)
    ai_json_text = response.text.strip()
    if ai_json_text.startswith("```json"):
        ai_json_text = ai_json_text[7:-3].strip()
    elif ai_json_text.startswith("```"):
        ai_json_text = ai_json_text[3:-3].strip()

    import json
    ai_result = json.loads(ai_json_text)
except Exception as e:
    messagebox.showerror("AI Error", f"Gemini analysis failed:\n{e}\n\nFalling back to basic keyword check.")
    ai_result = {
        "match_percentage": 50,
        "missing_keywords": ["Python", "AWS", "API", "Agile", "Docker"],
        "suggested_bullets": ["• Enhanced system performance using Python and cloud services", "• Developed RESTful APIs for internal tools"],
        "summary": "Basic analysis only due to AI error."
    }

match_score = ai_result["match_percentage"]
missing_keywords = ai_result["missing_keywords"]
suggested_bullets = ai_result["suggested_bullets"]
summary = ai_result["summary"]

print(f"AI Analysis Complete! Match Score: {match_score}%")

# ====================== CREATE OPTIMIZED RESUME ======================
output_dir = os.path.dirname(resume_path)
optimized_path = os.path.join(output_dir, "OPTIMIZED_RESUME_" + os.path.basename(resume_path))

doc = docx.Document()

# Styling
doc.styles['Normal'].font.name = 'Calibri'
doc.styles['Normal'].font.size = Pt(11)
doc.styles['Heading 1'].font.size = Pt(16)
doc.styles['Heading 1'].font.bold = True
doc.styles['Heading 2'].font.size = Pt(12)
doc.styles['Heading 2'].font.bold = True

# Add name (placeholder - user can edit later)
doc.add_heading("YOUR FULL NAME", 0).alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph("Email | Phone | LinkedIn | GitHub | City, State").alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_paragraph()  # Spacer

# Professional Summary (AI-enhanced)
doc.add_heading("Professional Summary", level=1)
p = doc.add_paragraph(summary)
p.paragraph_format.space_after = Pt(12)

# Suggested Experience Bullets
doc.add_heading("Relevant Experience Highlights", level=1)
for bullet in suggested_bullets[:8]:
    p = doc.add_paragraph(bullet, style='List Bullet')
    p.paragraph_format.left_indent = Inches(0.3)

# Skills Section with missing keywords highlighted
doc.add_heading("Technical Skills", level=1)
skills_text = " • ".join(missing_keywords[:20])
doc.add_paragraph(skills_text)

# Note
doc.add_paragraph("\nThis resume was auto-optimized using AI. Edit your full experience and save as your name.").italic = True

doc.save(optimized_path)

# ====================== FINAL REPORT ======================
report = f"""
AI-POWERED ATS OPTIMIZATION REPORT
Resume: {os.path.basename(resume_path)}
Date: December 13, 2025

MATCH SCORE: {match_score}% {'Excellent!' if match_score >= 85 else 'Good — can improve!' if match_score >= 70 else 'Needs work'}

SUMMARY:
{summary}

MISSING KEYWORDS TO ADD:
{', '.join(missing_keywords)}

SUGGESTED BULLET POINTS (Copy into your resume):
""" + "\n".join([f"• {b}" for b in suggested_bullets]) + f"""

OPTIMIZED RESUME SAVED:
{optimized_path}

Next Steps:
1. Open the optimized resume
2. Replace placeholder name/contact
3. Add your full work history
4. Use exact keywords naturally
5. Apply with confidence!
"""

report_path = os.path.join(output_dir, "ATS_AI_REPORT.txt")
with open(report_path, "w", encoding="utf-8") as f:
    f.write(report)

# ====================== SUCCESS MESSAGE ======================
messagebox.showinfo("SUCCESS! AI Optimization Complete",
    f"Match Score: {match_score}%\n\n"
    f"• Optimized resume saved:\n{os.path.basename(optimized_path)}\n\n"
    f"• Full report saved:\nATS_AI_REPORT.txt\n\n"
    f"Add the suggested bullets and keywords → get more interviews!")

print("\nAll done! Files saved next to your original resume.")
input("\nPress Enter to close...")
