"""
cipher.py — Core image encryption / decryption logic.
Supports: AES-256-GCM, AES-256-CBC, AES-256-CTR, ChaCha20-Poly1305
"""

import os
import struct
import secrets
from typing import Tuple

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.padding import PKCS7
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidTag

# ── Format constants ──────────────────────────────────────────────────────────
MAGIC         = b"IMGCIPHER"
FORMAT_VER    = b"\x01"
PBKDF2_ROUNDS = 100_000

CIPHER_CODES = {
    "aes-gcm":   b"\x01",
    "aes-cbc":   b"\x02",
    "aes-ctr":   b"\x03",
    "chacha20":  b"\x04",
}
CIPHER_NAMES = {v: k for k, v in CIPHER_CODES.items()}


# ── Key derivation ────────────────────────────────────────────────────────────

def derive_key(password: str, salt: bytes) -> bytes:
    """PBKDF2-HMAC-SHA256 → 32-byte key."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=PBKDF2_ROUNDS,
    )
    return kdf.derive(password.encode("utf-8"))


# ── Low-level encrypt / decrypt ───────────────────────────────────────────────

def _encrypt(data: bytes, key: bytes, cipher: str) -> Tuple[bytes, bytes]:
    """Returns (ciphertext, iv_or_nonce)."""
    if cipher == "aes-gcm":
        nonce = secrets.token_bytes(12)
        return AESGCM(key).encrypt(nonce, data, None), nonce

    elif cipher == "aes-cbc":
        iv = secrets.token_bytes(16)
        padder = PKCS7(128).padder()
        padded = padder.update(data) + padder.finalize()
        enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
        return enc.update(padded) + enc.finalize(), iv

    elif cipher == "aes-ctr":
        nonce = secrets.token_bytes(16)
        enc = Cipher(algorithms.AES(key), modes.CTR(nonce)).encryptor()
        return enc.update(data) + enc.finalize(), nonce

    elif cipher == "chacha20":
        nonce = secrets.token_bytes(12)
        return ChaCha20Poly1305(key).encrypt(nonce, data, None), nonce

    raise ValueError(f"Unknown cipher: {cipher}")


def _decrypt(ct: bytes, key: bytes, iv: bytes, cipher: str) -> bytes:
    """Returns plaintext or raises ValueError on auth failure / wrong key."""
    try:
        if cipher == "aes-gcm":
            return AESGCM(key).decrypt(iv, ct, None)

        elif cipher == "aes-cbc":
            dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
            padded = dec.update(ct) + dec.finalize()
            unpadder = PKCS7(128).unpadder()
            return unpadder.update(padded) + unpadder.finalize()

        elif cipher == "aes-ctr":
            dec = Cipher(algorithms.AES(key), modes.CTR(iv)).decryptor()
            return dec.update(ct) + dec.finalize()

        elif cipher == "chacha20":
            return ChaCha20Poly1305(key).decrypt(iv, ct, None)

        raise ValueError(f"Unknown cipher: {cipher}")

    except InvalidTag:
        raise ValueError("Authentication failed — wrong password or file was tampered with.")
    except Exception as e:
        raise ValueError(f"Decryption error: {e}")


# ── File format helpers ───────────────────────────────────────────────────────
#
#  Header layout (big-endian):
#  MAGIC(9) | VER(1) | CIPHER(1) | SALT_LEN(2) | SALT | IV_LEN(2) | IV
#  | EXT_LEN(1) | EXT | CT_LEN(8) | CIPHERTEXT
#

def _build_blob(ct: bytes, iv: bytes, salt: bytes, cipher: str, ext: str) -> bytes:
    ext_b = ext.encode("utf-8")[:255]
    code  = CIPHER_CODES[cipher]
    header = (
        MAGIC
        + FORMAT_VER
        + code
        + struct.pack(">H", len(salt)) + salt
        + struct.pack(">H", len(iv))   + iv
        + struct.pack(">B", len(ext_b)) + ext_b
        + struct.pack(">Q", len(ct))
    )
    return header + ct


def _parse_blob(raw: bytes):
    """Returns (ct, iv, salt, cipher_name, orig_ext)."""
    off = 0

    def read(n):
        nonlocal off
        chunk = raw[off:off + n]
        off += n
        return chunk

    if read(len(MAGIC)) != MAGIC:
        raise ValueError("Not a valid IMAGE CIPHER file.")

    read(1)  # version (reserved)
    cipher_code = read(1)
    cipher_name = CIPHER_NAMES.get(cipher_code)
    if cipher_name is None:
        raise ValueError(f"Unknown cipher code: {cipher_code!r}")

    salt_len = struct.unpack(">H", read(2))[0]
    salt     = read(salt_len)

    iv_len = struct.unpack(">H", read(2))[0]
    iv     = read(iv_len)

    ext_len  = struct.unpack(">B", read(1))[0]
    orig_ext = read(ext_len).decode("utf-8")

    ct_len = struct.unpack(">Q", read(8))[0]
    ct     = read(ct_len)

    return ct, iv, salt, cipher_name, orig_ext


# ── Public API ────────────────────────────────────────────────────────────────

def encrypt_image(data: bytes, password: str, cipher: str, orig_ext: str) -> bytes:
    """
    Encrypt raw image bytes.
    Returns the full .enc blob (header + ciphertext).
    """
    if cipher not in CIPHER_CODES:
        raise ValueError(f"Unsupported cipher: {cipher}")

    salt = secrets.token_bytes(32)
    key  = derive_key(password, salt)
    ct, iv = _encrypt(data, key, cipher)
    return _build_blob(ct, iv, salt, cipher, orig_ext)


def decrypt_image(blob: bytes, password: str) -> Tuple[bytes, str, str]:
    """
    Decrypt an .enc blob.
    Returns (plaintext_bytes, original_ext, cipher_name).
    """
    ct, iv, salt, cipher_name, orig_ext = _parse_blob(blob)
    key = derive_key(password, salt)
    plaintext = _decrypt(ct, key, iv, cipher_name)
    return plaintext, orig_ext, cipher_name


def file_info(blob: bytes) -> dict:
    """Return header metadata without decrypting."""
    ct, iv, salt, cipher_name, orig_ext = _parse_blob(blob)
    return {
        "cipher":       cipher_name,
        "orig_ext":     orig_ext,
        "iv_bytes":     len(iv),
        "salt_bytes":   len(salt),
        "ct_bytes":     len(ct),
        "total_bytes":  len(blob),
        "authenticated": cipher_name in ("aes-gcm", "chacha20"),
    }
