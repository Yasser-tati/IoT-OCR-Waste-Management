import os
import requests
from typing import Optional, Dict, List
from datetime import datetime, date, timedelta
import sqlite3

class TelegramService:
    def __init__(self, db_file='auth.db'):
        """Initialize Telegram service for notifications"""
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN', '8277975446:AAE_B-mhChK0eGJDbIvyjBTgGDR-Q45L2w8')
        self.channel_id = os.getenv('TELEGRAM_CHANNEL_ID', '-1003818138319')
        self.api_url = f'https://api.telegram.org/bot{self.bot_token}'
        self.db_file = db_file
        
        # Initialize database
        self._init_database()
        
        # Test connection
        if self.bot_token:
            try:
                response = requests.get(f'{self.api_url}/getMe', timeout=5)
                if response.status_code == 200:
                    bot_info = response.json()
                    if bot_info.get('ok'):
                        self.enabled = True
                        print("[OK] Telegram service initialized successfully")
                        print(f"   Bot: @{bot_info['result'].get('username', 'N/A')}")
                        print(f"   Channel ID: {self.channel_id}")
                    else:
                        self.enabled = False
                        print(f"❌ Telegram bot token invalid")
                else:
                    self.enabled = False
                    print(f"❌ Error connecting to Telegram API: {response.status_code}")
            except Exception as e:
                self.enabled = False
                print(f"[ERROR] Error initializing Telegram service: {e}")
        else:
            self.enabled = False
            print("[WARNING] Telegram service disabled: TELEGRAM_BOT_TOKEN not found")
    
    def _init_database(self):
        """Initialize database with user settings table for Telegram"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Add Telegram chat ID column to users table if it doesn't exist
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN telegram_chat_id TEXT')
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        # Add Telegram notifications enabled column
        try:
            cursor.execute('ALTER TABLE users ADD COLUMN telegram_notifications_enabled INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        # Rename whatsapp_notifications table to telegram_notifications if it exists
        cursor.execute('''
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='whatsapp_notifications'
        ''')
        if cursor.fetchone():
            try:
                cursor.execute('ALTER TABLE whatsapp_notifications RENAME TO telegram_notifications')
            except sqlite3.OperationalError:
                pass  # Table might have been renamed already
        
        # Create table to track sent notifications (to prevent duplicates)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS telegram_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_id TEXT NOT NULL,
                notification_type TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                sent_date TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(user_id, product_id, notification_type, sent_date)
            )
        ''')
        
        # Create index for faster lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_telegram_notifications_lookup 
            ON telegram_notifications(user_id, product_id, notification_type, sent_date)
        ''')
        
        conn.commit()
        conn.close()
    
    def set_user_telegram_chat_id(self, user_id: int, chat_id: Optional[str], enabled: bool = True):
        """Set user's Telegram chat ID and enable/disable notifications"""
        self._init_database()
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE users 
            SET telegram_chat_id = ?, telegram_notifications_enabled = ?
            WHERE id = ?
        ''', (chat_id, 1 if enabled else 0, user_id))
        
        conn.commit()
        conn.close()
    
    def get_user_telegram_settings(self, user_id: int) -> Dict:
        """Get user's Telegram notification settings"""
        self._init_database()
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT telegram_chat_id, telegram_notifications_enabled
            FROM users
            WHERE id = ?
        ''', (user_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'chat_id': result[0],
                'enabled': bool(result[1]) if result[1] is not None else False
            }
        return {'chat_id': None, 'enabled': False}
    
    def _has_sent_notification_today(self, user_id: int, product_id: str, notification_type: str) -> bool:
        """Check if notification was already sent today for this product"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        today = datetime.now().date().isoformat()
        cursor.execute('''
            SELECT COUNT(*) FROM telegram_notifications
            WHERE user_id = ? AND product_id = ? AND notification_type = ? AND sent_date = ?
        ''', (user_id, product_id, notification_type, today))
        
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    
    def _record_notification_sent(self, user_id: int, product_id: str, notification_type: str):
        """Record that a notification was sent"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            now = datetime.now()
            sent_at = now.isoformat()
            sent_date = now.date().isoformat()
            
            cursor.execute('''
                INSERT INTO telegram_notifications (user_id, product_id, notification_type, sent_at, sent_date)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, product_id, notification_type, sent_at, sent_date))
            conn.commit()
        except sqlite3.IntegrityError:
            pass  # Already sent today
        finally:
            conn.close()
    
    def send_telegram_message(self, chat_id: str, message: str) -> Optional[Dict]:
        """Send a Telegram message to a chat/channel"""
        if not self.enabled:
            print("Telegram service not enabled")
            return None
        
        try:
            url = f'{self.api_url}/sendMessage'
            payload = {
                'chat_id': chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }
            
            response = requests.post(url, json=payload, timeout=10)
            result = response.json()
            
            if result.get('ok'):
                print(f"[OK] Telegram message sent successfully to {chat_id}")
                print(f"   Message ID: {result.get('result', {}).get('message_id')}")
                return result
            else:
                error_code = result.get('error_code', 'Unknown')
                error_description = result.get('description', 'Unknown error')
                print(f"[ERROR] Error sending Telegram message to {chat_id}")
                print(f"   Error Code: {error_code}")
                print(f"   Description: {error_description}")
                
                # Return error details for better debugging
                return {
                    'ok': False,
                    'error_code': error_code,
                    'description': error_description
                }
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            print(f"[ERROR] Network error sending Telegram message: {error_msg}")
            return {
                'ok': False,
                'error': 'Network error',
                'description': error_msg
            }
        except Exception as e:
            error_msg = str(e)
            print(f"[ERROR] Unexpected error sending Telegram message: {error_msg}")
            return {
                'ok': False,
                'error': 'Unexpected error',
                'description': error_msg
            }
    
    def send_test_message(self, user_id: int) -> Dict:
        """Send a test Telegram message"""
        if not self.enabled:
            return {
                'success': False,
                'error': 'Telegram service not enabled. Please check your TELEGRAM_BOT_TOKEN environment variable.'
            }
        
        # Get user settings
        settings = self.get_user_telegram_settings(user_id)
        
        # Use channel ID if user chat_id is not set, otherwise use user's chat_id
        chat_id = settings.get('chat_id') or self.channel_id
        
        if not chat_id:
            return {
                'success': False,
                'error': 'Telegram chat ID not configured. Please set TELEGRAM_CHANNEL_ID or configure a personal chat ID.'
            }
        
        # Send test message
        test_message = (
            "✅ <b>Test Message</b>\n\n"
            "This is a test message from your Anti-Gaspillage app. "
            "Your Telegram notifications are working correctly!"
        )
        
        result = self.send_telegram_message(chat_id, test_message)
        
        if result and result.get('ok'):
            return {
                'success': True,
                'message_id': result.get('result', {}).get('message_id'),
                'chat_id': chat_id,
                'message': 'Test message sent successfully! Check your Telegram.'
            }
        else:
            # Extract error details
            error_code = result.get('error_code', 'Unknown') if result else 'Unknown'
            error_description = result.get('description', 'Failed to send message') if result else 'Failed to send message'
            
            # Provide helpful error messages
            error_msg = f'Error {error_code}: {error_description}'
            
            if error_code == 400:
                if 'chat not found' in error_description.lower():
                    error_msg += '\n\n💡 Make sure the bot is added to the channel as an administrator.'
                elif 'not enough rights' in error_description.lower():
                    error_msg += '\n\n💡 The bot needs to be an administrator of the channel with permission to post messages.'
            elif error_code == 403:
                error_msg += '\n\n💡 The bot may have been blocked or removed from the channel.'
            
            return {
                'success': False,
                'error': error_msg,
                'error_code': error_code,
                'chat_id': chat_id
            }
    
    def send_product_expiry_notification(self, user_id: int, product: Dict, days_until_expiry: int) -> bool:
        """Send Telegram notification for product expiry"""
        if not self.enabled:
            return False
        
        # Get user settings
        settings = self.get_user_telegram_settings(user_id)
        if not settings['enabled']:
            return False
        
        # Use channel ID if user chat_id is not set
        chat_id = settings.get('chat_id') or self.channel_id
        if not chat_id:
            return False
        
        # Determine notification type and message
        if days_until_expiry < 0:
            notification_type = 'expired'
            emoji = '⚠️'
            message = (
                f"{emoji} <b>Product Expired</b>\n\n"
                f"<b>{product['name']}</b> has expired. Please dispose of it safely."
            )
        elif days_until_expiry == 0:
            notification_type = 'expires_today'
            emoji = '🔴'
            message = (
                f"{emoji} <b>Urgent: Product Expires Today</b>\n\n"
                f"<b>{product['name']}</b> expires today! Please use it soon."
            )
        elif days_until_expiry == 1:
            notification_type = 'expires_tomorrow'
            emoji = '🟡'
            message = (
                f"{emoji} <b>Product Expires Tomorrow</b>\n\n"
                f"<b>{product['name']}</b> expires tomorrow. Don't forget to use it!"
            )
        else:
            notification_type = 'expires_soon'
            emoji = '🟠'
            message = (
                f"{emoji} <b>Product Expiring Soon</b>\n\n"
                f"<b>{product['name']}</b> expires in {days_until_expiry} days. Plan to use it soon."
            )
        
        # Check if already sent today
        if self._has_sent_notification_today(user_id, product['id'], notification_type):
            return False
        
        # Send message
        result = self.send_telegram_message(chat_id, message)
        
        if result:
            # Record that notification was sent
            self._record_notification_sent(user_id, product['id'], notification_type)
            return True
        
        return False
    
    def check_and_send_reminders(self, user_id: Optional[int] = None, alert_days: int = 3):
        """Check for products that need reminders and send Telegram notifications"""
        if not self.enabled:
            return []
        
        # Import here to avoid circular dependencies
        import sqlite3
        from datetime import date, datetime
        
        # Get all products for user(s)
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        if user_id:
            # Get products for specific user
            cursor.execute('''
                SELECT p.id, p.user_id, p.name, p.expiration_date, p.image_url, p.recommendation, p.scanned_at, p.created_at
                FROM products p
                WHERE p.user_id = ?
            ''', (user_id,))
        else:
            # Get all products for all users with Telegram enabled
            cursor.execute('''
                SELECT p.id, p.user_id, p.name, p.expiration_date, p.image_url, p.recommendation, p.scanned_at, p.created_at
                FROM products p
                JOIN users u ON p.user_id = u.id
                WHERE u.telegram_notifications_enabled = 1
            ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convert to product dicts
        products = []
        for row in rows:
            products.append({
                'id': row[0],
                'user_id': row[1],
                'name': row[2],
                'expiration_date': row[3],
                'image_url': row[4],
                'recommendation': row[5],
                'scanned_at': row[6],
                'created_at': row[7]
            })
        
        sent_notifications = []
        today = date.today()
        
        for product in products:
            try:
                exp_date = datetime.fromisoformat(product['expiration_date'].replace('Z', '+00:00')).date()
                days_until = (exp_date - today).days
                
                # Send notification if expired or within alert days
                if days_until <= alert_days:
                    success = self.send_product_expiry_notification(
                        product['user_id'],
                        product,
                        days_until
                    )
                    if success:
                        sent_notifications.append({
                            'product_id': product['id'],
                            'product_name': product['name'],
                            'days_until': days_until,
                            'user_id': product['user_id']
                        })
            except Exception as e:
                print(f"Error processing product {product.get('id')}: {e}")
                continue
        
        return sent_notifications
    
    def format_products_table(self, products: List[Dict]) -> str:
        """Format products as a Telegram table message"""
        if not products:
            return "📦 <b>Product Statistics</b>\n\nNo products to display."
        
        # Format table header
        message = "📦 <b>Product Statistics</b>\n\n"
        message += "<code>"
        message += f"{'Product':<25} {'Expiry':<12} {'Status':<12}\n"
        message += "─" * 50 + "\n"
        
        # Format each product row
        for product in products:
            name = product.get('name', 'N/A')
            # Truncate name if too long
            if len(name) > 24:
                name = name[:21] + "..."
            
            exp_date = product.get('expiration_date', 'N/A')
            if exp_date != 'N/A':
                try:
                    from datetime import datetime
                    exp_date_obj = datetime.fromisoformat(exp_date.replace('Z', '+00:00'))
                    exp_date = exp_date_obj.strftime('%Y-%m-%d')
                except:
                    pass
            
            status = product.get('status', 'valid')
            status_emoji = {
                'expired': '🔴',
                'alert': '🟡',
                'valid': '🟢'
            }
            status_display = f"{status_emoji.get(status, '⚪')} {status.capitalize()}"
            
            # Format row with proper spacing (Product, Expiry, Status only)
            message += f"{name:<25} {exp_date:<12} {status_display:<12}\n"
        
        message += "</code>"
        message += f"\n📊 <b>Total Products:</b> {len(products)}"
        
        return message
    
    def format_expiry_alert_table(self, products: List[Dict]) -> str:
        """Format products with expiry alerts as a Telegram table message"""
        if not products:
            return "⚠️ <b>Expiry Alert Report</b>\n\nNo products expiring soon or expired."
        
        # Separate expired and near-expiry products
        expired_products = [p for p in products if p.get('status') == 'expired']
        alert_products = [p for p in products if p.get('status') == 'alert']
        
        message = "⚠️ <b>Product Expiry Alert Report</b>\n\n"
        message += "<pre>"
        
        # Fixed column widths for consistent alignment
        # Product: 16, Expiry: 12, Status: 14 (total ~42 chars)
        message += f"{'Product':<16} {'Expiry':<12} {'Status':<14}\n"
        message += "─" * 42 + "\n"
        
        # Format each product row
        for product in products:
            name = product.get('name', 'N/A')
            # Truncate name if too long
            if len(name) > 15:
                name = name[:12] + "..."
            
            exp_date = product.get('expiration_date', 'N/A')
            if exp_date != 'N/A':
                try:
                    from datetime import datetime
                    exp_date_obj = datetime.fromisoformat(exp_date.replace('Z', '+00:00'))
                    exp_date = exp_date_obj.strftime('%Y-%m-%d')
                except:
                    pass
            
            status = product.get('status', 'valid')
            if status == 'expired':
                status_display = "🔴 Expired"
            elif status == 'alert':
                days_remaining = product.get('days_remaining', 0)
                if days_remaining == 0:
                    status_display = "🟡 Today"
                elif days_remaining == 1:
                    status_display = "🟡 Tomorrow"
                else:
                    status_display = f"🟡 {days_remaining}d"
            else:
                status_display = "🟢 Valid"
            
            # Format row - all on one line with fixed widths
            message += f"{name:<16} {exp_date:<12} {status_display:<14}\n"
        
        message += "</pre>"
        message += f"\n📊 <b>Summary:</b>\n"
        message += f"🔴 Expired: {len(expired_products)}\n"
        message += f"🟡 Near Expiry: {len(alert_products)}\n"
        message += f"📦 Total: {len(products)}"
        
        return message
    
    def send_expiry_alert_table(self, chat_id: str, products: List[Dict]) -> Optional[Dict]:
        """Send expiry alert table to Telegram"""
        if not self.enabled:
            print("Telegram service not enabled")
            return None
        
        if not products:
            print("No products to send")
            return None
        
        message = self.format_expiry_alert_table(products)
        return self.send_telegram_message(chat_id, message)
    
    def send_scan_notification(self, user_id: int, product_name: str, expiration_date: date, status: str, days_remaining: int, recommendation: str) -> Dict:
        """Send Telegram notification when a scanned product is near expiry"""
        if not self.enabled:
            print(f"[TELEGRAM] Service not enabled - skipping notification for product: {product_name}")
            return {
                'success': False,
                'error': 'Telegram service not enabled'
            }
        
        # Only send notification if status is 'alert' (near expiry)
        if status != 'alert':
            return {
                'success': False,
                'error': 'Notification only sent for products near expiry'
            }
        
        # Format expiry date
        try:
            if isinstance(expiration_date, str):
                exp_date_obj = datetime.fromisoformat(expiration_date.replace('Z', '+00:00')).date()
            else:
                exp_date_obj = expiration_date
            formatted_date = exp_date_obj.strftime('%d %B %Y')
        except:
            formatted_date = str(expiration_date)
        
        # Format status label
        status_label = 'Near Expiry'
        emoji = '🟡'
        
        # Build message
        message = (
            f"{emoji} <b>Product Near Expiry Alert</b>\n\n"
            f"<b>Product Name:</b> {product_name}\n"
            f"<b>Expiry Date:</b> {formatted_date}\n"
            f"<b>Status:</b> {status_label}\n"
            f"<b>Days Remaining:</b> {days_remaining} day{'s' if days_remaining != 1 else ''}\n\n"
            f"<b>💡 AI Recommendation:</b>\n{recommendation}"
        )
        
        # Try to send to user's chat_id first, then fallback to channel
        settings = self.get_user_telegram_settings(user_id)
        user_chat_id = settings.get('chat_id')
        chat_ids_to_try = []
        
        # Add user's chat_id if available
        if user_chat_id:
            chat_ids_to_try.append(('user', user_chat_id))
        
        # Always add channel_id as fallback or primary destination
        if self.channel_id:
            chat_ids_to_try.append(('channel', self.channel_id))
        
        if not chat_ids_to_try:
            error_msg = 'No Telegram chat ID configured (neither user chat_id nor channel_id)'
            print(f"[TELEGRAM] {error_msg}")
            return {
                'success': False,
                'error': error_msg
            }
        
        # Try sending to each chat_id until one succeeds
        last_error = None
        for chat_type, chat_id in chat_ids_to_try:
            print(f"[TELEGRAM] Attempting to send notification to {chat_type} (chat_id: {chat_id})")
            result = self.send_telegram_message(chat_id, message)
            
            if result and result.get('ok'):
                print(f"[TELEGRAM] ✅ Notification sent successfully to {chat_type} (chat_id: {chat_id})")
                return {
                    'success': True,
                    'message': f'Telegram notification sent successfully to {chat_type}',
                    'message_id': result.get('result', {}).get('message_id'),
                    'chat_id': chat_id,
                    'chat_type': chat_type
                }
            else:
                error_code = result.get('error_code', 'Unknown') if result else 'Unknown'
                error_description = result.get('description', 'Failed to send message') if result else 'Failed to send message'
                last_error = f'Error {error_code}: {error_description}'
                print(f"[TELEGRAM] ❌ Failed to send to {chat_type} (chat_id: {chat_id}): {last_error}")
        
        # If all attempts failed, return the last error
        print(f"[TELEGRAM] ❌ All notification attempts failed. Last error: {last_error}")
        return {
            'success': False,
            'error': last_error or 'Failed to send notification to all configured chat IDs',
            'error_code': result.get('error_code', 'Unknown') if result else 'Unknown'
        }
    
    def send_products_stats(self, user_id: int, products: List[Dict]) -> Dict:
        """Send product statistics to Telegram as a formatted table"""
        if not self.enabled:
            return {
                'success': False,
                'error': 'Telegram service not enabled. Please check your TELEGRAM_BOT_TOKEN environment variable.'
            }
        
        # Get user settings
        settings = self.get_user_telegram_settings(user_id)
        
        # Use channel ID if user chat_id is not set, otherwise use user's chat_id
        chat_id = settings.get('chat_id') or self.channel_id
        
        if not chat_id:
            return {
                'success': False,
                'error': 'Telegram chat ID not configured. Please set TELEGRAM_CHANNEL_ID or configure a personal chat ID.'
            }
        
        if not products:
            return {
                'success': False,
                'error': 'No products to send'
            }
        
        # Format and send message
        message = self.format_products_table(products)
        result = self.send_telegram_message(chat_id, message)
        
        if result and result.get('ok'):
            return {
                'success': True,
                'message': f'Successfully sent {len(products)} product(s) to Telegram',
                'message_id': result.get('result', {}).get('message_id'),
                'chat_id': chat_id
            }
        else:
            error_code = result.get('error_code', 'Unknown') if result else 'Unknown'
            error_description = result.get('description', 'Failed to send message') if result else 'Failed to send message'
            
            return {
                'success': False,
                'error': f'Error {error_code}: {error_description}',
                'error_code': error_code
            }

