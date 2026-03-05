from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import re
from dotenv import load_dotenv
from ocr_service import OCRService
from llm_service import LLMService
from product_service import ProductService
from auth_service import AuthService
from telegram_service import TelegramService
from settings_service import SettingsService
from functools import wraps

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {
    'png', 'jpg', 'jpeg', 'gif', 'webp',  # Common web formats
    'bmp', 'tiff', 'tif',                  # Professional formats
    'heic', 'heif',                        # Apple/iPhone formats
    'jfif', 'pjpeg', 'pjp',               # JPEG variants
    'svg', 'ico',                          # Vector/icon formats
    'avif'                                 # Modern format
}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize services
ocr_service = OCRService()
llm_service = LLMService()
product_service = ProductService()
auth_service = AuthService()
telegram_service = TelegramService()
settings_service = SettingsService()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_token_from_header():
    """Extract JWT token from Authorization header"""
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        return auth_header.split(' ')[1]
    return None

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = get_token_from_header()
        if not token:
            return jsonify({'error': 'Authentication required'}), 401
        
        user_info = auth_service.verify_token(token)
        if not user_info:
            return jsonify({'error': 'Invalid or expired token'}), 401
        
        # Add user info to request context
        request.current_user = user_info
        return f(*args, **kwargs)
    return decorated_function

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })

# ─── Authentication Endpoints ───

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.json
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not username or not email or not password:
            return jsonify({
                'success': False,
                'error': 'Username, email, and password are required'
            }), 400
        
        if len(password) < 6:
            return jsonify({
                'success': False,
                'error': 'Password must be at least 6 characters'
            }), 400
        
        result = auth_service.register_user(username, email, password)
        
        if result['success']:
            return jsonify(result), 201
        else:
            return jsonify(result), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user and return JWT token"""
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({
                'success': False,
                'error': 'Username and password are required'
            }), 400
        
        result = auth_service.authenticate_user(username, password)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 401
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/auth/me', methods=['GET'])
def get_current_user():
    """Get current authenticated user"""
    try:
        token = get_token_from_header()
        if not token:
            return jsonify({
                'success': False,
                'error': 'Authentication required'
            }), 401
        
        user_info = auth_service.verify_token(token)
        if not user_info:
            return jsonify({
                'success': False,
                'error': 'Invalid or expired token'
            }), 401
        
        user = auth_service.get_user_by_id(user_info['user_id'])
        if user:
            return jsonify({
                'success': True,
                'user': user
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'User not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/scan', methods=['POST'])
@require_auth
def scan_product():
    """Scan product image and extract expiration date"""
    try:
        # Debug: Log request info
        print(f"Request method: {request.method}")
        print(f"Request content type: {request.content_type}")
        print(f"Request files: {list(request.files.keys())}")
        print(f"Request form: {list(request.form.keys())}")
        
        if 'image' not in request.files:
            print("Error: 'image' key not found in request.files")
            return jsonify({
                'error': 'No image file provided',
                'received_keys': list(request.files.keys())
            }), 400
        
        file = request.files['image']
        if file.filename == '' or file.filename is None:
            print("Error: Empty filename")
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            print(f"Error: Invalid file type - {file.filename}")
            file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else 'none'
            return jsonify({
                'error': f'Type de fichier non supporté: .{file_ext}',
                'filename': file.filename,
                'allowed_types': sorted(list(ALLOWED_EXTENSIONS)),
                'message': 'Formats supportés: PNG, JPG, JPEG, GIF, WEBP, BMP, TIFF, HEIC, HEIF, JFIF, AVIF'
            }), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Prepare paths for cropped images (for debugging)
        base, ext = os.path.splitext(filename)
        cropped_filename = f"{base}_cropped{ext}"
        cropped_filepath = os.path.join(app.config['UPLOAD_FOLDER'], cropped_filename)
        
        # Prepare paths for all additional cropped images (up to 10 regions)
        all_cropped_paths = []
        all_cropped_filenames = []
        for i in range(1, 10):  # Support up to 9 additional regions (10 total)
            additional_filename = f"{base}_cropped_{i}{ext}"
            additional_filepath = os.path.join(app.config['UPLOAD_FOLDER'], additional_filename)
            all_cropped_paths.append(additional_filepath)
            all_cropped_filenames.append(additional_filename)
        
        # Extract text using OCR (and save all cropped images for debugging)
        result = ocr_service.extract_text(
            filepath, 
            save_cropped_path=cropped_filepath,
            save_all_cropped_paths=all_cropped_paths
        )
        
        # Handle both old and new return formats
        if len(result) == 4:
            extracted_text, cropped_image_path, all_saved_paths, filter_infos = result
        else:
            extracted_text, cropped_image_path, all_saved_paths = result
            filter_infos = []
        
        # Extract dates from all regions and choose the most recent/future date
        print(f"Extracted text: {extracted_text}")
        
        # Extract dates from each region individually to find the best one
        all_dates = []
        
        # Extract date from combined text (fallback)
        combined_date = ocr_service.extract_date(extracted_text)
        if combined_date:
            all_dates.append({
                'date': combined_date,
                'source': 'combined_text',
                'text': extracted_text
            })
        
        # Extract dates from each region individually
        if filter_infos:
            for filter_info in filter_infos:
                if isinstance(filter_info, dict) and 'text' in filter_info:
                    region_text = filter_info['text']
                    region_date = ocr_service.extract_date(region_text)
                    if region_date:
                        all_dates.append({
                            'date': region_date,
                            'source': f"region_{filter_info.get('region_idx', -1) + 1}",
                            'text': region_text,
                            'confidence': filter_info.get('confidence', 0),
                            'filter_method': filter_info.get('filter_info', {}).get('method', 'unknown')
                        })
        
        # Choose the most recent/future date (latest date) for expiry date
        if all_dates:
            today = datetime.now().date()
            
            # For expiry dates, we want the LATEST date (most recent/future)
            # This is the date that is furthest in the future (or most recent if all are past)
            all_date_objects = [d['date'] for d in all_dates]
            expiration_date = max(all_date_objects)  # Latest date = most recent/future
            
            # Find which source provided this date
            selected_date_info = max(all_dates, key=lambda x: x['date'])
            
            if expiration_date >= today:
                print(f"DEBUG: Selected future expiry date: {expiration_date} from {selected_date_info['source']} (text: {selected_date_info['text'][:50]}...)")
            else:
                print(f"DEBUG: Selected past expiry date: {expiration_date} from {selected_date_info['source']} (text: {selected_date_info['text'][:50]}...)")
            
            print(f"DEBUG: All dates found: {[d['date'].isoformat() + ' from ' + d['source'] for d in all_dates]}")
        else:
            # Fallback to combined date if no individual region dates found
            expiration_date = combined_date
            if expiration_date:
                print(f"DEBUG: Using combined text date: {expiration_date}")
        
        # Prepare cropped image URLs
        cropped_image_url = None
        all_cropped_image_urls = []
        
        if cropped_image_path and os.path.exists(cropped_image_path):
            cropped_image_url = f'/uploads/{cropped_filename}'
        
        # Add all additional cropped images
        for saved_path in all_saved_paths:
            if saved_path != cropped_image_path and os.path.exists(saved_path):
                # Extract filename from path
                saved_filename = os.path.basename(saved_path)
                all_cropped_image_urls.append(f'/uploads/{saved_filename}')
        print(f"Extracted date: {expiration_date}")
        
        # Debug: Check if manufacturing date was found
        mfg_pattern = re.search(r'mfg\s+date\s*:\s*(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', extracted_text, re.IGNORECASE)
        if mfg_pattern:
            print(f"Manufacturing date found: {mfg_pattern.group(0)}")
        
        # Debug: Check if expiry date was found
        exp_pattern = re.search(r'expiry\s+date\s*:\s*(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', extracted_text, re.IGNORECASE)
        if exp_pattern:
            print(f"Expiry date found: {exp_pattern.group(0)}")
        
        if not expiration_date:
            # Try to provide helpful feedback about what was found
            date_patterns_found = re.findall(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', extracted_text, re.IGNORECASE)
            expiry_keywords = re.findall(r'(expiry|exp|best before|use by|dlc|date limite)', extracted_text, re.IGNORECASE)
            
            error_message = 'Aucune date valide trouvée dans l\'image.'
            if date_patterns_found:
                error_message += f' Dates détectées mais invalides: {", ".join(date_patterns_found)}'
            if expiry_keywords:
                error_message += ' Mots-clés de date détectés mais format non reconnu.'
            error_message += ' Vérifiez que la date est au format DD/MM/YYYY ou DD-MM-YYYY.'
            
            # Return 200 with error info instead of 400, so frontend can display the text
            return jsonify({
                'success': False,
                'error': 'Could not extract expiration date from image',
                'extracted_text': extracted_text,
                'message': error_message,
                'date_patterns_found': date_patterns_found,
                'cropped_image_url': cropped_image_url,
                'all_cropped_image_urls': all_cropped_image_urls,
                'filter_infos': filter_infos
            }), 200
        
        # Calculate status
        today = datetime.now().date()
        days_diff = (expiration_date - today).days
        
        status = 'valid'
        if days_diff < 0:
            status = 'expired'
        elif days_diff <= 3:
            status = 'alert'
        
        # Generate recommendation
        product_name = request.form.get('product_name', 'Produit inconnu')
        recommendation = llm_service.generate_recommendation(
            product_name=product_name,
            expiration_date=expiration_date,
            status=status,
            days_remaining=days_diff
        )
        
        # Send Telegram notification if product is near expiry
        if status == 'alert':
            try:
                user_id = request.current_user['user_id']
                print(f"[SCAN] Product '{product_name}' is near expiry ({days_diff} days). Attempting to send Telegram notification...")
                print(f"[SCAN] User ID: {user_id}, Status: {status}, Days remaining: {days_diff}")
                
                telegram_result = telegram_service.send_scan_notification(
                    user_id=user_id,
                    product_name=product_name,
                    expiration_date=expiration_date,
                    status=status,
                    days_remaining=days_diff,
                    recommendation=recommendation
                )
                
                if telegram_result.get('success'):
                    print(f"[SCAN] ✅ Telegram notification sent successfully for product: {product_name}")
                    print(f"[SCAN]    Message ID: {telegram_result.get('message_id')}, Chat ID: {telegram_result.get('chat_id')}")
                else:
                    error_msg = telegram_result.get('error', 'Unknown error')
                    error_code = telegram_result.get('error_code', 'N/A')
                    print(f"[SCAN] ❌ Failed to send Telegram notification for product: {product_name}")
                    print(f"[SCAN]    Error: {error_msg} (Code: {error_code})")
                    print(f"[SCAN]    Telegram service enabled: {telegram_service.enabled}")
                    print(f"[SCAN]    Channel ID configured: {bool(telegram_service.channel_id)}")
            except Exception as e:
                # Don't fail the scan if Telegram notification fails
                import traceback
                print(f"[SCAN] ❌ Exception while sending Telegram notification: {e}")
                print(f"[SCAN]    Traceback: {traceback.format_exc()}")
        
        return jsonify({
            'success': True,
            'expiration_date': expiration_date.isoformat(),
            'status': status,
            'days_remaining': days_diff,
            'extracted_text': extracted_text,
            'recommendation': recommendation,
            'image_url': f'/uploads/{filename}',
            'cropped_image_url': cropped_image_url,
            'all_cropped_image_urls': all_cropped_image_urls,
            'filter_infos': filter_infos
        })
    
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error processing image'
        }), 500

@app.route('/api/products', methods=['GET'])
@require_auth
def get_products():
    """Get all products for the current user"""
    try:
        user_id = request.current_user['user_id']
        products = product_service.get_all_products(user_id=user_id)
        return jsonify({
            'success': True,
            'products': products
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching products'
        }), 500

@app.route('/api/products', methods=['POST'])
@require_auth
def create_product():
    """Create a new product for the current user"""
    try:
        user_id = request.current_user['user_id']
        data = request.json
        
        required_fields = ['name', 'expiration_date']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        product = product_service.create_product(
            name=data['name'],
            expiration_date=datetime.fromisoformat(data['expiration_date'].replace('Z', '+00:00')),
            user_id=user_id,
            image_url=data.get('image_url'),
            recommendation=data.get('recommendation'),
            scanned_at=datetime.now()
        )
        
        return jsonify({
            'success': True,
            'product': product
        }), 201
    
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error creating product'
        }), 500

@app.route('/api/products/<product_id>', methods=['DELETE'])
@require_auth
def delete_product(product_id):
    """Delete a product (only if owned by current user)"""
    try:
        user_id = request.current_user['user_id']
        success = product_service.delete_product(product_id, user_id=user_id)
        if success:
            return jsonify({
                'success': True,
                'message': 'Product deleted successfully'
            })
        else:
            return jsonify({
                'error': 'Product not found or you do not have permission to delete it'
            }), 404
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error deleting product'
        }), 500

@app.route('/api/products/stats', methods=['GET'])
@require_auth
def get_stats():
    """Get product statistics for the current user"""
    try:
        user_id = request.current_user['user_id']
        stats = product_service.get_statistics(user_id=user_id)
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching statistics'
        }), 500

@app.route('/api/products/analytics/waste-trends', methods=['GET'])
@require_auth
def get_waste_trends():
    """Get waste trends over time"""
    try:
        user_id = request.current_user['user_id']
        days = request.args.get('days', 30, type=int)
        trends = product_service.get_waste_trends(user_id=user_id, days=days)
        return jsonify({
            'success': True,
            'trends': trends
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching waste trends'
        }), 500

@app.route('/api/products/analytics/expiry-patterns', methods=['GET'])
@require_auth
def get_expiry_patterns():
    """Get products that expire most frequently"""
    try:
        user_id = request.current_user['user_id']
        limit = request.args.get('limit', 10, type=int)
        patterns = product_service.get_expiry_patterns(user_id=user_id, limit=limit)
        return jsonify({
            'success': True,
            'patterns': patterns
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching expiry patterns'
        }), 500

@app.route('/api/products/analytics/monthly-report', methods=['GET'])
@require_auth
def get_monthly_report():
    """Get monthly statistics report"""
    try:
        user_id = request.current_user['user_id']
        months = request.args.get('months', 6, type=int)
        report = product_service.get_monthly_report(user_id=user_id, months=months)
        return jsonify({
            'success': True,
            'report': report
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching monthly report'
        }), 500

@app.route('/api/products/analytics/weekly-report', methods=['GET'])
@require_auth
def get_weekly_report():
    """Get weekly statistics report"""
    try:
        user_id = request.current_user['user_id']
        weeks = request.args.get('weeks', 8, type=int)
        report = product_service.get_weekly_report(user_id=user_id, weeks=weeks)
        return jsonify({
            'success': True,
            'report': report
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching weekly report'
        }), 500

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files"""
    from flask import send_from_directory
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Telegram Notification Endpoints
@app.route('/api/telegram/settings', methods=['GET'])
@require_auth
def get_telegram_settings():
    """Get user's Telegram notification settings"""
    try:
        user_id = request.current_user['user_id']
        settings = telegram_service.get_user_telegram_settings(user_id)
        return jsonify({
            'success': True,
            'settings': settings
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching Telegram settings'
        }), 500

@app.route('/api/telegram/settings', methods=['POST'])
@require_auth
def update_telegram_settings():
    """Update user's Telegram notification settings"""
    try:
        user_id = request.current_user['user_id']
        data = request.json
        
        chat_id = data.get('chat_id')
        enabled = data.get('enabled', False)
        
        telegram_service.set_user_telegram_chat_id(user_id, chat_id, enabled)
        
        return jsonify({
            'success': True,
            'message': 'Telegram settings updated successfully'
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error updating Telegram settings'
        }), 500

@app.route('/api/telegram/send-reminders', methods=['POST'])
@require_auth
def send_telegram_reminders():
    """Manually trigger Telegram reminders for current user"""
    try:
        user_id = request.current_user['user_id']
        data = request.json or {}
        alert_days = data.get('alert_days', 3)
        
        sent_notifications = telegram_service.check_and_send_reminders(
            user_id=user_id,
            alert_days=alert_days
        )
        
        return jsonify({
            'success': True,
            'message': f'Sent {len(sent_notifications)} Telegram notifications',
            'notifications_sent': sent_notifications
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error sending Telegram reminders'
        }), 500

@app.route('/api/telegram/test', methods=['POST'])
@require_auth
def send_telegram_test():
    """Send a test Telegram message"""
    try:
        user_id = request.current_user['user_id']
        result = telegram_service.send_test_message(user_id)
        
        if result['success']:
            response = {
                'success': True,
                'message': result['message'],
                'message_id': result.get('message_id'),
                'chat_id': result.get('chat_id')
            }
            return jsonify(response)
        else:
            # Return detailed error information
            error_response = {
                'success': False,
                'error': result.get('error', 'Failed to send test message'),
                'error_code': result.get('error_code'),
                'chat_id': result.get('chat_id')
            }
            return jsonify(error_response), 400
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error sending test Telegram message'
        }), 500

@app.route('/api/telegram/status', methods=['GET'])
@require_auth
def get_telegram_status():
    """Get Telegram bot status and configuration"""
    try:
        status = {
            'enabled': telegram_service.enabled,
            'bot_token_set': bool(telegram_service.bot_token),
            'channel_id': telegram_service.channel_id,
            'bot_username': None
        }
        
        # Try to get bot info
        if telegram_service.enabled:
            try:
                import requests
                response = requests.get(f'{telegram_service.api_url}/getMe', timeout=5)
                if response.status_code == 200:
                    bot_info = response.json()
                    if bot_info.get('ok'):
                        status['bot_username'] = bot_info['result'].get('username')
                        status['bot_name'] = bot_info['result'].get('first_name')
            except Exception as e:
                status['bot_info_error'] = str(e)
        
        return jsonify({
            'success': True,
            'status': status
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error getting Telegram status'
        }), 500

@app.route('/api/telegram/send-products-stats', methods=['POST'])
@require_auth
def send_products_stats():
    """Send selected/filtered products statistics to Telegram"""
    try:
        user_id = request.current_user['user_id']
        data = request.json or {}
        
        # Get product IDs from request (if provided, otherwise get all user products)
        product_ids = data.get('product_ids', [])
        
        if product_ids:
            # Get specific products by IDs
            products = product_service.get_products_by_ids(product_ids, user_id)
        else:
            # Get all products for the user
            products = product_service.get_all_products(user_id)
        
        if not products:
            return jsonify({
                'success': False,
                'error': 'No products found to send'
            }), 400
        
        # Send products to Telegram
        result = telegram_service.send_products_stats(user_id, products)
        
        if result['success']:
            return jsonify({
                'success': True,
                'message': result['message'],
                'products_count': len(products),
                'message_id': result.get('message_id'),
                'chat_id': result.get('chat_id')
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Failed to send products to Telegram'),
                'error_code': result.get('error_code')
            }), 400
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error sending products stats to Telegram'
        }), 500

# Settings Endpoints
@app.route('/api/settings', methods=['GET'])
@require_auth
def get_settings():
    """Get user settings"""
    try:
        user_id = request.current_user['user_id']
        settings = settings_service.get_user_settings(user_id)
        return jsonify({
            'success': True,
            'settings': settings
        })
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error fetching settings'
        }), 500

@app.route('/api/settings', methods=['POST'])
@require_auth
def update_settings():
    """Update user settings"""
    try:
        user_id = request.current_user['user_id']
        data = request.json or {}
        
        success = settings_service.update_user_settings(user_id, data)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Settings updated successfully'
            })
        else:
            return jsonify({
                'error': 'Failed to update settings'
            }), 400
    except Exception as e:
        return jsonify({
            'error': str(e),
            'message': 'Error updating settings'
        }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

