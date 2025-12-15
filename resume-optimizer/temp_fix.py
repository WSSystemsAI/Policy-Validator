import tkinter as tk
from tkinter import scrolledtext

def ask_job_description():
    root = tk.Tk()
    root.withdraw()  # Hide the main window

    dialog = tk.Toplevel(root)
    dialog.title("Job Description")
    dialog.geometry("900x700")
    dialog.minsize(800, 600)

    tk.Label(
        dialog,
        text="Paste the full job description below:\n\n(Tip: Copy directly from the job posting)",
        font=("Helvetica", 12),
        justify="left"
    ).pack(pady=(20, 10), padx=20, anchor="w")

    text_box = scrolledtext.ScrolledText(
        dialog,
        width=100,
        height=30,
        font=("Consolas", 11),
        wrap=tk.WORD
    )
    text_box.pack(padx=20, pady=10, fill="both", expand=True)

    result = [None]

    def on_ok():
        result[0] = text_box.get("1.0", tk.END).strip()
        dialog.destroy()

    def on_cancel():
        result[0] = None
        dialog.destroy()

    button_frame = tk.Frame(dialog)
    button_frame.pack(pady=20)

    tk.Button(button_frame, text="Cancel", width=12, command=on_cancel).pack(side=tk.LEFT, padx=10)
    tk.Button(button_frame, text="OK", width=12, command=on_ok, bg="#4CAF50", fg="white").pack(side=tk.RIGHT, padx=10)

    dialog.protocol("WM_DELETE_WINDOW", on_cancel)
    dialog.focus_force()
    root.wait_window(dialog)
    root.destroy()

    return result[0]

job_desc = ask_job_description()

if job_desc is None:
    print("Operation cancelled.")
    exit()
