import sqlite3
import os
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(__file__), 'podcast.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS podcasts (
        id TEXT PRIMARY KEY,
        file_path TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        audio_base64 TEXT,
        script TEXT,
        meta_json TEXT,
        image_base64 TEXT
    )''')
    
    # Add new columns if they don't exist (migration)
    c.execute('PRAGMA table_info(podcasts)')
    columns = [col[1] for col in c.fetchall()]
    
    if 'script' not in columns:
        c.execute('ALTER TABLE podcasts ADD COLUMN script TEXT')
        print("Added 'script' column to podcasts table")
    
    if 'meta_json' not in columns:
        c.execute('ALTER TABLE podcasts ADD COLUMN meta_json TEXT')
        print("Added 'meta_json' column to podcasts table")
    
    if 'image_base64' not in columns:
        c.execute('ALTER TABLE podcasts ADD COLUMN image_base64 TEXT')
        print("Added 'image_base64' column to podcasts table")
    
    conn.commit()
    conn.close()

def insert_podcast(podcast_id: str, file_path: str, status: str = 'json_generated', audio_base64: str = None, script: str = None, meta_json: str = None, image_base64: str = None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO podcasts (id, file_path, status, audio_base64, script, meta_json, image_base64) VALUES (?, ?, ?, ?, ?, ?, ?)', 
              (podcast_id, file_path, status, audio_base64, script, meta_json, image_base64))
    conn.commit()
    conn.close()

def get_podcast_file_path(podcast_id: str) -> Optional[str]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT file_path FROM podcasts WHERE id = ?', (podcast_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return row[0]
    return None

def update_podcast_status(podcast_id: str, status: str, audio_base64: str = None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if audio_base64 is not None:
        c.execute('UPDATE podcasts SET status = ?, audio_base64 = ? WHERE id = ?', (status, audio_base64, podcast_id))
    else:
        c.execute('UPDATE podcasts SET status = ? WHERE id = ?', (status, podcast_id))
    conn.commit()
    conn.close()

def get_podcast_data(podcast_id: str) -> Optional[dict]:
    """Get podcast data including script and metadata"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, file_path, status, script, meta_json, created_at, image_base64 FROM podcasts WHERE id = ?', (podcast_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return {
            'id': row[0],
            'file_path': row[1],
            'status': row[2],
            'script': row[3],
            'meta_json': row[4],
            'created_at': row[5],
            'image_base64': row[6]
        }
    return None

def update_podcast_script(podcast_id: str, script: str):
    """Update the script for a podcast"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE podcasts SET script = ? WHERE id = ?', (script, podcast_id))
    conn.commit()
    conn.close()

def update_podcast_image(podcast_id: str, image_base64: str):
    """Update the image for a podcast"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE podcasts SET image_base64 = ? WHERE id = ?', (image_base64, podcast_id))
    conn.commit()
    conn.close()
