import sqlite3
from datetime import datetime
import os

DB_PATH = "memory.db"


def create_database():
    """Create the database and memories table."""

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            object_name TEXT NOT NULL,
            location TEXT,
            timestamp TEXT,
            image_path TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_memory(object_name, location, image_path):
    """Save detected object information."""

    create_database()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    timestamp = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

    cursor.execute("""
        INSERT INTO memories
        (object_name, location, timestamp, image_path)
        VALUES (?, ?, ?, ?)
    """, (object_name, location, timestamp, image_path))

    conn.commit()
    conn.close()


def get_last_seen(object_name):
    """Find the most recently detected object."""

    create_database()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT object_name, location, timestamp, image_path
        FROM memories
        WHERE LOWER(object_name) = LOWER(?)
        ORDER BY id DESC
        LIMIT 1
    """, (object_name.strip(),))

    result = cursor.fetchone()

    conn.close()

    return result