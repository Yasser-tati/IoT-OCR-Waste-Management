#!/usr/bin/env python3
"""
Quick test script to diagnose Telegram bot issues
"""

from telegram_service import TelegramService
import json

def main():
    print("=" * 60)
    print("Telegram Bot Diagnostic Test")
    print("=" * 60)
    
    service = TelegramService()
    
    print(f"\n1. Service Status:")
    print(f"   Enabled: {service.enabled}")
    print(f"   Bot Token: {'Set' if service.bot_token else 'Not Set'}")
    print(f"   Channel ID: {service.channel_id}")
    print(f"   API URL: {service.api_url}")
    
    if not service.enabled:
        print("\n❌ Service is not enabled. Check your TELEGRAM_BOT_TOKEN.")
        return
    
    # Test bot connection
    print(f"\n2. Testing Bot Connection...")
    try:
        import requests
        response = requests.get(f'{service.api_url}/getMe', timeout=5)
        if response.status_code == 200:
            bot_info = response.json()
            if bot_info.get('ok'):
                print(f"   [OK] Bot connected successfully!")
                print(f"   Bot Username: @{bot_info['result'].get('username')}")
                print(f"   Bot Name: {bot_info['result'].get('first_name')}")
            else:
                print(f"   [ERROR] Bot connection failed: {bot_info.get('description')}")
                return
        else:
            print(f"   [ERROR] HTTP Error: {response.status_code}")
            return
    except Exception as e:
        print(f"   [ERROR] Error connecting to bot: {e}")
        return
    
    # Test sending message
    print(f"\n3. Testing Message Send to Channel...")
    print(f"   Channel ID: {service.channel_id}")
    
    test_message = "🧪 <b>Test Message</b>\n\nThis is a diagnostic test from the bot."
    result = service.send_telegram_message(service.channel_id, test_message)
    
    if result and result.get('ok'):
        print(f"   [OK] Message sent successfully!")
        print(f"   Message ID: {result.get('result', {}).get('message_id')}")
    else:
        print(f"   [ERROR] Failed to send message")
        if result:
            error_code = result.get('error_code', 'Unknown')
            error_desc = result.get('description', 'Unknown error')
            print(f"   Error Code: {error_code}")
            print(f"   Error Description: {error_desc}")
            
            if error_code == 400:
                if 'chat not found' in error_desc.lower():
                    print(f"\n   💡 SOLUTION: The bot is not added to the channel!")
                    print(f"      - Go to your Telegram channel")
                    print(f"      - Click on channel name → Administrators")
                    print(f"      - Add your bot as an administrator")
                    print(f"      - Make sure it has permission to 'Post Messages'")
                elif 'not enough rights' in error_desc.lower():
                    print(f"\n   💡 SOLUTION: The bot doesn't have permission to post!")
                    print(f"      - Go to your Telegram channel")
                    print(f"      - Click on channel name → Administrators")
                    print(f"      - Edit bot permissions")
                    print(f"      - Enable 'Post Messages' permission")
            elif error_code == 403:
                print(f"\n   💡 SOLUTION: The bot may have been blocked or removed.")
                print(f"      - Re-add the bot to the channel as administrator")
        else:
            print(f"   No error details available")
    
    print(f"\n" + "=" * 60)

if __name__ == '__main__':
    main()

