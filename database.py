import sqlite3
from datetime import datetime

DB_PATH = "memory.db"


def create_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            object_name TEXT NOT NULL,
            location TEXT,
            timestamp TEXT,
            image_path TEXT,
            confidence REAL
        )
    """)

    # Migrate existing databases that were created before the confidence column existed
    cursor.execute("PRAGMA table_info(memories)")
    columns = {row[1] for row in cursor.fetchall()}
    if "confidence" not in columns:
        cursor.execute("ALTER TABLE memories ADD COLUMN confidence REAL")

    conn.commit()
    conn.close()


def save_memory(object_name, location, image_path, timestamp=None, confidence=None):
    create_database()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if timestamp is None:
        timestamp = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

    confidence_value = round(float(confidence), 4) if confidence is not None else None

    cursor.execute("""
        INSERT INTO memories
        (object_name, location, timestamp, image_path, confidence)
        VALUES (?, ?, ?, ?, ?)
    """, (object_name, location, timestamp, image_path, confidence_value))

    conn.commit()
    conn.close()


def get_last_seen(object_name):
    create_database()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT object_name, location, timestamp, image_path, confidence
        FROM memories
        WHERE LOWER(object_name) = LOWER(?)
        ORDER BY id DESC
        LIMIT 1
    """, (object_name.strip(),))

    result = cursor.fetchone()
    conn.close()

    return result


def search_memory(query):
    """Search memories by exact object name, extracted keywords, or common aliases."""
    cleaned = query.strip()
    if not cleaned:
        return None

    direct = get_last_seen(cleaned)
    if direct:
        return direct

    stop_words = {
        "where", "is", "are", "was", "my", "the", "a", "an", "find",
        "did", "i", "last", "see", "saw", "keep", "put", "it", "please",
        "show", "me", "locate", "what", "about",
    }
    aliases = {
        "phone": "cell phone",
        "mobile": "cell phone",
        "smartphone": "cell phone",
        "mug": "cup",
        "bag": "backpack",
        "spectacles": "glasses",
    }

    tokens = [
        tok.strip("?!.,'\"")
        for tok in cleaned.lower().split()
    ]
    keywords = [tok for tok in tokens if tok and tok not in stop_words]

    candidates = []
    for kw in keywords:
        candidates.append(kw)
        if kw in aliases:
            candidates.append(aliases[kw])

    for candidate in candidates:
        match = get_last_seen(candidate)
        if match:
            return match

    create_database()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    for candidate in candidates:
        cursor.execute("""
            SELECT object_name, location, timestamp, image_path, confidence
            FROM memories
            WHERE LOWER(object_name) LIKE LOWER(?)
            ORDER BY id DESC
            LIMIT 1
        """, (f"%{candidate}%",))
        row = cursor.fetchone()
        if row:
            conn.close()
            return row

    conn.close()
    return None


def get_memory_stats():
    """Return real summary statistics from the SQLite memories table."""
    create_database()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    total_memories = cursor.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
    unique_objects = cursor.execute(
        "SELECT COUNT(DISTINCT LOWER(object_name)) FROM memories"
    ).fetchone()[0]
    recent_rows = cursor.execute("""
        SELECT object_name
        FROM memories
        ORDER BY id DESC
        LIMIT 25
    """).fetchall()

    recent_objects = []
    seen = set()
    for (name,) in recent_rows:
        key = name.lower()
        if key not in seen:
            seen.add(key)
            recent_objects.append(name)
        if len(recent_objects) >= 6:
            break

    conn.close()

    return {
        "total_memories": total_memories,
        "unique_objects": unique_objects,
        "recent_objects": recent_objects,
    }


def get_recent_memories(limit=6):
    """Return the most recent saved memory entries from SQLite."""
    create_database()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    rows = cursor.execute("""
        SELECT id, object_name, location, timestamp, image_path, confidence
        FROM memories
        ORDER BY id DESC
        LIMIT ?
    """, (limit,)).fetchall()

    conn.close()
    return rows
