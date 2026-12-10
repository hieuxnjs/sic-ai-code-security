"""Mã DEMO cố ý chứa lỗ hổng để thử công cụ quét. KHÔNG dùng trong sản phẩm thật.

Mỗi hàm lỗi có một hàm an toàn tương ứng ngay bên dưới để so sánh.
"""
import hashlib
import json
import os
import pickle
import sqlite3
import subprocess

REPORT_DIR = "/var/reports"


def get_user_by_name(conn: sqlite3.Connection, name: str):
    # CWE-89: nối chuỗi người dùng nhập vào câu SQL
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM users WHERE name = '{name}'")
    return cursor.fetchall()


def get_user_by_name_safe(conn: sqlite3.Connection, name: str):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE name = ?", (name,))
    return cursor.fetchall()


def ping_host(host: str) -> int:
    # CWE-78: chạy lệnh shell với dữ liệu người dùng
    return os.system("ping -c 1 " + host)


def ping_host_safe(host: str) -> int:
    return subprocess.run(["ping", "-c", "1", host], check=False).returncode


def load_session(blob: bytes):
    # CWE-502: giải tuần tự hóa dữ liệu không tin cậy
    return pickle.loads(blob)


def load_session_safe(blob: bytes):
    return json.loads(blob.decode("utf-8"))


def read_report(filename: str) -> str:
    # CWE-22: path traversal, không kiểm tra tên file
    with open(REPORT_DIR + "/" + filename, encoding="utf-8") as f:
        return f.read()


def read_report_safe(filename: str) -> str:
    full_path = os.path.realpath(os.path.join(REPORT_DIR, filename))
    if not full_path.startswith(os.path.realpath(REPORT_DIR) + os.sep):
        raise ValueError("Đường dẫn không hợp lệ")
    with open(full_path, encoding="utf-8") as f:
        return f.read()


def hash_password(password: str) -> str:
    # CWE-327: băm mật khẩu bằng thuật toán yếu
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def hash_password_safe(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000).hex()


def calculate(expression: str):
    # CWE-95: eval trên dữ liệu người dùng
    return eval(expression)
