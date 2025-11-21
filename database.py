import sqlite3
import json
from typing import List, Dict, Optional
from datetime import datetime

class Database:
    def __init__(self, db_path: str = 'crypto_bot.db'):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    crypto_symbol TEXT,
                    alert_type TEXT, -- 'price' или 'stop_loss'
                    target_price REAL,
                    current_price REAL,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            conn.commit()

    def add_user(self, user_id: int, username: str = None):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO users (user_id, username) 
                VALUES (?, ?)
            ''', (user_id, username))
            conn.commit()

    def add_alert(self, user_id: int, crypto_symbol: str, alert_type: str, target_price: float) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO alerts (user_id, crypto_symbol, alert_type, target_price)
                VALUES (?, ?, ?, ?)
            ''', (user_id, crypto_symbol, alert_type, target_price))
            conn.commit()
            
            # Получаем ID последней вставленной записи
            cursor.execute('SELECT last_insert_rowid()')
            result = cursor.fetchone()
            return result[0] if result else None

    def get_user_alerts(self, user_id: int) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM alerts 
                WHERE user_id = ? AND is_active = TRUE
                ORDER BY created_at DESC
            ''', (user_id,))
            return [dict(row) for row in cursor.fetchall()]

    def deactivate_alert(self, alert_id: int):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE alerts SET is_active = FALSE WHERE id = ?
            ''', (alert_id,))
            conn.commit()

    def get_all_active_alerts(self) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM alerts WHERE is_active = TRUE
            ''')
            return [dict(row) for row in cursor.fetchall()]

    def update_alert_price(self, alert_id: int, current_price: float):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE alerts SET current_price = ? WHERE id = ?
            ''', (current_price, alert_id))
            conn.commit()

    def get_alert_by_id(self, alert_id: int) -> Optional[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM alerts WHERE id = ?', (alert_id,))
            result = cursor.fetchone()
            return dict(result) if result else None