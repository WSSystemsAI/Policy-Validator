# invoice_extractor.py - Core Invoice Data Extraction Engine
# Extracts structured data from invoices and receipts

import re
import json
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

class DocumentType(Enum):
    INVOICE = "invoice"
    RECEIPT = "receipt"
    BILL = "bill"
    UNKNOWN = "unknown"

class Currency(Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    CAD = "CAD"
    AUD = "AUD"
    OTHER = "OTHER"

@dataclass
class LineItem:
    """Individual line item on an invoice."""
    description: str
    quantity: float = 1.0
    unit_price: float = 0.0
    total: float = 0.0
    tax: float = 0.0
    category: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

@dataclass
class ExtractedInvoice:
    """Structured invoice data."""
    # Document info
    document_type: DocumentType = DocumentType.UNKNOWN
    invoice_number: str = ""
    po_number: str = ""

    # Dates
    invoice_date: str = ""
    due_date: str = ""

    # Vendor info
    vendor_name: str = ""
    vendor_address: str = ""
    vendor_phone: str = ""
    vendor_email: str = ""
    vendor_tax_id: str = ""

    # Customer info
    customer_name: str = ""
    customer_address: str = ""
    customer_email: str = ""

    # Financial
    currency: Currency = Currency.USD
    subtotal: float = 0.0
    tax_amount: float = 0.0
    tax_rate: float = 0.0
    discount: float = 0.0
    shipping: float = 0.0
    total: float = 0.0
    amount_paid: float = 0.0
    balance_due: float = 0.0

    # Line items
    line_items: List[LineItem] = field(default_factory=list)

    # Payment info
    payment_terms: str = ""
    payment_method: str = ""
    bank_details: str = ""

    # Metadata
    raw_text: str = ""
    confidence_score: float = 0.0
    extraction_method: str = ""
    processed_at: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON export."""
        data = asdict(self)
        data['document_type'] = self.document_type.value
        data['currency'] = self.currency.value
        data['line_items'] = [item.to_dict() for item in self.line_items]
        return data

    def to_json(self) -> str:
        """Export as JSON string."""
        return json.dumps(self.to_dict(), indent=2)


class InvoiceExtractor:
    """
    Extract structured data from invoice text.
    Works with OCR output or raw text.
    """

    def __init__(self):
        self.patterns = self._compile_patterns()

    def _compile_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for common invoice fields."""
        return {
            # Invoice numbers
            'invoice_number': re.compile(
                r'(?:invoice|inv|bill|receipt)[\s#:]*([A-Z0-9\-]+)',
                re.IGNORECASE
            ),
            'po_number': re.compile(
                r'(?:p\.?o\.?|purchase\s*order)[\s#:]*([A-Z0-9\-]+)',
                re.IGNORECASE
            ),

            # Dates
            'date': re.compile(
                r'(?:date|dated|invoice\s*date|bill\s*date)[\s:]*'
                r'(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}|\w+\s+\d{1,2},?\s*\d{4})',
                re.IGNORECASE
            ),
            'due_date': re.compile(
                r'(?:due\s*date|payment\s*due|due\s*by)[\s:]*'
                r'(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}|\w+\s+\d{1,2},?\s*\d{4})',
                re.IGNORECASE
            ),

            # Money amounts
            'total': re.compile(
                r'(?:total|grand\s*total|amount\s*due|total\s*due|balance\s*due)[\s:]*'
                r'[\$£€]?\s*([\d,]+\.?\d*)',
                re.IGNORECASE
            ),
            'subtotal': re.compile(
                r'(?:subtotal|sub\s*total|net\s*amount)[\s:]*'
                r'[\$£€]?\s*([\d,]+\.?\d*)',
                re.IGNORECASE
            ),
            'tax': re.compile(
                r'(?:tax|vat|gst|hst|sales\s*tax)[\s:]*'
                r'[\$£€]?\s*([\d,]+\.?\d*)',
                re.IGNORECASE
            ),
            'tax_rate': re.compile(
                r'(?:tax|vat|gst)\s*(?:rate)?[\s:@]*(\d+\.?\d*)\s*%',
                re.IGNORECASE
            ),

            # Contact info
            'email': re.compile(
                r'[\w\.\-]+@[\w\.\-]+\.\w+',
                re.IGNORECASE
            ),
            'phone': re.compile(
                r'(?:phone|tel|fax)[\s:]*'
                r'([\+\d\(\)\-\.\s]{10,20})',
                re.IGNORECASE
            ),
            'phone_standalone': re.compile(
                r'\(?\d{3}\)?[\s\-\.]?\d{3}[\s\-\.]?\d{4}'
            ),

            # Tax IDs
            'tax_id': re.compile(
                r'(?:tax\s*id|ein|vat\s*(?:no|number|#)|gst\s*(?:no|number))[\s:]*'
                r'([A-Z0-9\-]+)',
                re.IGNORECASE
            ),

            # Payment
            'payment_terms': re.compile(
                r'(?:payment\s*terms|terms)[\s:]*'
                r'(net\s*\d+|due\s*(?:on|upon)\s*receipt|cod|\d+\s*days?)',
                re.IGNORECASE
            ),

            # Currency detection
            'currency_usd': re.compile(r'\$|USD|US\s*Dollars?', re.IGNORECASE),
            'currency_eur': re.compile(r'€|EUR|Euros?', re.IGNORECASE),
            'currency_gbp': re.compile(r'£|GBP|Pounds?', re.IGNORECASE),
        }

    def extract(self, text: str) -> ExtractedInvoice:
        """
        Extract invoice data from text.

        Args:
            text: Raw text from OCR or PDF extraction

        Returns:
            ExtractedInvoice with extracted fields
        """
        invoice = ExtractedInvoice()
        invoice.raw_text = text
        invoice.processed_at = datetime.utcnow().isoformat()
        invoice.extraction_method = "regex"

        # Detect document type
        invoice.document_type = self._detect_document_type(text)

        # Extract invoice numbers
        invoice.invoice_number = self._extract_pattern('invoice_number', text)
        invoice.po_number = self._extract_pattern('po_number', text)

        # Extract dates
        invoice.invoice_date = self._extract_pattern('date', text)
        invoice.due_date = self._extract_pattern('due_date', text)

        # Extract amounts
        invoice.total = self._extract_amount('total', text)
        invoice.subtotal = self._extract_amount('subtotal', text)
        invoice.tax_amount = self._extract_amount('tax', text)

        tax_rate = self._extract_pattern('tax_rate', text)
        if tax_rate:
            try:
                invoice.tax_rate = float(tax_rate)
            except ValueError:
                pass

        # Extract contact info
        emails = self.patterns['email'].findall(text)
        if emails:
            invoice.vendor_email = emails[0]
            if len(emails) > 1:
                invoice.customer_email = emails[1]

        phone = self._extract_pattern('phone', text)
        if not phone:
            phone_match = self.patterns['phone_standalone'].search(text)
            if phone_match:
                phone = phone_match.group()
        invoice.vendor_phone = phone

        # Extract tax ID
        invoice.vendor_tax_id = self._extract_pattern('tax_id', text)

        # Extract payment terms
        invoice.payment_terms = self._extract_pattern('payment_terms', text)

        # Detect currency
        invoice.currency = self._detect_currency(text)

        # Extract vendor/customer names (heuristic: usually at top)
        invoice.vendor_name = self._extract_vendor_name(text)

        # Extract line items
        invoice.line_items = self._extract_line_items(text)

        # Calculate confidence
        invoice.confidence_score = self._calculate_confidence(invoice)

        return invoice

    def _detect_document_type(self, text: str) -> DocumentType:
        """Detect if document is invoice, receipt, or bill."""
        text_lower = text.lower()

        if 'receipt' in text_lower:
            return DocumentType.RECEIPT
        elif 'invoice' in text_lower:
            return DocumentType.INVOICE
        elif 'bill' in text_lower:
            return DocumentType.BILL
        return DocumentType.UNKNOWN

    def _detect_currency(self, text: str) -> Currency:
        """Detect currency used in document."""
        if self.patterns['currency_usd'].search(text):
            return Currency.USD
        elif self.patterns['currency_eur'].search(text):
            return Currency.EUR
        elif self.patterns['currency_gbp'].search(text):
            return Currency.GBP
        return Currency.USD  # Default to USD

    def _extract_pattern(self, pattern_name: str, text: str) -> str:
        """Extract first match for a pattern."""
        pattern = self.patterns.get(pattern_name)
        if pattern:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_amount(self, pattern_name: str, text: str) -> float:
        """Extract monetary amount."""
        value = self._extract_pattern(pattern_name, text)
        if value:
            try:
                # Remove commas and convert
                return float(value.replace(',', ''))
            except ValueError:
                pass
        return 0.0

    def _extract_vendor_name(self, text: str) -> str:
        """Extract vendor name (usually first few lines)."""
        lines = text.strip().split('\n')
        for line in lines[:5]:  # Check first 5 lines
            line = line.strip()
            # Skip lines that look like addresses, dates, or numbers
            if line and len(line) > 2:
                if not re.match(r'^[\d\$\#]', line):
                    if not any(word in line.lower() for word in
                              ['invoice', 'date', 'bill', 'receipt', 'to:', 'from:']):
                        return line
        return ""

    def _extract_line_items(self, text: str) -> List[LineItem]:
        """Extract line items from invoice."""
        items = []

        # Pattern for line items: description followed by quantity and price
        # This is simplified - real invoices vary greatly
        line_pattern = re.compile(
            r'^(.+?)\s+'  # Description
            r'(\d+(?:\.\d+)?)\s*'  # Quantity
            r'[@xX]?\s*'  # Optional separator
            r'[\$£€]?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)\s*'  # Unit price
            r'[\$£€]?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)?\s*$',  # Total (optional)
            re.MULTILINE
        )

        for match in line_pattern.finditer(text):
            try:
                item = LineItem(
                    description=match.group(1).strip(),
                    quantity=float(match.group(2)),
                    unit_price=float(match.group(3).replace(',', '')),
                    total=float(match.group(4).replace(',', '')) if match.group(4) else 0
                )
                if item.total == 0:
                    item.total = item.quantity * item.unit_price
                items.append(item)
            except (ValueError, IndexError):
                continue

        return items

    def _calculate_confidence(self, invoice: ExtractedInvoice) -> float:
        """Calculate confidence score based on extracted fields."""
        score = 0.0
        max_score = 100.0

        # Essential fields (higher weight)
        if invoice.total > 0:
            score += 20
        if invoice.invoice_number:
            score += 15
        if invoice.invoice_date:
            score += 15
        if invoice.vendor_name:
            score += 10

        # Supporting fields
        if invoice.subtotal > 0:
            score += 10
        if invoice.tax_amount >= 0:
            score += 5
        if invoice.vendor_email:
            score += 5
        if invoice.due_date:
            score += 5
        if invoice.line_items:
            score += 10
        if invoice.payment_terms:
            score += 5

        return min(score, max_score)


# =============================================================================
# AI-POWERED EXTRACTION (uses LLM for complex documents)
# =============================================================================

AI_EXTRACTION_PROMPT = """Extract invoice data from this text. Return valid JSON only.

TEXT:
{text}

Return this JSON structure (use null for missing fields):
{{
    "invoice_number": "string",
    "invoice_date": "YYYY-MM-DD",
    "due_date": "YYYY-MM-DD or null",
    "vendor_name": "string",
    "vendor_address": "string",
    "vendor_email": "string or null",
    "vendor_phone": "string or null",
    "customer_name": "string or null",
    "customer_address": "string or null",
    "subtotal": number,
    "tax_amount": number,
    "tax_rate": number or null,
    "total": number,
    "currency": "USD/EUR/GBP/CAD",
    "payment_terms": "string or null",
    "line_items": [
        {{"description": "string", "quantity": number, "unit_price": number, "total": number}}
    ]
}}

JSON:"""


class AIInvoiceExtractor:
    """
    AI-powered invoice extraction for complex documents.
    Uses LLM to understand context and extract data accurately.
    """

    def __init__(self, ai_provider=None):
        """
        Initialize with AI provider.

        Args:
            ai_provider: An object with generate(prompt) method
                        (e.g., from resume-optimizer/api_integration.py)
        """
        self.ai = ai_provider
        self.regex_extractor = InvoiceExtractor()

    def extract(self, text: str, use_ai: bool = True) -> ExtractedInvoice:
        """
        Extract invoice data using AI + regex fallback.

        Args:
            text: Raw text from document
            use_ai: Whether to use AI extraction (falls back to regex if False or fails)

        Returns:
            ExtractedInvoice with extracted data
        """
        if use_ai and self.ai:
            try:
                return self._extract_with_ai(text)
            except Exception as e:
                print(f"AI extraction failed: {e}, falling back to regex")

        return self.regex_extractor.extract(text)

    def _extract_with_ai(self, text: str) -> ExtractedInvoice:
        """Extract using AI."""
        prompt = AI_EXTRACTION_PROMPT.format(text=text[:3000])  # Limit text length

        response = self.ai.generate(prompt)

        # Parse JSON response
        data = self._parse_ai_response(response)

        # Convert to ExtractedInvoice
        invoice = ExtractedInvoice()
        invoice.raw_text = text
        invoice.processed_at = datetime.utcnow().isoformat()
        invoice.extraction_method = "ai"

        # Map fields
        invoice.invoice_number = data.get('invoice_number', '')
        invoice.invoice_date = data.get('invoice_date', '')
        invoice.due_date = data.get('due_date', '')
        invoice.vendor_name = data.get('vendor_name', '')
        invoice.vendor_address = data.get('vendor_address', '')
        invoice.vendor_email = data.get('vendor_email', '')
        invoice.vendor_phone = data.get('vendor_phone', '')
        invoice.customer_name = data.get('customer_name', '')
        invoice.customer_address = data.get('customer_address', '')
        invoice.subtotal = float(data.get('subtotal', 0) or 0)
        invoice.tax_amount = float(data.get('tax_amount', 0) or 0)
        invoice.tax_rate = float(data.get('tax_rate', 0) or 0)
        invoice.total = float(data.get('total', 0) or 0)
        invoice.payment_terms = data.get('payment_terms', '')

        # Currency
        currency_str = data.get('currency', 'USD')
        try:
            invoice.currency = Currency[currency_str]
        except KeyError:
            invoice.currency = Currency.USD

        # Line items
        for item_data in data.get('line_items', []):
            item = LineItem(
                description=item_data.get('description', ''),
                quantity=float(item_data.get('quantity', 1)),
                unit_price=float(item_data.get('unit_price', 0)),
                total=float(item_data.get('total', 0))
            )
            invoice.line_items.append(item)

        invoice.confidence_score = 85.0  # AI extraction is generally more reliable

        return invoice

    def _parse_ai_response(self, response: str) -> dict:
        """Parse JSON from AI response."""
        # Remove markdown code blocks
        response = re.sub(r'```json\s*', '', response, flags=re.IGNORECASE)
        response = re.sub(r'```\s*', '', response)
        response = response.strip()

        # Find JSON object
        start = response.find('{')
        end = response.rfind('}')
        if start != -1 and end > start:
            json_str = response[start:end + 1]
            return json.loads(json_str)

        raise ValueError("Could not parse AI response as JSON")


# =============================================================================
# USAGE EXAMPLE
# =============================================================================

if __name__ == "__main__":
    # Sample invoice text (simulating OCR output)
    sample_text = """
    ACME Corporation
    123 Business Street
    New York, NY 10001
    Phone: (555) 123-4567
    Email: billing@acme.com
    Tax ID: 12-3456789

    INVOICE

    Invoice #: INV-2024-0042
    Date: December 14, 2024
    Due Date: January 14, 2025

    Bill To:
    John Smith
    456 Customer Ave
    Los Angeles, CA 90001

    Description                    Qty    Price      Total
    --------------------------------------------------------
    Web Development Services        40    $150.00    $6,000.00
    Logo Design                      1    $500.00      $500.00
    Monthly Hosting                 12     $29.99      $359.88

    Subtotal:                                       $6,859.88
    Tax (8.5%):                                       $583.09
    Total Due:                                      $7,442.97

    Payment Terms: Net 30

    Thank you for your business!
    """

    print("=" * 60)
    print("  Invoice Extractor - Test")
    print("=" * 60)

    extractor = InvoiceExtractor()
    invoice = extractor.extract(sample_text)

    print(f"\nExtracted Data:")
    print(f"  Invoice #: {invoice.invoice_number}")
    print(f"  Date: {invoice.invoice_date}")
    print(f"  Due Date: {invoice.due_date}")
    print(f"  Vendor: {invoice.vendor_name}")
    print(f"  Email: {invoice.vendor_email}")
    print(f"  Phone: {invoice.vendor_phone}")
    print(f"  Tax ID: {invoice.vendor_tax_id}")
    print(f"  Subtotal: ${invoice.subtotal:.2f}")
    print(f"  Tax ({invoice.tax_rate}%): ${invoice.tax_amount:.2f}")
    print(f"  Total: ${invoice.total:.2f}")
    print(f"  Payment Terms: {invoice.payment_terms}")
    print(f"  Confidence: {invoice.confidence_score}%")
    print(f"\n  Line Items: {len(invoice.line_items)}")
    for item in invoice.line_items:
        print(f"    - {item.description}: {item.quantity} x ${item.unit_price} = ${item.total}")
