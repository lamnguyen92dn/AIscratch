"""Data encryption service for securing code data during processing and at rest."""

import os
import base64
import hashlib
from typing import Optional, Union, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend


class EncryptionConfig:
    """Configuration for encryption service."""

    def __init__(
        self,
        encryption_key: Optional[str] = None,
        salt: Optional[bytes] = None,
        iterations: int = 100000,
    ):
        """Initialize encryption configuration.
        
        Args:
            encryption_key: Base encryption key. If None, reads from environment.
            salt: Salt for key derivation. If None, generates new salt.
            iterations: Number of iterations for key derivation.
        """
        self.encryption_key = encryption_key or self._get_encryption_key()
        self.salt = salt or self._generate_salt()
        self.iterations = iterations

    def _get_encryption_key(self) -> str:
        """Get encryption key from environment or generate new one."""
        key = os.getenv("ENCRYPTION_KEY")
        if not key:
            # Generate a new key
            key = Fernet.generate_key().decode()
            print(f"Warning: No ENCRYPTION_KEY found. Generated new key: {key}")
            
            # Try to save to .env file
            env_file = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
            try:
                # Check if .env file exists
                if os.path.exists(env_file):
                    # Read existing content
                    with open(env_file, "r") as f:
                        lines = f.readlines()
                    
                    # Check if ENCRYPTION_KEY already exists (but empty)
                    key_exists = False
                    for i, line in enumerate(lines):
                        if line.startswith("ENCRYPTION_KEY="):
                            lines[i] = f"ENCRYPTION_KEY={key}\n"
                            key_exists = True
                            break
                    
                    # If not exists, append it
                    if not key_exists:
                        lines.append(f"\n# Auto-generated encryption key\nENCRYPTION_KEY={key}\n")
                    
                    # Write back to file
                    with open(env_file, "w") as f:
                        f.writelines(lines)
                    
                    print(f"✓ ENCRYPTION_KEY has been saved to .env file")
                    print("⚠ Please restart the application to load the new key")
                else:
                    # Create new .env file
                    with open(env_file, "w") as f:
                        f.write(f"# Auto-generated encryption key\nENCRYPTION_KEY={key}\n")
                    print(f"✓ Created .env file with ENCRYPTION_KEY")
                    print("⚠ Please restart the application to load the new key")
            except Exception as e:
                print(f"✗ Could not save ENCRYPTION_KEY to .env file: {e}")
                print("Please manually add this to your .env file:")
                print(f"ENCRYPTION_KEY={key}")
        return key

    def _generate_salt(self) -> bytes:
        """Generate a random salt."""
        return os.urandom(16)


class EncryptionService:
    """Service for encrypting and decrypting data."""

    def __init__(self, config: Optional[EncryptionConfig] = None):
        """Initialize encryption service.
        
        Args:
            config: Encryption configuration. If None, uses default config.
        """
        self.config = config or EncryptionConfig()
        self._fernet = self._create_fernet()

    def _create_fernet(self) -> Fernet:
        """Create Fernet cipher instance."""
        # Derive a key from the encryption key and salt
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.config.salt,
            iterations=self.config.iterations,
            backend=default_backend(),
        )
        
        # Derive key from password
        key = base64.urlsafe_b64encode(
            kdf.derive(self.config.encryption_key.encode())
        )
        
        return Fernet(key)

    def encrypt_string(self, plaintext: str) -> str:
        """Encrypt a string.
        
        Args:
            plaintext: String to encrypt.
            
        Returns:
            Base64-encoded encrypted string.
        """
        if not plaintext:
            return ""
        
        encrypted_bytes = self._fernet.encrypt(plaintext.encode())
        return base64.urlsafe_b64encode(encrypted_bytes).decode()

    def decrypt_string(self, ciphertext: str) -> str:
        """Decrypt a string.
        
        Args:
            ciphertext: Base64-encoded encrypted string.
            
        Returns:
            Decrypted plaintext string.
        """
        if not ciphertext:
            return ""
        
        encrypted_bytes = base64.urlsafe_b64decode(ciphertext.encode())
        decrypted_bytes = self._fernet.decrypt(encrypted_bytes)
        return decrypted_bytes.decode()

    def encrypt_bytes(self, data: bytes) -> bytes:
        """Encrypt bytes.
        
        Args:
            data: Bytes to encrypt.
            
        Returns:
            Encrypted bytes.
        """
        if not data:
            return b""
        
        return self._fernet.encrypt(data)

    def decrypt_bytes(self, encrypted_data: bytes) -> bytes:
        """Decrypt bytes.
        
        Args:
            encrypted_data: Encrypted bytes.
            
        Returns:
            Decrypted bytes.
        """
        if not encrypted_data:
            return b""
        
        return self._fernet.decrypt(encrypted_data)

    def encrypt_dict(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Encrypt dictionary values.
        
        Args:
            data: Dictionary with string values to encrypt.
            
        Returns:
            Dictionary with encrypted values.
        """
        encrypted = {}
        for key, value in data.items():
            if isinstance(value, str):
                encrypted[key] = self.encrypt_string(value)
            elif isinstance(value, bytes):
                encrypted[key] = base64.urlsafe_b64encode(
                    self.encrypt_bytes(value)
                ).decode()
            else:
                # Convert to string first
                encrypted[key] = self.encrypt_string(str(value))
        return encrypted

    def decrypt_dict(self, encrypted_data: Dict[str, str]) -> Dict[str, str]:
        """Decrypt dictionary values.
        
        Args:
            encrypted_data: Dictionary with encrypted values.
            
        Returns:
            Dictionary with decrypted values.
        """
        decrypted = {}
        for key, value in encrypted_data.items():
            try:
                decrypted[key] = self.decrypt_string(value)
            except Exception:
                # If decryption fails, try as bytes
                try:
                    encrypted_bytes = base64.urlsafe_b64decode(value.encode())
                    decrypted[key] = self.decrypt_bytes(encrypted_bytes).decode()
                except Exception:
                    # If all fails, return original value
                    decrypted[key] = value
        return decrypted

    def hash_data(self, data: Union[str, bytes]) -> str:
        """Create a hash of data for integrity checking.
        
        Args:
            data: Data to hash.
            
        Returns:
            Hex-encoded SHA256 hash.
        """
        if isinstance(data, str):
            data = data.encode()
        
        return hashlib.sha256(data).hexdigest()

    def verify_hash(self, data: Union[str, bytes], expected_hash: str) -> bool:
        """Verify data integrity using hash.
        
        Args:
            data: Data to verify.
            expected_hash: Expected hash value.
            
        Returns:
            True if hash matches, False otherwise.
        """
        actual_hash = self.hash_data(data)
        return actual_hash == expected_hash


class CodeDataEncryption:
    """Specialized encryption for code data."""

    def __init__(self, encryption_service: Optional[EncryptionService] = None):
        """Initialize code data encryption.
        
        Args:
            encryption_service: Encryption service. If None, creates new instance.
        """
        self.encryption_service = encryption_service or EncryptionService()

    def encrypt_code_file(self, file_path: str, content: str) -> Dict[str, str]:
        """Encrypt code file content.
        
        Args:
            file_path: Path to the code file.
            content: File content to encrypt.
            
        Returns:
            Dictionary with encrypted content and metadata.
        """
        encrypted_content = self.encryption_service.encrypt_string(content)
        content_hash = self.encryption_service.hash_data(content)
        
        return {
            "file_path": file_path,
            "encrypted_content": encrypted_content,
            "content_hash": content_hash,
            "encryption_version": "1.0",
        }

    def decrypt_code_file(self, encrypted_data: Dict[str, str]) -> str:
        """Decrypt code file content.
        
        Args:
            encrypted_data: Dictionary with encrypted content.
            
        Returns:
            Decrypted file content.
        """
        encrypted_content = encrypted_data["encrypted_content"]
        decrypted_content = self.encryption_service.decrypt_string(encrypted_content)
        
        # Verify integrity if hash is provided
        if "content_hash" in encrypted_data:
            expected_hash = encrypted_data["content_hash"]
            if not self.encryption_service.verify_hash(decrypted_content, expected_hash):
                raise ValueError("Content integrity check failed")
        
        return decrypted_content

    def encrypt_project_data(
        self,
        project_id: str,
        files: Dict[str, str],
    ) -> Dict[str, Any]:
        """Encrypt entire project data.
        
        Args:
            project_id: Project identifier.
            files: Dictionary mapping file paths to content.
            
        Returns:
            Dictionary with encrypted project data.
        """
        encrypted_files = {}
        for file_path, content in files.items():
            encrypted_files[file_path] = self.encrypt_code_file(file_path, content)
        
        return {
            "project_id": project_id,
            "encrypted_files": encrypted_files,
            "total_files": len(files),
        }

    def decrypt_project_data(
        self,
        encrypted_project: Dict[str, Any],
    ) -> Dict[str, str]:
        """Decrypt entire project data.
        
        Args:
            encrypted_project: Dictionary with encrypted project data.
            
        Returns:
            Dictionary mapping file paths to decrypted content.
        """
        encrypted_files = encrypted_project["encrypted_files"]
        decrypted_files = {}
        
        for file_path, encrypted_data in encrypted_files.items():
            decrypted_files[file_path] = self.decrypt_code_file(encrypted_data)
        
        return decrypted_files


# Global encryption service instance
encryption_service = EncryptionService()
code_encryption = CodeDataEncryption(encryption_service)


def get_encryption_service() -> EncryptionService:
    """Get global encryption service instance."""
    return encryption_service


def get_code_encryption() -> CodeDataEncryption:
    """Get global code encryption instance."""
    return code_encryption
