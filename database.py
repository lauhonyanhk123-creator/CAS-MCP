#!/usr/bin/env python3
"""
Cross-Border Seller MCP Server - Data Persistence Module
跨境卖家 MCP 服务器 - 数据持久化模块

This module handles data persistence for product profiles and user settings
using SQLite database with parameterized queries to prevent SQL injection.
"""

import sqlite3
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from contextlib import contextmanager
from typing import Optional, List, Any

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent / "seller_data.db"


@contextmanager
def get_db_connection():
    """Context manager for database connections with automatic cleanup."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """Initialize the database with schema."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS product_profiles (
                sku TEXT PRIMARY KEY,
                product_name TEXT,
                cost_cny REAL,
                shipping_to_amazon_usd REAL,
                amazon_referral_fee_percent REAL,
                fba_fee_usd REAL,
                monthly_storage_fee_usd REAL,
                advertising_acos_percent REAL,
                payment_processing_fee_percent REAL,
                return_rate_percent REAL,
                customs_duty_percent REAL,
                overhead_percent REAL,
                last_updated TEXT,
                last_synced_from_1688 TEXT,
                notes TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')
        
        conn.commit()
        logger.info("Database initialized successfully")


def save_product_profile(sku: str, **kwargs):
    """Save or update a product profile with parameterized queries."""
    if not sku or not isinstance(sku, str):
        logger.warning(f"Invalid SKU provided: {sku}")
        return
    
    allowed_fields = {
        'product_name', 'cost_cny', 'shipping_to_amazon_usd',
        'amazon_referral_fee_percent', 'fba_fee_usd', 'monthly_storage_fee_usd',
        'advertising_acos_percent', 'payment_processing_fee_percent',
        'return_rate_percent', 'customs_duty_percent', 'overhead_percent',
        'last_updated', 'last_synced_from_1688', 'notes'
    }
    
    kwargs["last_updated"] = datetime.now().isoformat()
    
    filtered_kwargs = {k: v for k, v in kwargs.items() if k in allowed_fields}
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        columns = list(filtered_kwargs.keys())
        placeholders = ','.join(['?'] * len(columns))
        set_clause = ','.join([f"{col} = ?" for col in columns])
        
        sql = f'''
            INSERT INTO product_profiles (sku, {','.join(columns)})
            VALUES (?, {placeholders})
            ON CONFLICT(sku) DO UPDATE SET {set_clause}
        '''
        
        values = [sku] + list(filtered_kwargs.values()) + list(filtered_kwargs.values())
        cursor.execute(sql, values)
        conn.commit()
        logger.info(f"Product profile saved: {sku}")


def get_product_profile(sku: str) -> Optional[dict]:
    """Get a product profile by SKU with parameterized query."""
    if not sku:
        return None
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM product_profiles WHERE sku = ?', (sku,))
        row = cursor.fetchone()
    
    if row:
        return dict(row)
    return None


def get_all_product_profiles() -> List[dict]:
    """Get all product profiles ordered by last updated."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM product_profiles ORDER BY last_updated DESC')
        rows = cursor.fetchall()
    
    return [dict(row) for row in rows]


def delete_product_profile(sku: str) -> bool:
    """Delete a product profile with parameterized query."""
    if not sku:
        return False
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM product_profiles WHERE sku = ?', (sku,))
        deleted = cursor.rowcount > 0
        conn.commit()
    
    if deleted:
        logger.info(f"Product profile deleted: {sku}")
    return deleted


def get_stale_product_profiles(hours: int = 24) -> List[dict]:
    """Get product profiles that haven't been updated recently."""
    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM product_profiles WHERE last_updated < ?',
            (cutoff,)
        )
        rows = cursor.fetchall()
    
    return [dict(row) for row in rows]


def save_user_setting(key: str, value: Any) -> None:
    """Save a user setting with parameterized query."""
    if not key or not isinstance(key, str):
        logger.warning(f"Invalid setting key: {key}")
        return
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO user_settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = ?
        ''', (key, json.dumps(value), json.dumps(value)))
        conn.commit()
    
    logger.debug(f"User setting saved: {key}")


def get_user_setting(key: str, default=None) -> Any:
    """Get a user setting with parameterized query."""
    if not key:
        return default
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM user_settings WHERE key = ?', (key,))
        row = cursor.fetchone()
    
    if row:
        return json.loads(row[0])
    return default


def is_data_fresh(sku: str, max_hours: int = 24) -> tuple[bool, Optional[timedelta]]:
    """Check if product data is fresh."""
    profile = get_product_profile(sku)
    
    if not profile:
        return False, None
    
    try:
        last_updated = datetime.fromisoformat(profile["last_updated"])
        age = datetime.now() - last_updated
        return age < timedelta(hours=max_hours), age
    except (KeyError, ValueError) as e:
        logger.warning(f"Error parsing last_updated for SKU {sku}: {e}")
        return False, None


init_db()
