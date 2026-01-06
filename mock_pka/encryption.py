"""
Encryption utilities for PhilHealth Mock PKA System.

Implements AES-256-CBC encryption/decryption compatible with PhilHealth PKA.
"""
import base64
import hashlib
import json
import os
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad


class PKAEncryption:
    """
    AES-256-CBC encryption handler for PKA communication.

    The encrypted payload format:
    {
        "doc": "<base64 encoded encrypted data>",
        "iv": "<base64 encoded initialization vector>",
        "hash": "<sha256 hash of original data>"
    }
    """

    def __init__(self, cipher_key: str):
        """
        Initialize with cipher key.

        Args:
            cipher_key: 32-character string for AES-256
        """
        if len(cipher_key) != 32:
            raise ValueError("Cipher key must be exactly 32 characters for AES-256")
        self.key = cipher_key.encode('utf-8')

    def encrypt(self, plaintext: str) -> dict:
        """
        Encrypt plaintext using AES-256-CBC.

        Args:
            plaintext: String data to encrypt

        Returns:
            Dictionary with 'doc', 'iv', and 'hash' keys
        """
        # Generate random IV
        iv = os.urandom(16)

        # Create cipher
        cipher = AES.new(self.key, AES.MODE_CBC, iv)

        # Pad and encrypt
        padded_data = pad(plaintext.encode('utf-8'), AES.block_size)
        encrypted_data = cipher.encrypt(padded_data)

        # Generate hash of original data
        data_hash = hashlib.sha256(plaintext.encode('utf-8')).hexdigest()

        return {
            'doc': base64.b64encode(encrypted_data).decode('utf-8'),
            'iv': base64.b64encode(iv).decode('utf-8'),
            'hash': data_hash
        }

    def decrypt(self, encrypted_payload: dict) -> str:
        """
        Decrypt encrypted payload.

        Args:
            encrypted_payload: Dictionary with 'doc', 'iv', and 'hash' keys

        Returns:
            Decrypted plaintext string

        Raises:
            ValueError: If hash verification fails
        """
        # Decode from base64
        encrypted_data = base64.b64decode(encrypted_payload['doc'])
        iv = base64.b64decode(encrypted_payload['iv'])
        expected_hash = encrypted_payload['hash']

        # Create cipher and decrypt
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        decrypted_padded = cipher.decrypt(encrypted_data)
        decrypted_data = unpad(decrypted_padded, AES.block_size)
        plaintext = decrypted_data.decode('utf-8')

        # Verify hash
        actual_hash = hashlib.sha256(plaintext.encode('utf-8')).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError("Hash verification failed - data integrity compromised")

        return plaintext

    def encrypt_json(self, data: dict) -> dict:
        """
        Encrypt a dictionary as JSON.

        Args:
            data: Dictionary to encrypt

        Returns:
            Encrypted payload dictionary
        """
        json_string = json.dumps(data, separators=(',', ':'))
        return self.encrypt(json_string)

    def decrypt_json(self, encrypted_payload: dict) -> dict:
        """
        Decrypt payload and parse as JSON.

        Args:
            encrypted_payload: Encrypted payload dictionary

        Returns:
            Decrypted dictionary
        """
        plaintext = self.decrypt(encrypted_payload)
        return json.loads(plaintext)
