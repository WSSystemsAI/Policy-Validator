import argparse
import pandas as pd
from email_validator import validate_email, EmailNotValidError

# Common role-based prefixes to filter out
ROLE_PREFIXES = {
    "admin", "info", "support", "sales", "marketing", "contact", "hello", "noreply",
    "no-reply", "webmaster", "postmaster", "hostmaster", "abuse", "office", "team",
    "hr", "jobs", "career", "careers", "billing", "accounts", "help", "helpdesk",
    "customerservice", "customer.service", "service", "press", "media", "pr",
    "legal", "security", "spam", "feedback", "inquiry", "enquiries", "general"
}

def is_role_based(local_part: str) -> bool:
    part = local_part.lower().split("+")[0]
    return any(part.startswith(prefix) for prefix in ROLE_PREFIXES)

def clean_and_validate_emails(input_path: str, output_path: str, report_path: str | None = None):
    # Load file
    try:
        if input_path.lower().endswith((".xlsx", ".xls")):
            df = pd.read_excel(input_path, dtype=str)
        else:
            df = pd.read_csv(input_path, dtype=str, encoding="utf-8", on_bad_lines="skip")
    except Exception as e:
        print(f"Error loading file: {e}")
        return

    # Detect email columns
    email_cols = [col for col in df.columns if df[col].astype(str).str.contains("@", na=False).any()]
    if not email_cols:
        print("No email columns detected.")
        return

    print(f"Email column(s): {', '.join(email_cols)}")
    print(f"Original rows: {len(df)}")

    clean_rows = []
    removed_rows = []
    seen = set()

    for _, row in df.iterrows():
        processed = False
        for col in email_cols:
            email = str(row[col]).strip()
            if not email or email.lower() in {"nan", "none", "null", "na", ""}:
                continue

            lower = email.lower()

            # Duplicate check
            if lower in seen:
                removed_rows.append({**row.to_dict(), "Reason": "Duplicate", "Original_Email": email})
                processed = True
                break

            # Syntax validation
            try:
                v = validate_email(lower, check_deliverability=False)
                normalized = v.normalized
            except EmailNotValidError as e:
                removed_rows.append({**row.to_dict(), "Reason": f"Invalid: {e}", "Original_Email": email})
                processed = True
                break

            # Role-based check
            local = normalized.split("@")[0]
            if is_role_based(local):
                removed_rows.append({**row.to_dict(), "Reason": "Role-based", "Original_Email": email})
                processed = True
                break

            # Valid & unique
            seen.add(lower)
            new_row = row.copy()
            new_row[col] = normalized
            clean_rows.append(new_row)
            processed = True
            break

        if not processed:
            clean_rows.append(row)

    # Save results (FIXED: was clean_rows_rows ? now clean_rows)
    clean_df = pd.DataFrame(clean_rows)
    clean_df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"\n? Clean list ? {output_path} ({len(clean_df)} rows)")

    if removed_rows:
        report_file = report_path or output_path.replace(".csv", "_removed_report.csv")
        pd.DataFrame(removed_rows).to_csv(report_file, index=False, encoding="utf-8")
        print(f"? Removed report ? {report_file} ({len(removed_rows)} rows)")
    else:
        print("No emails removed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Professional Email List Cleaner")
    parser.add_argument("input", help="Input file (CSV or Excel)")
    parser.add_argument("output", help="Output clean CSV")
    parser.add_argument("--report", help="Optional report file for removed emails")
    args = parser.parse_args()

    clean_and_validate_emails(args.input, args.output, args.report)
