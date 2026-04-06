import csv
import os
from datetime import datetime

MAIN_LOG_FILE = "logs/dlp_logs.csv"
PASSWORD_LOG_FILE = "logs/password_logs.csv"

def initialize_logs():
    os.makedirs("logs", exist_ok=True)

    if not os.path.exists(MAIN_LOG_FILE):
        with open(MAIN_LOG_FILE, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["Date", "Time", "File Name", "Classification", "Keywords Found", "Action"])

    if not os.path.exists(PASSWORD_LOG_FILE):
        with open(PASSWORD_LOG_FILE, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["Date", "Time", "Original File Name", "Generated Stego File", "Cover Image Used", "Password Hash"])

def save_log(file_name, classification, keywords, action):
    initialize_logs()

    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    keywords_str = ", ".join(keywords) if keywords else "None"

    with open(MAIN_LOG_FILE, mode="a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([date_str, time_str, file_name, classification, keywords_str, action])

def save_password_log(original_file_name, generated_file_name, cover_image_used, password_hash):
    initialize_logs()

    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")

    with open(PASSWORD_LOG_FILE, mode="a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([date_str, time_str, original_file_name, generated_file_name, cover_image_used, password_hash])