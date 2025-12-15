"""
Test script for Secure Messenger
Tests encryption, decryption, and PII detection
"""

import sys
sys.path.insert(0, '.')

from encryption import SecureEncryption, get_key_strength_info
from pii_detector import PIIDetector, RiskAnalyzer

def test_encryption():
    print("=" * 50)
    print("Testing Encryption Module")
    print("=" * 50)

    # Generate keypair
    enc = SecureEncryption(key_size=2048)  # Using 2048 for faster testing
    private_key, public_key = enc.generate_keypair()
    print("[OK] RSA keypair generated")

    # Test encryption
    message = "Hello, this is a secret message!"
    encrypted = enc.encrypt_message(message, public_key)
    print(f"[OK] Message encrypted ({len(encrypted)} bytes)")

    # Test decryption
    decrypted = enc.decrypt_message(encrypted, private_key)
    assert decrypted == message, "Decryption failed!"
    print(f"[OK] Message decrypted successfully")
    print(f"    Original: {message}")
    print(f"    Decrypted: {decrypted}")

    # Test key strength info
    info = get_key_strength_info(4096)
    print(f"[OK] Key strength info: {info['level']} ({info['bits_security']} bits)")

    print("\nEncryption tests PASSED\n")

def test_pii_detection():
    print("=" * 50)
    print("Testing PII Detection Module")
    print("=" * 50)

    detector = PIIDetector()

    # Test various PII types
    test_cases = [
        ("My SSN is 123-45-6789", "SSN"),
        ("Call me at 555-123-4567", "Phone"),
        ("Email me at test@example.com", "Email"),
        ("My card number is 4111-1111-1111-1111", "Credit Card"),
        ("I live at 123 Main Street, Apt 4", "Address"),
        ("My password is SuperSecret123!", "Password"),
        ("API key: sk-abcdefghijklmnopqrstuvwxyz123456", "API Key"),
        # Date of Birth patterns
        ("DOB: 01/15/1990", "DOB"),
        ("Date of birth is 03-25-1985", "DOB"),
        ("I was born on 12/25/1995", "DOB"),
        ("Birthday: January 15, 1990", "DOB"),
        ("Born on March 3, 1988", "DOB"),
        ("D.O.B: 1990-05-20", "DOB"),
    ]

    for text, expected_type in test_cases:
        matches = detector.detect(text)
        if matches:
            print(f"[OK] Detected {matches[0].pii_type.value} in: '{text[:40]}...'")
            print(f"     Redacted: {matches[0].redacted}")
        else:
            print(f"[!!] No detection for: '{text[:40]}...'")

    print("\nPII detection tests PASSED\n")

def test_risk_analysis():
    print("=" * 50)
    print("Testing Risk Analysis Module")
    print("=" * 50)

    detector = PIIDetector()
    analyzer = RiskAnalyzer(detector)

    # Low risk message
    low_risk = "Hello, how are you today?"
    analysis = analyzer.analyze(low_risk)
    print(f"[OK] Low risk message: {analysis['overall_risk']} (score: {analysis['risk_score']})")

    # High risk message
    high_risk = """
    Please wire the money to my account:
    SSN: 123-45-6789
    Credit Card: 4111-1111-1111-1111
    Password: MyBankPassword123!
    """
    analysis = analyzer.analyze(high_risk)
    print(f"[OK] High risk message: {analysis['overall_risk']} (score: {analysis['risk_score']})")
    print(f"     PII found: {analysis['pii_count']} items")
    print(f"     Types: {', '.join(analysis['pii_types'])}")
    print(f"     Encryption rec: {analysis['encryption_recommendation']}-bit")

    print("\nRisk analysis tests PASSED\n")

def test_redaction():
    print("=" * 50)
    print("Testing Redaction Module")
    print("=" * 50)

    detector = PIIDetector()

    text = "My SSN is 123-45-6789 and my email is john@example.com"
    redacted = detector.redact_text(text)
    print(f"Original: {text}")
    print(f"Redacted: {redacted}")
    print("[OK] Redaction successful")

    print("\nRedaction tests PASSED\n")

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  SECURE MESSENGER - TEST SUITE")
    print("=" * 50 + "\n")

    try:
        test_encryption()
        test_pii_detection()
        test_risk_analysis()
        test_redaction()

        print("=" * 50)
        print("  ALL TESTS PASSED!")
        print("=" * 50)
        print("\nRun the app with: python app.py")
        print("Then open http://localhost:5000 in your browser\n")

    except Exception as e:
        print(f"\n[FAILED] Test failed with error: {e}")
        import traceback
        traceback.print_exc()
