# Image Cipher — Web App

Beach-themed image encryption web app built with Flask + Python.

## Structure

```
image_cipher_app/
├── app.py                  ← Flask server (routes)
├── cipher.py               ← Encryption/decryption core
├── requirements.txt
├── templates/
│   └── index.html          ← Beach resort UI
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── main.js
```

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the server
python app.py

# 3. Open in browser
#    http://localhost:5000
```

## Supported Ciphers

| Cipher | Type | Auth |
|---|---|---|
| AES-256-GCM | AEAD | ✅ |
| AES-256-CBC | Block | ❌ |
| AES-256-CTR | Stream | ❌ |
| ChaCha20-Poly1305 | AEAD | ✅ |

## Security

- PBKDF2-HMAC-SHA256 with 100,000 rounds
- 32-byte random salt per file
- Random IV/nonce per encryption
- Compatible with the Python CLI tool (`image_cipher.py`)
