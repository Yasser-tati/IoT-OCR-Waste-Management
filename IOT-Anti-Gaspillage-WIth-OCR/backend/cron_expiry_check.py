#!/usr/bin/env python3
"""
Cron job script to check all products for expiry alerts and send Telegram notifications.
This script should be run every 24 hours via cron or task scheduler.

Usage:
    python cron_expiry_check.py

For Windows Task Scheduler:
    - Create a task that runs daily
    - Action: Start a program
    - Program: python
    - Arguments: cron_expiry_check.py
    - Start in: path/to/backend/directory

For Linux/Mac cron:
    Add to crontab (crontab -e):
    0 0 * * * cd /path/to/backend && python3 cron_expiry_check.py >> cron.log 2>&1
"""

import os
import sys
from datetime import datetime, date, timedelta
from dotenv import load_dotenv
from telegram_service import TelegramService
from product_service import ProductService
from settings_service import SettingsService
import sqlite3

# Load environment variables from .env file
load_dotenv()

def get_all_products_with_expiry_status(alert_days: int = 3):
    """Get all products and filter those that are expired or within alert days"""
    product_service = ProductService()
    all_products = product_service.get_all_products()
    
    today = date.today()
    alert_products = []
    
    for product in all_products:
        try:
            exp_date_str = product.get('expiration_date')
            if not exp_date_str:
                continue
            
            # Parse expiration date
            exp_date = datetime.fromisoformat(exp_date_str.replace('Z', '+00:00')).date()
            days_until = (exp_date - today).days
            
            # Check if expired or within alert days
            if days_until <= alert_days:
                # Determine status
                if days_until < 0:
                    status = 'expired'
                elif days_until == 0:
                    status = 'alert'
                else:
                    status = 'alert'
                
                product['status'] = status
                product['days_remaining'] = days_until
                alert_products.append(product)
        except Exception as e:
            print(f"Error processing product {product.get('id')}: {e}")
            continue
    
    return alert_products

def get_alert_days_for_user(user_id: int, settings_service: SettingsService) -> int:
    """Get alert days setting for a user"""
    try:
        settings = settings_service.get_user_settings(user_id)
        return settings.get('alert_days', 3)
    except:
        return 3

def get_global_alert_days() -> int:
    """Get global alert days from environment or default"""
    return int(os.getenv('ALERT_DAYS', 3))

def main():
    """Main function to check products and send Telegram notifications"""
    print(f"[{datetime.now().isoformat()}] Starting expiry check cron job...")
    
    # Initialize services
    telegram_service = TelegramService()
    settings_service = SettingsService()
    product_service = ProductService()
    
    if not telegram_service.enabled:
        print("❌ Telegram service is not enabled. Please set TELEGRAM_BOT_TOKEN environment variable.")
        sys.exit(1)
    
    # Get all products
    all_products = product_service.get_all_products()
    
    if not all_products:
        print("ℹ️  No products found in database.")
        sys.exit(0)
    
    print(f"📦 Found {len(all_products)} total products")
    
    # Group products by user to use their individual alert_days settings
    products_by_user = {}
    for product in all_products:
        user_id = product.get('user_id')
        if user_id not in products_by_user:
            products_by_user[user_id] = []
        products_by_user[user_id].append(product)
    
    # Process each user's products
    all_alert_products = []
    today = date.today()
    
    for user_id, user_products in products_by_user.items():
        # Get alert days for this user
        alert_days = get_alert_days_for_user(user_id, settings_service)
        
        # Filter products for this user
        for product in user_products:
            try:
                exp_date_str = product.get('expiration_date')
                if not exp_date_str:
                    continue
                
                exp_date = datetime.fromisoformat(exp_date_str.replace('Z', '+00:00')).date()
                days_until = (exp_date - today).days
                
                # Check if expired or within alert days
                if days_until <= alert_days:
                    if days_until < 0:
                        status = 'expired'
                    else:
                        status = 'alert'
                    
                    product['status'] = status
                    product['days_remaining'] = days_until
                    all_alert_products.append(product)
            except Exception as e:
                print(f"Error processing product {product.get('id')}: {e}")
                continue
    
    if not all_alert_products:
        print("✅ No products expiring soon or expired. All good!")
        sys.exit(0)
    
    print(f"⚠️  Found {len(all_alert_products)} products that need attention")
    
    # Get Telegram chat IDs to send to
    # Try to get all users with Telegram enabled
    conn = sqlite3.connect('auth.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT DISTINCT u.id, u.telegram_chat_id, u.telegram_notifications_enabled
            FROM users u
            WHERE u.telegram_notifications_enabled = 1
        ''')
        users_with_telegram = cursor.fetchall()
    finally:
        conn.close()
    
    # Prepare chat IDs list
    chat_ids = []
    
    # Add channel ID if configured
    if telegram_service.channel_id:
        chat_ids.append(('channel', telegram_service.channel_id))
    
    # Add user chat IDs
    for user_id, chat_id, enabled in users_with_telegram:
        if enabled and chat_id:
            chat_ids.append(('user', chat_id))
    
    if not chat_ids:
        print("❌ No Telegram chat IDs configured. Please set TELEGRAM_CHANNEL_ID or configure user chat IDs.")
        sys.exit(1)
    
    # Send notification to each chat ID
    success_count = 0
    for chat_type, chat_id in chat_ids:
        print(f"📤 Sending alert table to {chat_type} (chat_id: {chat_id})...")
        
        result = telegram_service.send_expiry_alert_table(chat_id, all_alert_products)
        
        if result and result.get('ok'):
            success_count += 1
            print(f"✅ Successfully sent to {chat_type} (chat_id: {chat_id})")
        else:
            error_code = result.get('error_code', 'Unknown') if result else 'Unknown'
            error_desc = result.get('description', 'Failed to send') if result else 'Failed to send'
            print(f"❌ Failed to send to {chat_type} (chat_id: {chat_id}): {error_code} - {error_desc}")
    
    if success_count > 0:
        print(f"\n✅ Successfully sent expiry alerts to {success_count} recipient(s)")
        print(f"📊 Summary: {len(all_alert_products)} products need attention")
        
        # Print breakdown
        expired_count = sum(1 for p in all_alert_products if p.get('status') == 'expired')
        alert_count = sum(1 for p in all_alert_products if p.get('status') == 'alert')
        print(f"   🔴 Expired: {expired_count}")
        print(f"   🟡 Near Expiry: {alert_count}")
    else:
        print("\n❌ Failed to send notifications to all recipients")
        sys.exit(1)
    
    print(f"\n[{datetime.now().isoformat()}] Expiry check cron job completed.")

if __name__ == '__main__':
    main()

