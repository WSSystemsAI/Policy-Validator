# exporters.py - Export Invoice Data to Various Formats
# Supports: CSV, Excel, JSON, QuickBooks IIF

import csv
import json
import os
from typing import List, Optional
from datetime import datetime
from io import StringIO, BytesIO

from invoice_extractor import ExtractedInvoice, LineItem


class BaseExporter:
    """Base class for exporters."""

    def export(self, invoices: List[ExtractedInvoice], output_path: str = None):
        """Export invoices to file or return content."""
        raise NotImplementedError

    def export_single(self, invoice: ExtractedInvoice, output_path: str = None):
        """Export single invoice."""
        return self.export([invoice], output_path)


class CSVExporter(BaseExporter):
    """Export invoices to CSV format."""

    def __init__(self, include_line_items: bool = True):
        self.include_line_items = include_line_items

    def export(self, invoices: List[ExtractedInvoice],
              output_path: str = None) -> Optional[str]:
        """
        Export invoices to CSV.

        Args:
            invoices: List of ExtractedInvoice objects
            output_path: Optional path to save file

        Returns:
            CSV string if no output_path, None otherwise
        """
        output = StringIO()
        writer = csv.writer(output)

        # Header row
        headers = [
            'Invoice Number', 'Invoice Date', 'Due Date',
            'Vendor Name', 'Vendor Email', 'Vendor Phone',
            'Customer Name', 'Currency',
            'Subtotal', 'Tax Amount', 'Tax Rate', 'Total',
            'Payment Terms', 'Confidence Score'
        ]

        if self.include_line_items:
            headers.extend(['Item Description', 'Item Qty', 'Item Price', 'Item Total'])

        writer.writerow(headers)

        # Data rows
        for invoice in invoices:
            base_row = [
                invoice.invoice_number,
                invoice.invoice_date,
                invoice.due_date,
                invoice.vendor_name,
                invoice.vendor_email,
                invoice.vendor_phone,
                invoice.customer_name,
                invoice.currency.value,
                f"{invoice.subtotal:.2f}",
                f"{invoice.tax_amount:.2f}",
                f"{invoice.tax_rate:.2f}%",
                f"{invoice.total:.2f}",
                invoice.payment_terms,
                f"{invoice.confidence_score:.1f}%"
            ]

            if self.include_line_items and invoice.line_items:
                for item in invoice.line_items:
                    row = base_row + [
                        item.description,
                        str(item.quantity),
                        f"{item.unit_price:.2f}",
                        f"{item.total:.2f}"
                    ]
                    writer.writerow(row)
            else:
                if self.include_line_items:
                    base_row.extend(['', '', '', ''])
                writer.writerow(base_row)

        csv_content = output.getvalue()

        if output_path:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                f.write(csv_content)
            return None

        return csv_content


class ExcelExporter(BaseExporter):
    """Export invoices to Excel format."""

    def export(self, invoices: List[ExtractedInvoice],
              output_path: str = None) -> Optional[bytes]:
        """
        Export invoices to Excel.

        Args:
            invoices: List of ExtractedInvoice objects
            output_path: Optional path to save file

        Returns:
            Excel bytes if no output_path, None otherwise
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            raise ImportError("Excel export requires openpyxl. Install with: pip install openpyxl")

        wb = openpyxl.Workbook()

        # Summary sheet
        ws_summary = wb.active
        ws_summary.title = "Summary"

        # Styling
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Summary headers
        summary_headers = [
            'Invoice #', 'Date', 'Due Date', 'Vendor', 'Customer',
            'Subtotal', 'Tax', 'Total', 'Currency', 'Confidence'
        ]

        for col, header in enumerate(summary_headers, 1):
            cell = ws_summary.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border
            cell.alignment = Alignment(horizontal='center')

        # Summary data
        for row_num, invoice in enumerate(invoices, 2):
            data = [
                invoice.invoice_number,
                invoice.invoice_date,
                invoice.due_date,
                invoice.vendor_name,
                invoice.customer_name,
                invoice.subtotal,
                invoice.tax_amount,
                invoice.total,
                invoice.currency.value,
                f"{invoice.confidence_score:.0f}%"
            ]
            for col, value in enumerate(data, 1):
                cell = ws_summary.cell(row=row_num, column=col, value=value)
                cell.border = border
                if col in [6, 7, 8]:  # Money columns
                    cell.number_format = '$#,##0.00'

        # Auto-width columns
        for col in range(1, len(summary_headers) + 1):
            ws_summary.column_dimensions[get_column_letter(col)].width = 15

        # Line items sheet
        ws_items = wb.create_sheet("Line Items")

        item_headers = [
            'Invoice #', 'Description', 'Quantity', 'Unit Price', 'Total', 'Category'
        ]

        for col, header in enumerate(item_headers, 1):
            cell = ws_items.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border

        row_num = 2
        for invoice in invoices:
            for item in invoice.line_items:
                data = [
                    invoice.invoice_number,
                    item.description,
                    item.quantity,
                    item.unit_price,
                    item.total,
                    item.category
                ]
                for col, value in enumerate(data, 1):
                    cell = ws_items.cell(row=row_num, column=col, value=value)
                    cell.border = border
                    if col in [4, 5]:
                        cell.number_format = '$#,##0.00'
                row_num += 1

        # Auto-width
        ws_items.column_dimensions['B'].width = 40  # Description
        for col in [1, 3, 4, 5, 6]:
            ws_items.column_dimensions[get_column_letter(col)].width = 15

        # Save
        if output_path:
            wb.save(output_path)
            return None

        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()


class JSONExporter(BaseExporter):
    """Export invoices to JSON format."""

    def export(self, invoices: List[ExtractedInvoice],
              output_path: str = None) -> Optional[str]:
        """Export invoices to JSON."""
        data = {
            'exported_at': datetime.utcnow().isoformat(),
            'invoice_count': len(invoices),
            'invoices': [invoice.to_dict() for invoice in invoices]
        }

        json_str = json.dumps(data, indent=2)

        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(json_str)
            return None

        return json_str


class QuickBooksIIFExporter(BaseExporter):
    """
    Export invoices to QuickBooks IIF format.
    IIF is a tab-delimited format that QuickBooks can import.
    """

    def export(self, invoices: List[ExtractedInvoice],
              output_path: str = None) -> Optional[str]:
        """Export invoices to QuickBooks IIF format."""
        lines = []

        # Header for bills (payables)
        lines.append("!TRNS\tTRNSID\tTRNSTYPE\tDATE\tACCNT\tNAME\tAMOUNT\tDOCNUM\tMEMO")
        lines.append("!SPL\tSPLID\tTRNSTYPE\tDATE\tACCNT\tNAME\tAMOUNT\tDOCNUM\tMEMO")
        lines.append("!ENDTRNS")

        for invoice in invoices:
            # Main transaction line (credit to Accounts Payable)
            lines.append(
                f"TRNS\t\tBILL\t{invoice.invoice_date}\tAccounts Payable\t"
                f"{invoice.vendor_name}\t-{invoice.total:.2f}\t{invoice.invoice_number}\t"
            )

            # Split lines for expenses
            if invoice.line_items:
                for item in invoice.line_items:
                    account = item.category or "Expenses"
                    lines.append(
                        f"SPL\t\tBILL\t{invoice.invoice_date}\t{account}\t"
                        f"{invoice.vendor_name}\t{item.total:.2f}\t{invoice.invoice_number}\t{item.description}"
                    )
            else:
                # Single expense line if no line items
                lines.append(
                    f"SPL\t\tBILL\t{invoice.invoice_date}\tExpenses\t"
                    f"{invoice.vendor_name}\t{invoice.subtotal:.2f}\t{invoice.invoice_number}\t"
                )

            # Tax line if applicable
            if invoice.tax_amount > 0:
                lines.append(
                    f"SPL\t\tBILL\t{invoice.invoice_date}\tSales Tax Payable\t"
                    f"{invoice.vendor_name}\t{invoice.tax_amount:.2f}\t{invoice.invoice_number}\tTax"
                )

            lines.append("ENDTRNS")

        iif_content = '\n'.join(lines)

        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(iif_content)
            return None

        return iif_content


class XeroExporter(BaseExporter):
    """Export invoices to Xero-compatible CSV format."""

    def export(self, invoices: List[ExtractedInvoice],
              output_path: str = None) -> Optional[str]:
        """Export to Xero CSV format."""
        output = StringIO()
        writer = csv.writer(output)

        # Xero bill import headers
        headers = [
            '*ContactName', 'EmailAddress', '*InvoiceNumber', '*InvoiceDate',
            '*DueDate', 'Total', 'TaxTotal', 'Description', '*Quantity',
            '*UnitAmount', '*AccountCode', 'TaxType'
        ]
        writer.writerow(headers)

        for invoice in invoices:
            if invoice.line_items:
                for item in invoice.line_items:
                    writer.writerow([
                        invoice.vendor_name,
                        invoice.vendor_email,
                        invoice.invoice_number,
                        invoice.invoice_date,
                        invoice.due_date or invoice.invoice_date,
                        '',  # Total calculated by Xero
                        '',  # Tax calculated
                        item.description,
                        item.quantity,
                        item.unit_price,
                        '400',  # Default expense account code
                        'Tax on Purchases' if invoice.tax_amount > 0 else 'No Tax'
                    ])
            else:
                writer.writerow([
                    invoice.vendor_name,
                    invoice.vendor_email,
                    invoice.invoice_number,
                    invoice.invoice_date,
                    invoice.due_date or invoice.invoice_date,
                    invoice.total,
                    invoice.tax_amount,
                    'Invoice',
                    1,
                    invoice.subtotal,
                    '400',
                    'Tax on Purchases' if invoice.tax_amount > 0 else 'No Tax'
                ])

        csv_content = output.getvalue()

        if output_path:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                f.write(csv_content)
            return None

        return csv_content


# =============================================================================
# UNIFIED EXPORTER
# =============================================================================

class InvoiceExporter:
    """
    Unified interface for exporting invoices to multiple formats.
    """

    FORMATS = {
        'csv': CSVExporter,
        'excel': ExcelExporter,
        'json': JSONExporter,
        'quickbooks': QuickBooksIIFExporter,
        'xero': XeroExporter,
    }

    def __init__(self):
        self.exporters = {name: cls() for name, cls in self.FORMATS.items()}

    def export(self, invoices: List[ExtractedInvoice],
              format: str, output_path: str = None):
        """
        Export invoices to specified format.

        Args:
            invoices: List of ExtractedInvoice objects
            format: One of 'csv', 'excel', 'json', 'quickbooks', 'xero'
            output_path: Optional path to save file

        Returns:
            Content if no output_path, None otherwise
        """
        if format not in self.exporters:
            raise ValueError(f"Unknown format: {format}. Supported: {list(self.FORMATS.keys())}")

        return self.exporters[format].export(invoices, output_path)

    def export_all_formats(self, invoices: List[ExtractedInvoice],
                          output_dir: str, base_name: str = "invoices"):
        """
        Export to all formats at once.

        Args:
            invoices: List of invoices
            output_dir: Directory to save files
            base_name: Base filename (without extension)
        """
        os.makedirs(output_dir, exist_ok=True)

        results = {}
        extensions = {
            'csv': '.csv',
            'excel': '.xlsx',
            'json': '.json',
            'quickbooks': '.iif',
            'xero': '_xero.csv',
        }

        for format_name, ext in extensions.items():
            try:
                path = os.path.join(output_dir, f"{base_name}{ext}")
                self.export(invoices, format_name, path)
                results[format_name] = {'success': True, 'path': path}
            except Exception as e:
                results[format_name] = {'success': False, 'error': str(e)}

        return results


# =============================================================================
# USAGE EXAMPLE
# =============================================================================

if __name__ == "__main__":
    from invoice_extractor import ExtractedInvoice, LineItem, Currency, DocumentType

    # Create sample invoice
    invoice = ExtractedInvoice(
        document_type=DocumentType.INVOICE,
        invoice_number="INV-2024-001",
        invoice_date="2024-12-14",
        due_date="2025-01-14",
        vendor_name="ACME Corp",
        vendor_email="billing@acme.com",
        customer_name="John Smith",
        currency=Currency.USD,
        subtotal=1000.00,
        tax_amount=80.00,
        tax_rate=8.0,
        total=1080.00,
        payment_terms="Net 30",
        confidence_score=85.0,
        line_items=[
            LineItem(description="Consulting Services", quantity=10, unit_price=100.00, total=1000.00),
        ]
    )

    print("=" * 60)
    print("  Invoice Exporter - Test")
    print("=" * 60)

    exporter = InvoiceExporter()

    # Test each format
    for format_name in exporter.FORMATS:
        try:
            content = exporter.export([invoice], format_name)
            print(f"\n{format_name.upper()} Export: ✓")
            if format_name == 'json':
                print(content[:200] + "...")
        except Exception as e:
            print(f"\n{format_name.upper()} Export: ✗ ({e})")
