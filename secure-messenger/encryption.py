"""
RSA Encryption Module for Secure Messenger
Provides public/private key encryption with military-grade security
"""

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import base64
import os
import json


class SecureEncryption:
    """Handles RSA + AES hybrid encryption for secure message transmission"""

    def __init__(self, key_size: int = 4096):
        """
        Initialize encryption with specified key size

        Args:
            key_size: RSA key size in bits (2048, 3072, or 4096)
        """
        self.key_size = key_size
        self.private_key = None
        self.public_key = None

    def generate_keypair(self) -> tuple[str, str]:
        """
        Generate a new RSA keypair

        Returns:
            Tuple of (private_key_pem, public_key_pem)
        """
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=self.key_size,
            backend=default_backend()
        )
        self.public_key = self.private_key.public_key()

        private_pem = self.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ).decode('utf-8')

        public_pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ).decode('utf-8')

        return private_pem, public_pem

    def load_public_key(self, public_pem: str):
        """Load a public key from PEM format"""
        self.public_key = serialization.load_pem_public_key(
            public_pem.encode('utf-8'),
            backend=default_backend()
        )

    def load_private_key(self, private_pem: str):
        """Load a private key from PEM format"""
        self.private_key = serialization.load_pem_private_key(
            private_pem.encode('utf-8'),
            password=None,
            backend=default_backend()
        )
        self.public_key = self.private_key.public_key()

    def encrypt_message(self, message: str, recipient_public_key: str) -> str:
        """
        Encrypt a message using hybrid RSA+AES encryption

        This uses AES-256-GCM for the message (fast, secure)
        and RSA-OAEP for the AES key (asymmetric)

        Args:
            message: The plaintext message to encrypt
            recipient_public_key: Recipient's public key in PEM format

        Returns:
            Base64 encoded encrypted package
        """
        # Load recipient's public key
        pub_key = serialization.load_pem_public_key(
            recipient_public_key.encode('utf-8'),
            backend=default_backend()
        )

        # Generate random AES key and IV
        aes_key = os.urandom(32)  # 256-bit key
        iv = os.urandom(12)  # 96-bit IV for GCM

        # Encrypt message with AES-GCM
        cipher = Cipher(
            algorithms.AES(aes_key),
            modes.GCM(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(message.encode('utf-8')) + encryptor.finalize()
        auth_tag = encryptor.tag

        # Encrypt AES key with RSA-OAEP
        encrypted_key = pub_key.encrypt(
            aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        # Package everything together
        package = {
            'encrypted_key': base64.b64encode(encrypted_key).decode('utf-8'),
            'iv': base64.b64encode(iv).decode('utf-8'),
            'ciphertext': base64.b64encode(ciphertext).decode('utf-8'),
            'auth_tag': base64.b64encode(auth_tag).decode('utf-8'),
            'version': '1.0',
            'algorithm': 'RSA-OAEP+AES-256-GCM'
        }

        return base64.b64encode(json.dumps(package).encode('utf-8')).decode('utf-8')

    def decrypt_message(self, encrypted_package: str, private_key_pem: str) -> str:
        """
        Decrypt a message using the private key

        Args:
            encrypted_package: Base64 encoded encrypted package
            private_key_pem: Private key in PEM format

        Returns:
            Decrypted plaintext message
        """
        # Load private key
        priv_key = serialization.load_pem_private_key(
            private_key_pem.encode('utf-8'),
            password=None,
            backend=default_backend()
        )

        # Decode package
        package = json.loads(base64.b64decode(encrypted_package).decode('utf-8'))

        encrypted_key = base64.b64decode(package['encrypted_key'])
        iv = base64.b64decode(package['iv'])
        ciphertext = base64.b64decode(package['ciphertext'])
        auth_tag = base64.b64decode(package['auth_tag'])

        # Decrypt AES key with RSA
        aes_key = priv_key.decrypt(
            encrypted_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        # Decrypt message with AES-GCM
        cipher = Cipher(
            algorithms.AES(aes_key),
            modes.GCM(iv, auth_tag),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()

        return plaintext.decode('utf-8')


def get_key_strength_info(key_size: int) -> dict:
    """Get security information about a key size"""
    strengths = {
        2048: {
            'level': 'Standard',
            'bits_security': 112,
            'description': 'Suitable for general use until 2030',
            'color': 'yellow'
        },
        3072: {
            'level': 'Strong',
            'bits_security': 128,
            'description': 'Recommended for sensitive data',
            'color': 'blue'
        },
        4096: {
            'level': 'Maximum',
            'bits_security': 140,
            'description': 'Highest security for critical data',
            'color': 'green'
        }
    }
    return strengths.get(key_size, strengths[4096])
