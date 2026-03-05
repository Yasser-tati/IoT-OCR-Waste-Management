#!/usr/bin/env python3
"""
Script to send Telegram reminders for expiring products.
Can be run manually or scheduled via cron/task scheduler.
"""

import os
import sys
from dotenv import load_dotenv
from telegram_service import TelegramService

# Load environment variables from .env file
load_dotenv()

def main():
    """Main function to send reminders"""
    print("Starting Telegram reminder check...")
    
    telegram_service = TelegramService()
    
    if not telegram_service.enabled:
        print("Telegram service is not enabled. Please set TELEGRAM_BOT_TOKEN environment variable.")
        sys.exit(1)
    
    # Get alert days from environment or use default
    alert_days = int(os.getenv('ALERT_DAYS', 3))
    
    # Send reminders for all users
    sent_notifications = telegram_service.check_and_send_reminders(
        user_id=None,  # None means all users
        alert_days=alert_days
    )
    
    print(f"Sent {len(sent_notifications)} Telegram notifications")
    
    if sent_notifications:
        print("\nNotifications sent:")
        for notif in sent_notifications:
            print(f"  - {notif['product_name']} (User {notif['user_id']}, {notif['days_until']} days)")
    
    print("\nReminder check completed.")

if __name__ == '__main__':
    main()

