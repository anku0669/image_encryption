"""
app.py — Flask web server for Image Cipher.
Run: python app.py
Visit: http://localhost:5000
"""

import io
import os
from pathlib import Path
from flask import Flask, render_template, request, send_file, jsonify
from cipher import encrypt_image, decrypt_image, file_info

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB max upload

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".webp"}
MIME_MAP = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png",  ".bmp": "image/bmp",
    ".gif": "image/gif",  ".tiff": "image/tiff",
    ".webp": "image/webp",
}


def error(msg: str, code: int = 400):
    return jsonify({"error": msg}), code


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/encrypt", methods=["POST"])
def encrypt():
    if "image" not in request.files:
        return error("No image file provided.")
    if not request.form.get("password"):
        return error("Password is required.")

    f       = request.files["image"]
    pw      = request.form["password"]
    cipher  = request.form.get("cipher", "aes-gcm")
    ext     = Path(f.filename).suffix.lower() if f.filename else ".bin"

    if ext not in ALLOWED_IMAGE_EXTS:
        return error(f"Unsupported image format: {ext}")

    try:
        data    = f.read()
        blob    = encrypt_image(data, pw, cipher, ext)
        outname = Path(f.filename).stem + ".enc"

        return send_file(
            io.BytesIO(blob),
            mimetype="application/octet-stream",
            as_attachment=True,
            download_name=outname,
        )
    except Exception as e:
        return error(str(e))


@app.route("/decrypt", methods=["POST"])
def decrypt():
    if "encfile" not in request.files:
        return error("No encrypted file provided.")
    if not request.form.get("password"):
        return error("Password is required.")

    f  = request.files["encfile"]
    pw = request.form["password"]

    try:
        blob               = f.read()
        plaintext, ext, _  = decrypt_image(blob, pw)
        mime               = MIME_MAP.get(ext.lower(), "application/octet-stream")
        stem               = Path(f.filename).stem if f.filename else "decrypted"
        outname            = stem + ext

        return send_file(
            io.BytesIO(plaintext),
            mimetype=mime,
            as_attachment=True,
            download_name=outname,
        )
    except ValueError as e:
        return error(str(e))
    except Exception as e:
        return error(f"Unexpected error: {e}")


@app.route("/info", methods=["POST"])
def info():
    if "encfile" not in request.files:
        return error("No file provided.")
    try:
        blob = request.files["encfile"].read()
        return jsonify(file_info(blob))
    except Exception as e:
        return error(str(e))


if __name__ == "__main__":
    print("\n  Image Cipher running at http://localhost:5000\n")
    app.run(debug=False, port=5000)
