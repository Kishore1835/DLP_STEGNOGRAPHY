import os
import random
import hashlib
from flask import Flask, render_template, request, send_from_directory, send_file, session
from docx import Document
from fpdf import FPDF
import pandas as pd
import io
import re
from datetime import datetime
from flask import send_file
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from crypto_utils import encrypt_text
from file_reader import extract_text
from dlp_engine import classify_data
from logger import save_log, save_password_log
from stegno import hide_data_in_image
from extract import extract_data_from_image
from crypto_utils import encrypt_text, decrypt_text
app = Flask(__name__)
app.secret_key = "dlp_stego_secret_key"

UPLOAD_FOLDER = "uploads"
GENERATED_FOLDER = "generated"
COVER_FOLDER = "cover_images"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GENERATED_FOLDER, exist_ok=True)
os.makedirs(COVER_FOLDER, exist_ok=True)

latest_data = {
    "file_name": "",
    "classification": "",
    "keywords": [],
    "action": "",
    "extracted_text": "",
    "stego_image": "",
    "cover_image_used": "",
    "generated_file_name": ""
}

def get_random_cover_image():
    valid_images = [f for f in os.listdir(COVER_FOLDER) if f.lower().endswith(".jpg") or f.lower().endswith(".jpeg") or f.lower().endswith(".png")]
    if not valid_images:
        raise FileNotFoundError("No PNG images found in cover_images folder.")
    selected_image = random.choice(valid_images)
    return os.path.join(COVER_FOLDER, selected_image), selected_image

def generate_password_hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def generate_output_filename(password: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    short_hash = hashlib.sha256(password.encode()).hexdigest()[:8]
    return f"stego_{timestamp}_{short_hash}.png"

@app.route('/')
def home():
    return render_template('index.html', data=latest_data)

@app.route('/upload', methods=['POST'])
def upload_file():
    global latest_data

    file = request.files.get('file')

    if not file or file.filename == "":
        latest_data = {
            "file_name": "",
            "classification": "",
            "keywords": [],
            "action": "No file selected.",
            "extracted_text": "",
            "stego_image": "",
            "cover_image_used": "",
            "generated_file_name": ""
        }
        return render_template('index.html', data=latest_data)

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(file_path)

    extracted_text = extract_text(file_path)
    classification, keywords = classify_data(extracted_text)

    if classification == "Confidential":
        action = "Confidential data detected. Direct sharing blocked. Enter password to protect file."
    else:
        action = "No confidential data detected. Normal sharing allowed."

    save_log(file.filename, classification, keywords, action)

    latest_data = {
        "file_name": file.filename,
        "classification": classification,
        "keywords": keywords,
        "action": action,
        "extracted_text": extracted_text,
        "stego_image": "",
        "cover_image_used": "",
        "generated_file_name": ""
    }

    return render_template('index.html', data=latest_data)

@app.route('/protect', methods=['POST'])
def protect_file():
    global latest_data

    password = request.form.get('password', '').strip()

    if latest_data["classification"] != "Confidential":
        latest_data["action"] = "Only confidential files can be protected."
        return render_template('index.html', data=latest_data)

    if not password:
        latest_data["action"] = "Please enter a password."
        return render_template('index.html', data=latest_data)

    try:
        cover_image, selected_cover_name = get_random_cover_image()
        output_filename = generate_output_filename(password)
        output_path = os.path.join(GENERATED_FOLDER, output_filename)

        password_hash = generate_password_hash(password)
        encrypted_content = encrypt_text(latest_data["extracted_text"], password)
        secret_content = f"PASSWORD_HASH:{password_hash}\nDATA:{encrypted_content}"

        hide_data_in_image(cover_image, secret_content, output_path)

        latest_data["action"] = "Stego image generated successfully."
        latest_data["stego_image"] = output_filename
        latest_data["cover_image_used"] = selected_cover_name
        latest_data["generated_file_name"] = output_filename

        save_log(
            latest_data["file_name"],
            latest_data["classification"],
            latest_data["keywords"],
            f"Stego image generated: {output_filename}"
        )

        save_password_log(
            latest_data["file_name"],
            output_filename,
            selected_cover_name,
            password_hash
        )

    except Exception as e:
        latest_data["action"] = f"Error during steganography: {str(e)}"

    return render_template('index.html', data=latest_data)

@app.route('/generated/<filename>')
def generated_file(filename):
    return send_from_directory(GENERATED_FOLDER, filename)

@app.route('/receiver')
def receiver():
    return render_template('receiver.html', result=None, error=None)

@app.route('/receiver_extract', methods=['POST'])
def receiver_extract():
    file = request.files.get('stego_image')
    password = request.form.get('password', '').strip()

    if not file or file.filename == "":
        return render_template('receiver.html', result=None, error="Please upload a protected image.")

    if not password:
        return render_template('receiver.html', result=None, error="Please enter the password.")

    receiver_folder = "receiver_uploads"
    os.makedirs(receiver_folder, exist_ok=True)

    file_path = os.path.join(receiver_folder, file.filename)
    file.save(file_path)

    try:
        extracted_payload = extract_data_from_image(file_path)

        if not extracted_payload:
            return render_template('receiver.html', result=None, error="No hidden data found in the uploaded image.")

        if "PASSWORD_HASH:" not in extracted_payload or "\nDATA:" not in extracted_payload:
            return render_template('receiver.html', result=None, error="Invalid stego image format.")

        stored_hash = extracted_payload.split("PASSWORD_HASH:")[1].split("\nDATA:")[0].strip()
        encrypted_data = extracted_payload.split("\nDATA:")[1]

        entered_hash = generate_password_hash(password)

        if stored_hash != entered_hash:
            return render_template('receiver.html', result=None, error="Incorrect password. Unable to decrypt data.")

        decrypted_text = decrypt_text(encrypted_data, password)
        session["recovered_text"] = decrypted_text

        return render_template(
            'receiver.html',
            result={
                "file_name": file.filename,
                "decrypted_text": decrypted_text
            },
            error=None
        )

    except Exception as e:
        return render_template('receiver.html', result=None, error=f"Extraction failed: {str(e)}")

@app.route('/download/txt')
def download_txt():
    content = session.get("recovered_text", "")

    if not content:
        return "No recovered content available."

    buffer = io.BytesIO(content.encode("utf-8"))

    return send_file(
        buffer,
        as_attachment=True,
        download_name="recovered.txt",
        mimetype="text/plain"
    )


@app.route('/download/pdf')
def download_pdf():
    content = session.get("recovered_text", "")

    if not content:
        return "No recovered content available."

    import io
    import re
    import textwrap
    from fpdf import FPDF
    from flask import send_file

    # Clean odd symbols
    replacements = {
        "–": "-",
        "—": "-",
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "•": "-",
        "→": "->",
        "…": "...",
        "\u00a0": " ",
        "\uf0b7": "-",
        "￾": ""
    }

    for old, new in replacements.items():
        content = content.replace(old, new)

    content = content.replace("\r\n", "\n").replace("\r", "\n")

    raw_lines = content.split("\n")
    cleaned_lines = []

    for line in raw_lines:
        # keep headings and bullets readable
        line = re.sub(r'\s+', ' ', line).strip()

        # add spacing after colon if missing
        line = re.sub(r':([A-Za-z])', r': \1', line)

        # separate joined heading/year cases
        line = re.sub(r'([a-zA-Z])([A-Z][a-z])', r'\1 \2', line)
        line = re.sub(r'([a-zA-Z])(\d)', r'\1 \2', line)

        cleaned_lines.append(line)

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_left_margin(12)
    pdf.set_right_margin(12)
    pdf.set_top_margin(12)
    pdf.set_font("courier", size=10)

    # A4 width ~210mm, usable width after margins ~186
    usable_width = 186
    line_height = 6

    for line in cleaned_lines:
        if not line:
            pdf.ln(4)
            continue

        # narrower wrap so text never touches edge
        wrapped_lines = textwrap.wrap(
            line,
            width=78,                # reduced from wider values
            break_long_words=True,
            break_on_hyphens=False
        )

        if not wrapped_lines:
            pdf.ln(4)
            continue

        for wrapped in wrapped_lines:
            safe_text = wrapped.encode("latin-1", "replace").decode("latin-1")
            pdf.cell(usable_width, line_height, txt=safe_text, ln=1)

    pdf_output = pdf.output(dest="S")
    if isinstance(pdf_output, str):
        pdf_bytes = pdf_output.encode("latin-1")
    else:
        pdf_bytes = bytes(pdf_output)

    buffer = io.BytesIO(pdf_bytes)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="recovered.pdf",
        mimetype="application/pdf"
    )

@app.route('/download/docx')
def download_docx():
    content = session.get("recovered_text", "")

    if not content:
        return "No recovered content available."

    doc = Document()
    for line in content.split("\n"):
        doc.add_paragraph(line)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="recovered.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


@app.route('/download/excel')
def download_excel():
    content = session.get("recovered_text", "")

    if not content:
        return "No recovered content available."

    df = pd.DataFrame({"Recovered Data": content.split("\n")})

    buffer = io.BytesIO()
    df.to_excel(buffer, index=False)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="recovered.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

if __name__ == '__main__':
    app.run(host="0.0.0.0",port=10000)