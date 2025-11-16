import sqlite3
from contextlib import closing

DB = "village.db"

def connect():
    return sqlite3.connect(DB, check_same_thread=False)

def init_db():
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT
        )""")
        cur.execute("""
        CREATE TABLE IF NOT EXISTS villagers(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            phone TEXT UNIQUE,
            area TEXT
        )""")
        cur.execute("""
        CREATE TABLE IF NOT EXISTS alerts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_en TEXT,
            message_hi TEXT,
            areas TEXT,
            sent_count INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.commit()

def add_admin_if_missing(username, password_hash):
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("SELECT id FROM users WHERE username=?", (username,))
        if not cur.fetchone():
            cur.execute("INSERT INTO users(username, password_hash) VALUES(?,?)",
                        (username, password_hash))
            conn.commit()

def add_villager(name, phone, area):
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("INSERT OR IGNORE INTO villagers(name, phone, area) VALUES(?,?,?)",
                    (name.strip(), phone.strip(), area.strip()))
        conn.commit()

def delete_villager(villager_id):
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("DELETE FROM villagers WHERE id=?", (villager_id,))
        conn.commit()

def get_villagers(area=None):
    with connect() as conn, closing(conn.cursor()) as cur:
        if area:
            cur.execute("SELECT id,name,phone,area FROM villagers WHERE area=? ORDER BY id DESC", (area,))
        else:
            cur.execute("SELECT id,name,phone,area FROM villagers ORDER BY id DESC")
        return cur.fetchall()

def list_areas():
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("SELECT DISTINCT area FROM villagers ORDER BY area")
        return [r[0] for r in cur.fetchall() if r[0]]

def log_alert(message_en, message_hi, areas, sent_count):
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("INSERT INTO alerts(message_en, message_hi, areas, sent_count) VALUES(?,?,?,?)",
                    (message_en, message_hi, areas, sent_count))
        conn.commit()

def get_alerts(limit=100):
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("""SELECT id, message_en, message_hi, areas, sent_count, created_at
                       FROM alerts ORDER BY id DESC LIMIT ?""", (limit,))
        return cur.fetchall()

def stats_villagers_by_area():
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("SELECT area, COUNT(*) FROM villagers GROUP BY area ORDER BY area")
        return cur.fetchall()

def count_villagers_in_areas(areas):
    placeholders = ",".join("?" for _ in areas)
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute(f"SELECT COUNT(*) FROM villagers WHERE area IN ({placeholders})", areas)
        return cur.fetchone()[0]

def get_numbers_for_areas(areas):
    placeholders = ",".join("?" for _ in areas)
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute(f"SELECT phone FROM villagers WHERE area IN ({placeholders})", areas)
        return [r[0] for r in cur.fetchall()]

def get_all_numbers():
    with connect() as conn, closing(conn.cursor()) as cur:
        cur.execute("SELECT phone FROM villagers")
        return [r[0] for r in cur.fetchall()]
