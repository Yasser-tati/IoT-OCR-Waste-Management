import sqlite3
from typing import Dict, Optional
from datetime import datetime

class SettingsService:
    def __init__(self, db_file='auth.db'):
        """Initialize settings service with SQLite database storage"""
        self.db_file = db_file
        self._init_database()
    
    def _init_database(self):
        """Initialize database with settings table"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Create settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                alert_days INTEGER DEFAULT 3,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(user_id)
            )
        ''')
        
        # Create index for faster lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_user_settings_user_id 
            ON user_settings(user_id)
        ''')
        
        conn.commit()
        conn.close()
    
    def get_user_settings(self, user_id: int) -> Dict:
        """Get user settings, creating default if not exists"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT alert_days FROM user_settings
                WHERE user_id = ?
            ''', (user_id,))
            
            result = cursor.fetchone()
            
            if result:
                alert_days = result[0]
            else:
                # Create default settings
                alert_days = 3
                self.update_user_settings(user_id, {'alert_days': alert_days})
            
            return {
                'alert_days': alert_days
            }
        finally:
            conn.close()
    
    def update_user_settings(self, user_id: int, settings: Dict) -> bool:
        """Update user settings"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            alert_days = settings.get('alert_days', 3)
            updated_at = datetime.now().isoformat()
            
            cursor.execute('''
                INSERT INTO user_settings (user_id, alert_days, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    alert_days = excluded.alert_days,
                    updated_at = excluded.updated_at
            ''', (user_id, alert_days, updated_at))
            
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Error updating user settings: {e}")
            return False
        finally:
            conn.close()
    
    def get_default_alert_days(self) -> int:
        """Get default alert days (can be overridden by global setting)"""
        return 3

