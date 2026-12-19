import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cypher_shield.db")


def _connect():
    conn = sqlite3.connect(DB_PATH, timeout=20.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db():
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS secure_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                digital_signature TEXT NOT NULL,
                cipher_text_path TEXT NOT NULL,
                encryption_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS local_ledger_blocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                block_hash TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                merkle_root TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_file_metadata(filename: str, digital_signature: str, cipher_text_path: str, encryption_type: str) -> int:
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO secure_files (filename, digital_signature, cipher_text_path, encryption_type)
            VALUES (?, ?, ?, ?)
            """,
            (filename, digital_signature, cipher_text_path, encryption_type),
        )
        file_id = cursor.lastrowid
        conn.commit()
        return file_id
    finally:
        conn.close()


def get_file_metadata(file_id: int):
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM secure_files WHERE id = ?", (file_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_all_files():
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM secure_files ORDER BY id DESC")
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def save_local_block(block_hash: str, previous_hash: str, merkle_root: str, event_type: str, payload_json: str, timestamp: str):
    conn = _connect()
    try:
        conn.execute(
            """
            INSERT INTO local_ledger_blocks (block_hash, previous_hash, merkle_root, event_type, payload_json, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (block_hash, previous_hash, merkle_root, event_type, payload_json, timestamp),
        )
        conn.commit()
    finally:
        conn.close()


def get_local_blocks():
    conn = _connect()
    try:
        rows = conn.execute("SELECT * FROM local_ledger_blocks ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
