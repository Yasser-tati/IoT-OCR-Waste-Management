import sqlite3
import json
import os
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional

class ProductService:
    def __init__(self, db_file='auth.db', json_file='products.json'):
        """Initialize product service with SQLite database storage"""
        self.db_file = db_file
        self.json_file = json_file  # Keep reference for migration
        self._init_database()
        self._migrate_from_json()
    
    def _init_database(self):
        """Initialize database with products table"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                user_id INTEGER,
                name TEXT NOT NULL,
                expiration_date TEXT NOT NULL,
                image_url TEXT,
                recommendation TEXT,
                scanned_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # Create index on user_id for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_products_user_id ON products(user_id)
        ''')
        
        conn.commit()
        conn.close()
    
    def _migrate_from_json(self):
        """Migrate existing products from JSON file to database"""
        if not os.path.exists(self.json_file):
            return
        
        try:
            # Check if migration already done by checking if any products exist
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM products')
            count = cursor.fetchone()[0]
            
            if count > 0:
                # Products already exist in database, skip migration
                conn.close()
                return
            
            # Load products from JSON
            with open(self.json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                products = data.get('products', [])
            
            if not products:
                conn.close()
                return
            
            # Insert products into database
            migrated_count = 0
            for product in products:
                try:
                    # Ensure all required fields exist
                    product_id = product.get('id')
                    if not product_id:
                        continue
                    
                    # Parse dates
                    expiration_date = product.get('expiration_date', '')
                    scanned_at = product.get('scanned_at', datetime.now().isoformat())
                    
                    # Normalize date formats
                    if isinstance(expiration_date, str):
                        try:
                            # Try to parse and normalize
                            exp_date = datetime.fromisoformat(
                                expiration_date.replace('Z', '+00:00')
                            ).date().isoformat()
                        except:
                            exp_date = expiration_date
                    else:
                        exp_date = expiration_date.isoformat() if hasattr(expiration_date, 'isoformat') else str(expiration_date)
                    
                    if isinstance(scanned_at, str):
                        scanned_at_iso = scanned_at
                    else:
                        scanned_at_iso = scanned_at.isoformat() if hasattr(scanned_at, 'isoformat') else datetime.now().isoformat()
                    
                    cursor.execute('''
                        INSERT OR IGNORE INTO products 
                        (id, user_id, name, expiration_date, image_url, recommendation, scanned_at, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        product_id,
                        product.get('user_id'),
                        product.get('name', ''),
                        exp_date,
                        product.get('image_url'),
                        product.get('recommendation'),
                        scanned_at_iso,
                        datetime.now().isoformat()
                    ))
                    migrated_count += 1
                except Exception as e:
                    print(f"Error migrating product {product.get('id')}: {e}")
                    continue
            
            conn.commit()
            conn.close()
            
            if migrated_count > 0:
                print(f"✅ Migrated {migrated_count} products from JSON to database")
        except Exception as e:
            print(f"Error migrating products from JSON: {e}")
    
    def _generate_id(self):
        """Generate unique product ID"""
        return str(int(datetime.now().timestamp() * 1000))
    
    def _calculate_status(self, expiration_date_str: str) -> str:
        """Calculate product status based on expiration date"""
        try:
            if isinstance(expiration_date_str, str):
                exp_date = datetime.fromisoformat(expiration_date_str.replace('Z', '+00:00')).date()
            else:
                exp_date = expiration_date_str
            
            today = date.today()
            days_diff = (exp_date - today).days
            
            if days_diff < 0:
                return 'expired'
            elif days_diff <= 3:
                return 'alert'
            else:
                return 'valid'
        except:
            return 'valid'
    
    def get_all_products(self, user_id: Optional[int] = None) -> List[Dict]:
        """Get all products, optionally filtered by user_id"""
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                cursor.execute('''
                    SELECT * FROM products 
                    WHERE user_id = ?
                    ORDER BY expiration_date ASC
                ''', (user_id,))
            else:
                cursor.execute('''
                    SELECT * FROM products 
                    ORDER BY expiration_date ASC
                ''')
            
            rows = cursor.fetchall()
            products = []
            
            for row in rows:
                # Handle created_at field - use scanned_at as fallback if it doesn't exist
                try:
                    created_at = row['created_at']
                except (KeyError, IndexError):
                    created_at = row['scanned_at']
                
                product = {
                    'id': row['id'],
                    'user_id': row['user_id'],
                    'name': row['name'],
                    'expiration_date': row['expiration_date'],
                    'image_url': row['image_url'],
                    'recommendation': row['recommendation'],
                    'scanned_at': row['scanned_at'],
                    'created_at': created_at
                }
                # Calculate status
                product['status'] = self._calculate_status(product['expiration_date'])
                products.append(product)
            
            return products
        finally:
            conn.close()
    
    def create_product(self, name: str, expiration_date: date, user_id: int, image_url: Optional[str] = None, recommendation: Optional[str] = None, scanned_at: Optional[datetime] = None) -> Dict:
        """Create a new product"""
        product_id = self._generate_id()
        expiration_date_str = expiration_date.isoformat()
        scanned_at_str = (scanned_at or datetime.now()).isoformat()
        created_at_str = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO products 
                (id, user_id, name, expiration_date, image_url, recommendation, scanned_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                product_id,
                user_id,
                name,
                expiration_date_str,
                image_url,
                recommendation,
                scanned_at_str,
                created_at_str
            ))
            
            conn.commit()
            
            product = {
                'id': product_id,
                'user_id': user_id,
                'name': name,
                'expiration_date': expiration_date_str,
                'image_url': image_url,
                'recommendation': recommendation,
                'scanned_at': scanned_at_str,
                'created_at': created_at_str,
                'status': self._calculate_status(expiration_date_str)
            }
            
            return product
        except Exception as e:
            conn.rollback()
            raise Exception(f"Error creating product: {e}")
        finally:
            conn.close()
    
    def delete_product(self, product_id: str, user_id: Optional[int] = None) -> bool:
        """Delete a product by ID, optionally verifying user ownership"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            # First check if product exists and verify ownership if user_id provided
            if user_id is not None:
                cursor.execute('''
                    SELECT user_id FROM products WHERE id = ?
                ''', (product_id,))
                result = cursor.fetchone()
                
                if not result:
                    return False
                
                if result[0] != user_id:
                    return False
            
            # Delete the product
            cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
            deleted = cursor.rowcount > 0
            conn.commit()
            
            return deleted
        except Exception as e:
            conn.rollback()
            print(f"Error deleting product: {e}")
            return False
        finally:
            conn.close()
    
    def get_statistics(self, user_id: Optional[int] = None) -> Dict:
        """Get product statistics, optionally filtered by user_id"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                cursor.execute('''
                    SELECT expiration_date FROM products 
                    WHERE user_id = ?
                ''', (user_id,))
            else:
                cursor.execute('SELECT expiration_date FROM products')
            
            rows = cursor.fetchall()
            today = date.today()
            
            valid_count = 0
            alert_count = 0
            expired_count = 0
            
            for row in rows:
                try:
                    exp_date_str = row[0]
                    exp_date = datetime.fromisoformat(
                        exp_date_str.replace('Z', '+00:00')
                    ).date()
                    days_diff = (exp_date - today).days
                    
                    if days_diff < 0:
                        expired_count += 1
                    elif days_diff <= 3:
                        alert_count += 1
                    else:
                        valid_count += 1
                except:
                    continue
            
            total = valid_count + alert_count + expired_count
            
            return {
                'total': total,
                'valid': valid_count,
                'alert': alert_count,
                'expired': expired_count
            }
        finally:
            conn.close()
    
    def get_products_by_ids(self, product_ids: List[str], user_id: Optional[int] = None) -> List[Dict]:
        """Get products by their IDs, optionally filtered by user_id"""
        if not product_ids:
            return []
        
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            placeholders = ','.join(['?'] * len(product_ids))
            if user_id is not None:
                query = f'''
                    SELECT * FROM products 
                    WHERE id IN ({placeholders}) AND user_id = ?
                    ORDER BY expiration_date ASC
                '''
                cursor.execute(query, (*product_ids, user_id))
            else:
                query = f'''
                    SELECT * FROM products 
                    WHERE id IN ({placeholders})
                    ORDER BY expiration_date ASC
                '''
                cursor.execute(query, product_ids)
            
            rows = cursor.fetchall()
            products = []
            
            for row in rows:
                try:
                    created_at = row['created_at']
                except (KeyError, IndexError):
                    created_at = row['scanned_at']
                
                product = {
                    'id': row['id'],
                    'user_id': row['user_id'],
                    'name': row['name'],
                    'expiration_date': row['expiration_date'],
                    'image_url': row['image_url'],
                    'recommendation': row['recommendation'],
                    'scanned_at': row['scanned_at'],
                    'created_at': created_at
                }
                # Calculate status
                product['status'] = self._calculate_status(product['expiration_date'])
                products.append(product)
            
            return products
        finally:
            conn.close()
    
    def get_waste_trends(self, user_id: Optional[int] = None, days: int = 30) -> List[Dict]:
        """Get waste trends over time (expired products by day)"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            end_date = date.today()
            start_date = end_date - timedelta(days=days)
            
            if user_id is not None:
                cursor.execute('''
                    SELECT expiration_date, COUNT(*) as count
                    FROM products
                    WHERE user_id = ? AND expiration_date < date('now')
                    AND expiration_date >= ?
                    GROUP BY expiration_date
                    ORDER BY expiration_date ASC
                ''', (user_id, start_date.isoformat()))
            else:
                cursor.execute('''
                    SELECT expiration_date, COUNT(*) as count
                    FROM products
                    WHERE expiration_date < date('now')
                    AND expiration_date >= ?
                    GROUP BY expiration_date
                    ORDER BY expiration_date ASC
                ''', (start_date.isoformat(),))
            
            rows = cursor.fetchall()
            trends = []
            
            # Fill in missing dates with 0
            current_date = start_date
            row_index = 0
            
            while current_date <= end_date:
                date_str = current_date.isoformat()
                count = 0
                
                if row_index < len(rows) and rows[row_index][0] == date_str:
                    count = rows[row_index][1]
                    row_index += 1
                
                trends.append({
                    'date': date_str,
                    'expired': count
                })
                current_date += timedelta(days=1)
            
            return trends
        finally:
            conn.close()
    
    def get_expiry_patterns(self, user_id: Optional[int] = None, limit: int = 10) -> List[Dict]:
        """Get products that expire most frequently"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            if user_id is not None:
                cursor.execute('''
                    SELECT name, COUNT(*) as count
                    FROM products
                    WHERE user_id = ?
                    GROUP BY name
                    ORDER BY count DESC
                    LIMIT ?
                ''', (user_id, limit))
            else:
                cursor.execute('''
                    SELECT name, COUNT(*) as count
                    FROM products
                    GROUP BY name
                    ORDER BY count DESC
                    LIMIT ?
                ''', (limit,))
            
            rows = cursor.fetchall()
            patterns = []
            
            for row in rows:
                patterns.append({
                    'name': row[0],
                    'count': row[1]
                })
            
            return patterns
        finally:
            conn.close()
    
    def get_monthly_report(self, user_id: Optional[int] = None, months: int = 6) -> List[Dict]:
        """Get monthly statistics report"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            today = date.today()
            reports = []
            
            for i in range(months - 1, -1, -1):
                # Calculate month start properly
                target_month = today.month - i
                target_year = today.year
                while target_month < 1:
                    target_month += 12
                    target_year -= 1
                while target_month > 12:
                    target_month -= 12
                    target_year += 1
                
                month_start = date(target_year, target_month, 1)
                # Get last day of month
                if target_month == 12:
                    month_end = date(target_year + 1, 1, 1) - timedelta(days=1)
                else:
                    month_end = date(target_year, target_month + 1, 1) - timedelta(days=1)
                
                if user_id is not None:
                    cursor.execute('''
                        SELECT 
                            COUNT(*) as total,
                            SUM(CASE WHEN expiration_date < date('now') THEN 1 ELSE 0 END) as expired,
                            SUM(CASE WHEN expiration_date >= date('now') AND 
                                expiration_date <= date('now', '+3 days') THEN 1 ELSE 0 END) as alert,
                            SUM(CASE WHEN expiration_date > date('now', '+3 days') THEN 1 ELSE 0 END) as valid
                        FROM products
                        WHERE user_id = ? AND scanned_at >= ? AND scanned_at < ?
                    ''', (user_id, month_start.isoformat(), (month_end + timedelta(days=1)).isoformat()))
                else:
                    cursor.execute('''
                        SELECT 
                            COUNT(*) as total,
                            SUM(CASE WHEN expiration_date < date('now') THEN 1 ELSE 0 END) as expired,
                            SUM(CASE WHEN expiration_date >= date('now') AND 
                                expiration_date <= date('now', '+3 days') THEN 1 ELSE 0 END) as alert,
                            SUM(CASE WHEN expiration_date > date('now', '+3 days') THEN 1 ELSE 0 END) as valid
                        FROM products
                        WHERE scanned_at >= ? AND scanned_at < ?
                    ''', (month_start.isoformat(), (month_end + timedelta(days=1)).isoformat()))
                
                row = cursor.fetchone()
                if row:
                    reports.append({
                        'month': month_start.strftime('%Y-%m'),
                        'label': month_start.strftime('%b %Y'),
                        'total': row[0] or 0,
                        'expired': row[1] or 0,
                        'alert': row[2] or 0,
                        'valid': row[3] or 0
                    })
            
            return reports
        finally:
            conn.close()
    
    def get_weekly_report(self, user_id: Optional[int] = None, weeks: int = 8) -> List[Dict]:
        """Get weekly statistics report"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            today = date.today()
            reports = []
            
            for i in range(weeks - 1, -1, -1):
                week_start = today - timedelta(days=today.weekday() + 7 * i)
                week_end = week_start + timedelta(days=6)
                
                if user_id is not None:
                    cursor.execute('''
                        SELECT 
                            COUNT(*) as total,
                            SUM(CASE WHEN expiration_date < date('now') THEN 1 ELSE 0 END) as expired,
                            SUM(CASE WHEN expiration_date >= date('now') AND 
                                expiration_date <= date('now', '+3 days') THEN 1 ELSE 0 END) as alert,
                            SUM(CASE WHEN expiration_date > date('now', '+3 days') THEN 1 ELSE 0 END) as valid
                        FROM products
                        WHERE user_id = ? AND scanned_at >= ? AND scanned_at < ?
                    ''', (user_id, week_start.isoformat(), (week_end + timedelta(days=1)).isoformat()))
                else:
                    cursor.execute('''
                        SELECT 
                            COUNT(*) as total,
                            SUM(CASE WHEN expiration_date < date('now') THEN 1 ELSE 0 END) as expired,
                            SUM(CASE WHEN expiration_date >= date('now') AND 
                                expiration_date <= date('now', '+3 days') THEN 1 ELSE 0 END) as alert,
                            SUM(CASE WHEN expiration_date > date('now', '+3 days') THEN 1 ELSE 0 END) as valid
                        FROM products
                        WHERE scanned_at >= ? AND scanned_at < ?
                    ''', (week_start.isoformat(), (week_end + timedelta(days=1)).isoformat()))
                
                row = cursor.fetchone()
                if row:
                    reports.append({
                        'week': f"{week_start.isoformat()}",
                        'label': f"Week {i + 1}",
                        'date_range': f"{week_start.strftime('%b %d')} - {week_end.strftime('%b %d')}",
                        'total': row[0] or 0,
                        'expired': row[1] or 0,
                        'alert': row[2] or 0,
                        'valid': row[3] or 0
                    })
            
            return reports
        finally:
            conn.close()

