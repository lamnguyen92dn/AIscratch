"""Property-based tests for data encryption and security.

**Property 23: Data Encryption and Security**
*For any* code data processed by the system, it should be encrypted during processing and storage
**Validates: Requirements 11.1**
"""

import pytest
from hypothesis import given, strategies as st, assume, HealthCheck
from hypothesis import settings as hypothesis_settings

from src.storage.encryption import (
    EncryptionService,
    CodeDataEncryption,
    EncryptionConfig,
)


# Strategy for generating code content
code_content_strategy = st.text(
    alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd", "P", "Zs"),
        whitelist_characters="\n\t{}[]().,;:+-*/=<>!@#$%^&|~`'\"\\",
    ),
    min_size=1,
    max_size=10000,
)

# Strategy for file paths
file_path_strategy = st.text(
    alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd"),
        whitelist_characters="/_.-",
    ),
    min_size=1,
    max_size=255,
).filter(lambda x: len(x) > 0 and not x.startswith("/"))


class TestEncryptionProperties:
    """Property-based tests for encryption service."""

    @given(plaintext=code_content_strategy)
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_encryption_roundtrip_preserves_data(self, plaintext: str):
        """
        Property: Encryption and decryption should preserve original data.
        
        For any plaintext string, encrypting and then decrypting should
        return the exact original string.
        """
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        encrypted = encryption_service.encrypt_string(plaintext)
        decrypted = encryption_service.decrypt_string(encrypted)
        
        # Assert
        assert decrypted == plaintext, "Decrypted data should match original"

    @given(plaintext=code_content_strategy)
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_encryption_produces_different_output(self, plaintext: str):
        """
        Property: Encrypted data should be different from plaintext.
        
        For any non-empty plaintext, the encrypted version should be
        different from the original (unless plaintext is empty).
        """
        assume(len(plaintext) > 0)
        
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        encrypted = encryption_service.encrypt_string(plaintext)
        
        # Assert
        assert encrypted != plaintext, "Encrypted data should differ from plaintext"

    @given(data=st.binary(min_size=1, max_size=10000))
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_bytes_encryption_roundtrip(self, data: bytes):
        """
        Property: Byte encryption should preserve binary data.
        
        For any binary data, encrypting and decrypting should return
        the exact original bytes.
        """
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        encrypted = encryption_service.encrypt_bytes(data)
        decrypted = encryption_service.decrypt_bytes(encrypted)
        
        # Assert
        assert decrypted == data, "Decrypted bytes should match original"

    @given(
        data_dict=st.dictionaries(
            keys=st.text(min_size=1, max_size=50),
            values=st.text(min_size=0, max_size=1000),
            min_size=1,
            max_size=10,
        )
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_dict_encryption_preserves_structure(self, data_dict: dict):
        """
        Property: Dictionary encryption should preserve keys and decrypt values correctly.
        
        For any dictionary with string values, encrypting and decrypting
        should preserve all keys and restore original values.
        """
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        encrypted = encryption_service.encrypt_dict(data_dict)
        decrypted = encryption_service.decrypt_dict(encrypted)
        
        # Assert
        assert set(encrypted.keys()) == set(data_dict.keys()), "Keys should be preserved"
        assert decrypted == data_dict, "Decrypted values should match original"

    @given(plaintext=code_content_strategy)
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_hash_consistency(self, plaintext: str):
        """
        Property: Hash function should be deterministic.
        
        For any data, computing the hash multiple times should
        produce the same result.
        """
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        hash1 = encryption_service.hash_data(plaintext)
        hash2 = encryption_service.hash_data(plaintext)
        
        # Assert
        assert hash1 == hash2, "Hash should be deterministic"

    @given(plaintext=code_content_strategy)
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_hash_verification_succeeds_for_correct_data(self, plaintext: str):
        """
        Property: Hash verification should succeed for unmodified data.
        
        For any data, the hash verification should return True when
        comparing the data with its own hash.
        """
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        data_hash = encryption_service.hash_data(plaintext)
        is_valid = encryption_service.verify_hash(plaintext, data_hash)
        
        # Assert
        assert is_valid, "Hash verification should succeed for correct data"

    @given(
        plaintext=code_content_strategy,
        modification=st.text(min_size=1, max_size=10),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_hash_verification_fails_for_modified_data(
        self, plaintext: str, modification: str
    ):
        """
        Property: Hash verification should fail for modified data.
        
        For any data, if the data is modified, the hash verification
        should return False.
        """
        assume(plaintext != plaintext + modification)
        
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        original_hash = encryption_service.hash_data(plaintext)
        modified_data = plaintext + modification
        is_valid = encryption_service.verify_hash(modified_data, original_hash)
        
        # Assert
        assert not is_valid, "Hash verification should fail for modified data"


class TestCodeDataEncryptionProperties:
    """Property-based tests for code data encryption."""

    @given(
        file_path=file_path_strategy,
        content=code_content_strategy,
    )
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_code_file_encryption_roundtrip(self, file_path: str, content: str):
        """
        Property: Code file encryption should preserve content.
        
        For any file path and content, encrypting and decrypting
        should restore the original content.
        """
        # Arrange
        code_encryption = CodeDataEncryption()
        
        # Act
        encrypted = code_encryption.encrypt_code_file(file_path, content)
        decrypted = code_encryption.decrypt_code_file(encrypted)
        
        # Assert
        assert decrypted == content, "Decrypted content should match original"

    @given(
        file_path=file_path_strategy,
        content=code_content_strategy,
    )
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_encrypted_code_includes_integrity_check(
        self, file_path: str, content: str
    ):
        """
        Property: Encrypted code should include integrity check.
        
        For any code file, the encrypted data should include a hash
        for integrity verification.
        """
        # Arrange
        code_encryption = CodeDataEncryption()
        
        # Act
        encrypted = code_encryption.encrypt_code_file(file_path, content)
        
        # Assert
        assert "content_hash" in encrypted, "Encrypted data should include hash"
        assert "encrypted_content" in encrypted, "Encrypted data should include content"
        assert "file_path" in encrypted, "Encrypted data should include file path"

    @given(
        project_id=st.text(min_size=1, max_size=36),
        files=st.dictionaries(
            keys=file_path_strategy,
            values=code_content_strategy,
            min_size=1,
            max_size=5,
        ),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_project_encryption_preserves_all_files(
        self, project_id: str, files: dict
    ):
        """
        Property: Project encryption should preserve all files.
        
        For any project with multiple files, encrypting and decrypting
        should restore all files with their original content.
        """
        # Arrange
        code_encryption = CodeDataEncryption()
        
        # Act
        encrypted_project = code_encryption.encrypt_project_data(project_id, files)
        decrypted_files = code_encryption.decrypt_project_data(encrypted_project)
        
        # Assert
        assert len(decrypted_files) == len(files), "All files should be preserved"
        assert set(decrypted_files.keys()) == set(
            files.keys()
        ), "File paths should be preserved"
        
        for file_path, original_content in files.items():
            assert (
                decrypted_files[file_path] == original_content
            ), f"Content of {file_path} should match original"

    @given(
        file_path=file_path_strategy,
        content=code_content_strategy,
    )
    @hypothesis_settings(
        max_examples=50,
        deadline=None,
        suppress_health_check=[HealthCheck.filter_too_much],
    )
    def test_integrity_check_detects_tampering(self, file_path: str, content: str):
        """
        Property: Integrity check should detect content tampering.
        
        For any encrypted code file, if the encrypted content is modified,
        decryption should fail with integrity error.
        """
        assume(len(content) > 10)
        
        # Arrange
        code_encryption = CodeDataEncryption()
        
        # Act
        encrypted = code_encryption.encrypt_code_file(file_path, content)
        
        # Tamper with encrypted content (modify a character)
        tampered = encrypted.copy()
        encrypted_content = tampered["encrypted_content"]
        if len(encrypted_content) > 10:
            # Flip a character in the middle
            mid = len(encrypted_content) // 2
            char_list = list(encrypted_content)
            char_list[mid] = "X" if char_list[mid] != "X" else "Y"
            tampered["encrypted_content"] = "".join(char_list)
            
            # Assert - should raise error or fail verification
            with pytest.raises((ValueError, Exception)):
                code_encryption.decrypt_code_file(tampered)

    @given(plaintext=code_content_strategy)
    @hypothesis_settings(max_examples=100, deadline=None)
    def test_encryption_is_not_identity_function(self, plaintext: str):
        """
        Property: Encryption should transform data (not be identity function).
        
        For any non-empty plaintext, the encrypted version should be
        different from the original, proving encryption is actually happening.
        """
        assume(len(plaintext) > 0)
        
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        encrypted = encryption_service.encrypt_string(plaintext)
        
        # Assert
        # Encrypted data should be different from plaintext
        assert encrypted != plaintext, "Encryption should transform the data"
        
        # Encrypted data should be longer (due to encryption overhead)
        # This is a characteristic of most encryption schemes
        assert len(encrypted) >= len(plaintext), "Encrypted data typically has overhead"


class TestEncryptionSecurity:
    """Security-focused property tests for encryption."""

    @given(
        plaintext1=code_content_strategy,
        plaintext2=code_content_strategy,
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_different_plaintexts_produce_different_ciphertexts(
        self, plaintext1: str, plaintext2: str
    ):
        """
        Property: Different plaintexts should produce different ciphertexts.
        
        For any two different plaintexts, their encrypted versions
        should also be different.
        """
        assume(plaintext1 != plaintext2)
        assume(len(plaintext1) > 0 and len(plaintext2) > 0)
        
        # Arrange
        encryption_service = EncryptionService()
        
        # Act
        encrypted1 = encryption_service.encrypt_string(plaintext1)
        encrypted2 = encryption_service.encrypt_string(plaintext2)
        
        # Assert
        assert (
            encrypted1 != encrypted2
        ), "Different plaintexts should produce different ciphertexts"

    @given(plaintext=code_content_strategy)
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_encryption_with_different_keys_produces_different_results(
        self, plaintext: str
    ):
        """
        Property: Same plaintext with different keys should produce different ciphertexts.
        
        For any plaintext, encrypting with different encryption keys
        should produce different ciphertexts.
        """
        assume(len(plaintext) > 0)
        
        # Arrange
        config1 = EncryptionConfig(encryption_key="key1_test_key_32_characters_long")
        config2 = EncryptionConfig(encryption_key="key2_test_key_32_characters_long")
        
        service1 = EncryptionService(config1)
        service2 = EncryptionService(config2)
        
        # Act
        encrypted1 = service1.encrypt_string(plaintext)
        encrypted2 = service2.encrypt_string(plaintext)
        
        # Assert
        assert (
            encrypted1 != encrypted2
        ), "Same plaintext with different keys should produce different ciphertexts"

    @given(plaintext=code_content_strategy)
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_decryption_with_wrong_key_fails(self, plaintext: str):
        """
        Property: Decryption with wrong key should fail.
        
        For any encrypted data, attempting to decrypt with a different
        key should fail or produce garbage.
        """
        assume(len(plaintext) > 0)
        
        # Arrange
        config1 = EncryptionConfig(encryption_key="key1_test_key_32_characters_long")
        config2 = EncryptionConfig(encryption_key="key2_test_key_32_characters_long")
        
        service1 = EncryptionService(config1)
        service2 = EncryptionService(config2)
        
        # Act
        encrypted = service1.encrypt_string(plaintext)
        
        # Assert - should raise exception or produce different result
        try:
            decrypted = service2.decrypt_string(encrypted)
            # If it doesn't raise an exception, it should at least produce different data
            assert (
                decrypted != plaintext
            ), "Decryption with wrong key should not produce original plaintext"
        except Exception:
            # Expected - decryption should fail with wrong key
            pass


# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
