<h1 align="center">🖼 Image Encryption Suite</h1>
<h3 align="center">Secure Image Encryption Web Application with Modern Cryptographic Standards</h3>

<p align="center">
A Flask-based web application for encrypting and decrypting images using industry-standard cryptographic algorithms.
</p>

<p align="center">
<img src="https://img.shields.io/badge/Python-Flask-black?style=for-the-badge"/>
<img src="https://img.shields.io/badge/Cryptography-AES%20%7C%20ChaCha20-black?style=for-the-badge"/>
</p>

---

## ⚡ Overview

This project demonstrates how modern encryption techniques can be applied to multimedia data such as images.

It supports secure encryption, decryption, and key derivation using strong cryptographic primitives.

---

## 🔐 Supported Algorithms

- AES-256-GCM (Authenticated Encryption)
- AES-256-CBC
- AES-256-CTR
- ChaCha20-Poly1305

---

## 🚀 Features

✅ Upload and encrypt images via web UI  
✅ Decrypt images securely  
✅ Password-based key derivation (PBKDF2)  
✅ Random salt and IV/nonce generation  
✅ Clean Flask-based interface  

---

## 🛡 Security Design

- PBKDF2-HMAC-SHA256 (100k iterations)
- Unique salt per encryption
- Secure IV/nonce handling
- AEAD support for integrity validation

---

## 🖥 Setup

```bash
pip install -r requirements.txt
python app.py
```

Open:

```bash
http://localhost:5000
```

---

## 📂 Structure

```bash
image_cipher_app/
├── app.py
├── cipher.py
├── templates/
└── static/
```

---

## 🎯 Use Cases

- Secure file storage demos
- Cryptography learning projects
- Data protection prototypes

---

<p align="center"><b>Encrypt. Protect. Visual Data Security.</b></p>
