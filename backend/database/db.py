# backend/database/db.py
import sqlite3
import os
import sys
from typing import List, Dict, Optional
from datetime import datetime

def get_base_path():
    """Get the base path for the application"""
    if getattr(sys, 'frozen', False):
        # In bundled mode, sys._MEIPASS is the temp folder
        return sys._MEIPASS
    # In development, the base path is the backend folder
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def get_db_path():
    """Get the database file path"""
    if getattr(sys, 'frozen', False):
        # In bundled mode, use user's app data directory
        app_data = os.path.join(os.path.expanduser('~'), '.log-management-tool')
        os.makedirs(app_data, exist_ok=True)
        return os.path.join(app_data, 'devices.db')
    else:
        # In development, use local database folder
        db_dir = os.path.join(get_base_path(), 'database')
        os.makedirs(db_dir, exist_ok=True)
        return os.path.join(db_dir, 'devices.db')

DB_PATH = get_db_path()

def get_connection():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create devices table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            ip_address TEXT NOT NULL,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            log_location TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create settings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

# Setting Operations
def get_all_settings() -> Dict[str, str]:
    """Get all settings as a dictionary"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT key, value FROM settings')
    settings = {row['key']: row['value'] for row in cursor.fetchall()}
    conn.close()
    return settings

def get_setting(key: str, default: str = "") -> str:
    """Get a specific setting"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
    row = cursor.fetchone()
    conn.close()
    return row['value'] if row else default

def update_setting(key: str, value: str) -> None:
    """Update or create a setting"""
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute('''
        INSERT INTO settings (key, value, updated_at)
        VALUES (?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET
            value = excluded.value,
            updated_at = excluded.updated_at
    ''', (key, value, now))
    conn.commit()
    conn.close()

# Device CRUD Operations
def get_all_devices() -> List[Dict]:
    """Get all devices"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, name, ip_address, username, password, log_location, 
               created_at, updated_at 
        FROM devices 
        ORDER BY created_at DESC
    ''')
    devices = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return devices

def get_device_by_id(device_id: int) -> Optional[Dict]:
    """Get device by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, name, ip_address, username, password, log_location, 
               created_at, updated_at 
        FROM devices 
        WHERE id = ?
    ''', (device_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def create_device(name: str, ip_address: str, username: str, 
                  password: str, log_location: str) -> Dict:
    """Create a new device"""
    conn = get_connection()
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    cursor.execute('''
        INSERT INTO devices (name, ip_address, username, password, log_location, 
                           created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (name, ip_address, username, password, log_location, now, now))
    
    conn.commit()
    device_id = cursor.lastrowid
    conn.close()
    return get_device_by_id(device_id)

def update_device(device_id: int, name: Optional[str] = None, 
                  ip_address: Optional[str] = None, username: Optional[str] = None,
                  password: Optional[str] = None, 
                  log_location: Optional[str] = None) -> Optional[Dict]:
    """Update device"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if device exists
    cursor.execute('SELECT id FROM devices WHERE id = ?', (device_id,))
    if not cursor.fetchone():
        conn.close()
        return None
    
    # Build update query dynamically
    updates = []
    params = []
    
    if name is not None:
        updates.append('name = ?')
        params.append(name)
    
    if ip_address is not None:
        updates.append('ip_address = ?')
        params.append(ip_address)
    
    if username is not None:
        updates.append('username = ?')
        params.append(username)
    
    if password is not None:
        updates.append('password = ?')
        params.append(password)
    
    if log_location is not None:
        updates.append('log_location = ?')
        params.append(log_location)
    
    if updates:
        # Always update the updated_at timestamp
        updates.append('updated_at = ?')
        params.append(datetime.now().isoformat())
        params.append(device_id)
        
        query = f"UPDATE devices SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        conn.commit()
    
    conn.close()
    return get_device_by_id(device_id)

def delete_device(device_id: int) -> bool:
    """Delete device"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM devices WHERE id = ?', (device_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted