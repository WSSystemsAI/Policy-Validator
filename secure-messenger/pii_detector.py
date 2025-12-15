"""
AI-Powered PII Detection System
Uses pattern matching, heuristics, and NLP techniques to detect sensitive information
"""

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class PIIType(Enum):
    """Types of personally identifiable information"""
    SSN = "Social Security Number"
    CREDIT_CARD = "Credit Card Number"
    PHONE = "Phone Number"
    EMAIL = "Email Address"
    ADDRESS = "Physical Address"
    DATE_OF_BIRTH = "Date of Birth"
    PASSPORT = "Passport Number"
    DRIVERS_LICENSE = "Driver's License"
    BANK_ACCOUNT = "Bank Account Number"
    IP_ADDRESS = "IP Address"
    PASSWORD = "Password/Secret"
    API_KEY = "API Key/Token"
    MEDICAL_INFO = "Medical Information"
    FINANCIAL_INFO = "Financial Information"


class RiskLevel(Enum):
    """Risk levels for PII exposure"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class PIIMatch:
    """Represents a detected PII match"""
    pii_type: PIIType
    value: str
    start: int
    end: int
    risk_level: RiskLevel
    confidence: float
    redacted: str


class PIIDetector:
    """AI-powered PII detection engine"""

    def __init__(self):
        self.patterns = self._compile_patterns()
        self.risk_scores = self._define_risk_scores()
        self.keyword_patterns = self._define_keyword_patterns()

    def _compile_patterns(self) -> dict:
        """Compile regex patterns for PII detection"""
        return {
            PIIType.SSN: [
                re.compile(r'\b(\d{3}[-.\s]?\d{2}[-.\s]?\d{4})\b'),
                re.compile(r'\b(SSN|Social Security)[:\s#]*(\d{3}[-.\s]?\d{2}[-.\s]?\d{4})\b', re.IGNORECASE),
            ],
            PIIType.CREDIT_CARD: [
                # Visa
                re.compile(r'\b(4\d{3}[-.\s]?\d{4}[-.\s]?\d{4}[-.\s]?\d{4})\b'),
                # Mastercard
                re.compile(r'\b(5[1-5]\d{2}[-.\s]?\d{4}[-.\s]?\d{4}[-.\s]?\d{4})\b'),
                # Amex
                re.compile(r'\b(3[47]\d{2}[-.\s]?\d{6}[-.\s]?\d{5})\b'),
                # Discover
                re.compile(r'\b(6(?:011|5\d{2})[-.\s]?\d{4}[-.\s]?\d{4}[-.\s]?\d{4})\b'),
                # Generic 16 digit with card context
                re.compile(r'(?:card|credit|debit)[:\s#]*(\d{4}[-.\s]?\d{4}[-.\s]?\d{4}[-.\s]?\d{4})\b', re.IGNORECASE),
            ],
            PIIType.PHONE: [
                re.compile(r'\b(\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})\b'),
                re.compile(r'\b(phone|cell|mobile|tel)[:\s]*(\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})\b', re.IGNORECASE),
            ],
            PIIType.EMAIL: [
                re.compile(r'\b([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\b'),
            ],
            PIIType.ADDRESS: [
                re.compile(r'\b(\d{1,5}\s+[\w\s]{1,30}(?:street|st|avenue|ave|road|rd|boulevard|blvd|drive|dr|lane|ln|way|court|ct|circle|cir|place|pl)\.?(?:\s*(?:apt|apartment|suite|ste|unit|#)\s*\d+)?)\b', re.IGNORECASE),
                re.compile(r'\b(\d{1,5}\s+[\w\s]{1,30},\s*[\w\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)\b', re.IGNORECASE),
            ],
            PIIType.DATE_OF_BIRTH: [
                # Keyword + date formats (MM/DD/YYYY, DD-MM-YYYY, etc.)
                re.compile(r'(?:dob|d\.o\.b|date\s*of\s*birth|birth\s*date|birthday|born)[:\s]*(\d{1,2}[-/\.]\d{1,2}[-/\.]\d{2,4})\b', re.IGNORECASE),
                # Keyword + "is/was/on" + date
                re.compile(r'(?:dob|d\.o\.b|date\s*of\s*birth|birth\s*date|birthday)\s+(?:is|was|:)\s*(\d{1,2}[-/\.]\d{1,2}[-/\.]\d{2,4})\b', re.IGNORECASE),
                re.compile(r'(?:born)\s+(?:on|in)?\s*(\d{1,2}[-/\.]\d{1,2}[-/\.]\d{2,4})\b', re.IGNORECASE),
                # Keyword + spelled month (January 15, 1990 or 15 January 1990)
                re.compile(r'(?:dob|d\.o\.b|date\s*of\s*birth|birth\s*date|birthday|born)[:\s]*(?:on\s+)?(\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{2,4})\b', re.IGNORECASE),
                re.compile(r'(?:dob|d\.o\.b|date\s*of\s*birth|birth\s*date|birthday|born)[:\s]*(?:on\s+)?((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{2,4})\b', re.IGNORECASE),
                # ISO format with keyword (1990-01-15)
                re.compile(r'(?:dob|d\.o\.b|date\s*of\s*birth|birth\s*date|birthday|born)[:\s]*(\d{4}[-/]\d{1,2}[-/]\d{1,2})\b', re.IGNORECASE),
                # Age context with date
                re.compile(r'(?:born|birth)\s+(?:on\s+)?((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b', re.IGNORECASE),
            ],
            PIIType.PASSPORT: [
                re.compile(r'(?:passport)[:\s#]*([A-Z0-9]{6,9})\b', re.IGNORECASE),
            ],
            PIIType.DRIVERS_LICENSE: [
                re.compile(r'(?:driver\'?s?\s*license|DL)[:\s#]*([A-Z0-9]{5,15})\b', re.IGNORECASE),
            ],
            PIIType.BANK_ACCOUNT: [
                re.compile(r'(?:account|acct|routing)[:\s#]*(\d{8,17})\b', re.IGNORECASE),
                re.compile(r'(?:iban)[:\s]*([A-Z]{2}\d{2}[A-Z0-9]{4,30})\b', re.IGNORECASE),
            ],
            PIIType.IP_ADDRESS: [
                re.compile(r'\b((?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?))\b'),
            ],
            PIIType.PASSWORD: [
                re.compile(r'(?:password|passwd|pwd|secret|pin)[:\s]*([^\s]{4,})\b', re.IGNORECASE),
                re.compile(r'(?:password|passwd|pwd|secret|pin)\s+(?:is|was|=|:)\s*([^\s]{4,})\b', re.IGNORECASE),
                re.compile(r'(?:password|passwd|pwd|secret|pin)\s*[=:]\s*["\']?([^\s"\']{4,})["\']?', re.IGNORECASE),
            ],
            PIIType.API_KEY: [
                re.compile(r'(?:api[_-]?key|token|secret[_-]?key|access[_-]?token)[:\s]*([a-zA-Z0-9_-]{20,})\b', re.IGNORECASE),
                re.compile(r'\b(sk-[a-zA-Z0-9]{20,})\b'),  # OpenAI style
                re.compile(r'\b(ghp_[a-zA-Z0-9]{36})\b'),  # GitHub token
                re.compile(r'\b(AKIA[0-9A-Z]{16})\b'),  # AWS access key
            ],
        }

    def _define_risk_scores(self) -> dict:
        """Define risk levels for each PII type"""
        return {
            PIIType.SSN: RiskLevel.CRITICAL,
            PIIType.CREDIT_CARD: RiskLevel.CRITICAL,
            PIIType.BANK_ACCOUNT: RiskLevel.CRITICAL,
            PIIType.PASSWORD: RiskLevel.CRITICAL,
            PIIType.API_KEY: RiskLevel.CRITICAL,
            PIIType.PASSPORT: RiskLevel.HIGH,
            PIIType.DRIVERS_LICENSE: RiskLevel.HIGH,
            PIIType.DATE_OF_BIRTH: RiskLevel.HIGH,
            PIIType.MEDICAL_INFO: RiskLevel.HIGH,
            PIIType.FINANCIAL_INFO: RiskLevel.HIGH,
            PIIType.ADDRESS: RiskLevel.MEDIUM,
            PIIType.PHONE: RiskLevel.MEDIUM,
            PIIType.EMAIL: RiskLevel.LOW,
            PIIType.IP_ADDRESS: RiskLevel.LOW,
        }

    def _define_keyword_patterns(self) -> dict:
        """Define keyword-based detection for contextual PII"""
        return {
            PIIType.MEDICAL_INFO: [
                r'\b(diagnosis|diagnosed|prescription|medication|symptoms?|treatment|patient|medical\s+record|health\s+condition|blood\s+type|allergies?|surgery|hospital)\b'
            ],
            PIIType.FINANCIAL_INFO: [
                r'\b(salary|income|tax\s+return|net\s+worth|investment|stock|portfolio|mortgage|loan\s+amount|debt|credit\s+score)\b'
            ],
        }

    def _redact_value(self, value: str, pii_type: PIIType) -> str:
        """Create a redacted version of the PII"""
        if pii_type == PIIType.EMAIL:
            parts = value.split('@')
            if len(parts) == 2:
                return f"{parts[0][0]}***@{parts[1]}"
        elif pii_type == PIIType.PHONE:
            digits = re.sub(r'\D', '', value)
            if len(digits) >= 4:
                return f"***-***-{digits[-4:]}"
        elif pii_type == PIIType.CREDIT_CARD:
            digits = re.sub(r'\D', '', value)
            if len(digits) >= 4:
                return f"****-****-****-{digits[-4:]}"
        elif pii_type == PIIType.SSN:
            digits = re.sub(r'\D', '', value)
            if len(digits) >= 4:
                return f"***-**-{digits[-4:]}"
        elif pii_type in [PIIType.PASSWORD, PIIType.API_KEY]:
            return "*" * min(len(value), 16)

        # Default redaction
        if len(value) > 4:
            return value[:2] + "*" * (len(value) - 4) + value[-2:]
        return "*" * len(value)

    def _calculate_confidence(self, pii_type: PIIType, value: str, context: str) -> float:
        """Calculate confidence score for a detection"""
        confidence = 0.7  # Base confidence

        # Luhn algorithm for credit cards
        if pii_type == PIIType.CREDIT_CARD:
            digits = re.sub(r'\D', '', value)
            if self._luhn_check(digits):
                confidence += 0.25
            else:
                confidence -= 0.3

        # SSN validation
        elif pii_type == PIIType.SSN:
            digits = re.sub(r'\D', '', value)
            if len(digits) == 9:
                # Check for invalid SSN patterns
                if digits[:3] in ['000', '666'] or digits[:3] >= '900':
                    confidence -= 0.3
                elif digits[3:5] == '00' or digits[5:] == '0000':
                    confidence -= 0.3
                else:
                    confidence += 0.2

        # Context keywords boost confidence
        context_keywords = {
            PIIType.SSN: ['ssn', 'social security', 'social sec'],
            PIIType.CREDIT_CARD: ['card', 'credit', 'debit', 'visa', 'mastercard', 'amex'],
            PIIType.PHONE: ['phone', 'cell', 'mobile', 'call', 'text', 'tel'],
            PIIType.EMAIL: ['email', 'mail', 'contact', '@'],
            PIIType.ADDRESS: ['address', 'live', 'residence', 'home', 'ship'],
            PIIType.PASSWORD: ['password', 'pwd', 'secret', 'credential'],
            PIIType.API_KEY: ['api', 'key', 'token', 'secret', 'auth'],
        }

        if pii_type in context_keywords:
            for keyword in context_keywords[pii_type]:
                if keyword.lower() in context.lower():
                    confidence += 0.1
                    break

        return min(max(confidence, 0.0), 1.0)

    def _luhn_check(self, card_number: str) -> bool:
        """Validate credit card number using Luhn algorithm"""
        def digits_of(n):
            return [int(d) for d in str(n)]

        digits = digits_of(card_number)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(digits_of(d * 2))
        return checksum % 10 == 0

    def detect(self, text: str) -> list[PIIMatch]:
        """
        Detect all PII in the given text

        Args:
            text: The text to analyze

        Returns:
            List of PIIMatch objects for detected PII
        """
        matches = []
        seen_positions = set()

        # Pattern-based detection
        for pii_type, patterns in self.patterns.items():
            for pattern in patterns:
                for match in pattern.finditer(text):
                    # Get the actual value (last group or full match)
                    groups = match.groups()
                    value = groups[-1] if groups else match.group(0)
                    start = match.start(len(groups)) if groups else match.start()
                    end = match.end(len(groups)) if groups else match.end()

                    # Avoid duplicate detections at same position
                    pos_key = (start, end)
                    if pos_key in seen_positions:
                        continue
                    seen_positions.add(pos_key)

                    # Get context for confidence calculation
                    context_start = max(0, start - 50)
                    context_end = min(len(text), end + 50)
                    context = text[context_start:context_end]

                    confidence = self._calculate_confidence(pii_type, value, context)

                    if confidence >= 0.5:  # Minimum confidence threshold
                        matches.append(PIIMatch(
                            pii_type=pii_type,
                            value=value,
                            start=start,
                            end=end,
                            risk_level=self.risk_scores[pii_type],
                            confidence=confidence,
                            redacted=self._redact_value(value, pii_type)
                        ))

        # Keyword-based contextual detection
        for pii_type, keyword_patterns in self.keyword_patterns.items():
            for kw_pattern in keyword_patterns:
                if re.search(kw_pattern, text, re.IGNORECASE):
                    # Add a contextual warning (no specific value to redact)
                    matches.append(PIIMatch(
                        pii_type=pii_type,
                        value="[Contextual Detection]",
                        start=0,
                        end=0,
                        risk_level=self.risk_scores[pii_type],
                        confidence=0.6,
                        redacted="[REDACTED]"
                    ))
                    break  # Only add once per type

        return sorted(matches, key=lambda x: x.risk_level.value, reverse=True)

    def redact_text(self, text: str, matches: Optional[list[PIIMatch]] = None) -> str:
        """
        Redact all detected PII from the text

        Args:
            text: The text to redact
            matches: Optional pre-computed matches

        Returns:
            Text with PII redacted
        """
        if matches is None:
            matches = self.detect(text)

        # Sort by position (reverse) to avoid index shifting
        position_matches = [m for m in matches if m.start > 0 or m.end > 0]
        position_matches.sort(key=lambda x: x.start, reverse=True)

        redacted_text = text
        for match in position_matches:
            redacted_text = (
                redacted_text[:match.start] +
                f"[{match.pii_type.value}: {match.redacted}]" +
                redacted_text[match.end:]
            )

        return redacted_text


class RiskAnalyzer:
    """Analyzes overall risk of a message"""

    def __init__(self, detector: PIIDetector):
        self.detector = detector

    def analyze(self, text: str) -> dict:
        """
        Perform comprehensive risk analysis on text

        Returns:
            Dictionary containing risk assessment
        """
        matches = self.detector.detect(text)

        if not matches:
            return {
                'overall_risk': 'LOW',
                'risk_score': 0,
                'pii_count': 0,
                'pii_types': [],
                'warnings': [],
                'recommendations': ['No sensitive information detected. Standard encryption recommended.'],
                'encryption_recommendation': 2048,
                'matches': []
            }

        # Calculate overall risk score
        risk_weights = {
            RiskLevel.LOW: 1,
            RiskLevel.MEDIUM: 3,
            RiskLevel.HIGH: 7,
            RiskLevel.CRITICAL: 10
        }

        total_risk = sum(risk_weights[m.risk_level] * m.confidence for m in matches)
        max_risk_level = max(matches, key=lambda m: m.risk_level.value).risk_level

        # Determine overall risk category
        if max_risk_level == RiskLevel.CRITICAL or total_risk >= 20:
            overall_risk = 'CRITICAL'
            encryption_rec = 4096
        elif max_risk_level == RiskLevel.HIGH or total_risk >= 10:
            overall_risk = 'HIGH'
            encryption_rec = 4096
        elif total_risk >= 5:
            overall_risk = 'MEDIUM'
            encryption_rec = 3072
        else:
            overall_risk = 'LOW'
            encryption_rec = 2048

        # Generate warnings
        warnings = []
        pii_types = list(set(m.pii_type.value for m in matches))

        for match in matches:
            if match.risk_level == RiskLevel.CRITICAL:
                warnings.append(f"CRITICAL: {match.pii_type.value} detected - High risk of identity theft/fraud")
            elif match.risk_level == RiskLevel.HIGH:
                warnings.append(f"WARNING: {match.pii_type.value} detected - Sensitive personal information")

        # Generate recommendations
        recommendations = []
        if overall_risk == 'CRITICAL':
            recommendations.append("Use maximum 4096-bit encryption for this message")
            recommendations.append("Consider removing sensitive data before sending")
            recommendations.append("Verify recipient identity before transmission")
        elif overall_risk == 'HIGH':
            recommendations.append("Strong 4096-bit encryption recommended")
            recommendations.append("Review message for unnecessary sensitive data")
        elif overall_risk == 'MEDIUM':
            recommendations.append("3072-bit encryption recommended for this content")
        else:
            recommendations.append("Standard 2048-bit encryption is sufficient")

        return {
            'overall_risk': overall_risk,
            'risk_score': round(total_risk, 2),
            'pii_count': len(matches),
            'pii_types': pii_types,
            'warnings': warnings,
            'recommendations': recommendations,
            'encryption_recommendation': encryption_rec,
            'matches': [
                {
                    'type': m.pii_type.value,
                    'risk_level': m.risk_level.name,
                    'confidence': round(m.confidence * 100),
                    'redacted': m.redacted,
                    'start': m.start,
                    'end': m.end
                }
                for m in matches
            ]
        }
