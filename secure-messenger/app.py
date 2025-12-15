"""
Secure Messenger - AI-Powered Email & Social Media Encryption
A web application for detecting PII and encrypting sensitive communications
"""

from flask import Flask, render_template, request, jsonify, session
from encryption import SecureEncryption, get_key_strength_info
from pii_detector import PIIDetector, RiskAnalyzer
import secrets
import os

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# Initialize components
detector = PIIDetector()
analyzer = RiskAnalyzer(detector)


@app.route('/')
def index():
    """Render the main application page"""
    return render_template('index.html')


@app.route('/api/generate-keys', methods=['POST'])
def generate_keys():
    """Generate a new RSA keypair"""
    try:
        data = request.get_json()
        key_size = int(data.get('key_size', 4096))

        if key_size not in [2048, 3072, 4096]:
            return jsonify({'error': 'Invalid key size. Use 2048, 3072, or 4096'}), 400

        encryption = SecureEncryption(key_size=key_size)
        private_key, public_key = encryption.generate_keypair()

        key_info = get_key_strength_info(key_size)

        return jsonify({
            'success': True,
            'private_key': private_key,
            'public_key': public_key,
            'key_info': key_info
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/analyze', methods=['POST'])
def analyze_text():
    """Analyze text for PII and risk"""
    try:
        data = request.get_json()
        text = data.get('text', '')

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        # Perform risk analysis
        analysis = analyzer.analyze(text)

        return jsonify({
            'success': True,
            'analysis': analysis
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/redact', methods=['POST'])
def redact_text():
    """Redact PII from text"""
    try:
        data = request.get_json()
        text = data.get('text', '')

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        redacted = detector.redact_text(text)

        return jsonify({
            'success': True,
            'redacted_text': redacted
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/encrypt', methods=['POST'])
def encrypt_message():
    """Encrypt a message using recipient's public key"""
    try:
        data = request.get_json()
        message = data.get('message', '')
        public_key = data.get('public_key', '')
        auto_redact = data.get('auto_redact', False)

        if not message:
            return jsonify({'error': 'No message provided'}), 400
        if not public_key:
            return jsonify({'error': 'No public key provided'}), 400

        # Optionally redact PII before encryption
        if auto_redact:
            message = detector.redact_text(message)

        # Encrypt the message
        encryption = SecureEncryption()
        encrypted = encryption.encrypt_message(message, public_key)

        return jsonify({
            'success': True,
            'encrypted_message': encrypted,
            'message_length': len(message),
            'encrypted_length': len(encrypted)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/decrypt', methods=['POST'])
def decrypt_message():
    """Decrypt a message using private key"""
    try:
        data = request.get_json()
        encrypted_message = data.get('encrypted_message', '')
        private_key = data.get('private_key', '')

        if not encrypted_message:
            return jsonify({'error': 'No encrypted message provided'}), 400
        if not private_key:
            return jsonify({'error': 'No private key provided'}), 400

        # Decrypt the message
        encryption = SecureEncryption()
        decrypted = encryption.decrypt_message(encrypted_message, private_key)

        return jsonify({
            'success': True,
            'decrypted_message': decrypted
        })

    except Exception as e:
        return jsonify({'error': 'Decryption failed. Check your private key and encrypted message.'}), 500


@app.route('/api/security-check', methods=['POST'])
def security_check():
    """Perform comprehensive security check on a message"""
    try:
        data = request.get_json()
        text = data.get('text', '')

        if not text:
            return jsonify({'error': 'No text provided'}), 400

        # Full analysis
        analysis = analyzer.analyze(text)

        # Additional security checks
        security_issues = []

        # Check for common security anti-patterns
        if len(text) > 10000:
            security_issues.append({
                'type': 'warning',
                'message': 'Large message size may indicate embedded data or attachments'
            })

        # Check for base64 encoded content (might hide data)
        import re
        if re.search(r'[A-Za-z0-9+/]{50,}={0,2}', text):
            security_issues.append({
                'type': 'info',
                'message': 'Possible Base64 encoded content detected'
            })

        # Check for URLs
        url_count = len(re.findall(r'https?://[^\s]+', text))
        if url_count > 0:
            security_issues.append({
                'type': 'info',
                'message': f'{url_count} URL(s) detected - verify links before sharing'
            })

        return jsonify({
            'success': True,
            'analysis': analysis,
            'security_issues': security_issues,
            'is_safe': analysis['overall_risk'] in ['LOW', 'MEDIUM'] and len(security_issues) == 0
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("  SECURE MESSENGER - AI-Powered Encryption System")
    print("=" * 60)
    print("\n  Starting server at http://localhost:5000")
    print("\n  Features:")
    print("    - AI-powered PII detection")
    print("    - RSA + AES-256-GCM hybrid encryption")
    print("    - Risk analysis & smart recommendations")
    print("    - Automatic sensitive data redaction")
    print("\n" + "=" * 60 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
