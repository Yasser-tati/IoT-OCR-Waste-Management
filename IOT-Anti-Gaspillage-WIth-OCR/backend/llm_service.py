import os
from datetime import date, timedelta
from dotenv import load_dotenv
from pathlib import Path

# Get the directory where this file is located (backend folder)
BACKEND_DIR = Path(__file__).parent

# Load environment variables from .env file in the backend directory
env_path = BACKEND_DIR / '.env'

# Try loading from explicit path first
if env_path.exists():
    result = load_dotenv(dotenv_path=env_path, override=True)
    if result:
        print(f"✅ Loaded .env from: {env_path}")
else:
    print(f"⚠️  .env file not found at: {env_path}")

# Also try loading from current directory as fallback
load_dotenv(override=True)

class LLMService:
    def __init__(self):
        """Initialize Groq service"""
        # Reload environment variables to ensure they're available
        if env_path.exists():
            load_dotenv(dotenv_path=env_path, override=True)
        
        # Get and strip whitespace from API key
        api_key = os.getenv('GROQ_API_KEY')
        
        # If not found in environment, try reading .env file directly as fallback
        if not api_key and env_path.exists():
            try:
                with open(env_path, 'r', encoding='utf-8-sig') as f:  # utf-8-sig automatically strips BOM
                    for line in f:
                        line = line.strip()
                        # Handle BOM if present (strip it)
                        if line.startswith('\ufeff'):
                            line = line[1:]
                        if line.startswith('GROQ_API_KEY='):
                            api_key = line.split('=', 1)[1].strip()
                            # Remove quotes if present
                            if api_key.startswith('"') and api_key.endswith('"'):
                                api_key = api_key[1:-1]
                            elif api_key.startswith("'") and api_key.endswith("'"):
                                api_key = api_key[1:-1]
                            print(f"✅ GROQ_API_KEY loaded directly from .env file")
                            break
            except Exception as e:
                print(f"⚠️  Error reading .env file directly: {e}")
        
        self.groq_api_key = api_key.strip() if api_key else None
        
        # Debug output
        if self.groq_api_key:
            # Mask the key for security (show first 10 chars)
            masked_key = self.groq_api_key[:10] + "..." if len(self.groq_api_key) > 10 else "***"
            print(f"✅ GROQ_API_KEY loaded: {masked_key}")
        else:
            print(f"⚠️  GROQ_API_KEY not found in environment variables.")
            print(f"   Checked .env file at: {env_path}")
            print(f"   File exists: {env_path.exists()}")
            if env_path.exists():
                print(f"   File size: {env_path.stat().st_size} bytes")
                # Show first few lines for debugging
                try:
                    with open(env_path, 'r', encoding='utf-8') as f:
                        lines = f.readlines()[:3]
                        print(f"   First lines: {[line.strip() for line in lines]}")
                except:
                    pass
        self.use_groq = False
        self.client = None
        self.model = None
        
        if not self.groq_api_key:
            print("⚠️ GROQ_API_KEY not found in environment variables. Using fallback recommendations.")
            return
        
        try:
            from groq import Groq
            self.client = Groq(api_key=self.groq_api_key)
            # Model selection: Llama 3.3 70B Versatile
            self.model = "llama-3.3-70b-versatile"
            self.use_groq = True
            print(f"✅ Groq client initialized successfully with model: {self.model}")
        except ImportError:
            print("⚠️ Groq package not installed. Install it with: pip install groq")
            print("   Using fallback recommendations.")
        except Exception as e:
            print(f"⚠️ Could not initialize Groq: {e}")
            print("   Using fallback recommendations.")

    def generate_recommendation(self, product_name, expiration_date, status, days_remaining):
        """Generate recommendation based on product status"""
        if self.use_groq and self.client is not None:
            try:
                return self._generate_with_groq(product_name, expiration_date, status, days_remaining)
            except Exception as e:
                print(f"⚠️ Error in Groq API call: {e}")
                print(f"   Falling back to rule-based recommendations.")
                return self._generate_fallback(product_name, expiration_date, status, days_remaining)
        else:
            return self._generate_fallback(product_name, expiration_date, status, days_remaining)

    def _generate_with_groq(self, product_name, expiration_date, status, days_remaining):
        """Generate recommendation using Groq API"""
        if self.client is None:
            raise ValueError("Groq client is not initialized")
        
        # Format expiration_date if it's a date object
        if isinstance(expiration_date, date):
            exp_date_str = expiration_date.strftime('%d/%m/%Y')
        else:
            exp_date_str = str(expiration_date)
        
        if status == 'expired':
            prompt = f"""As an expert in food safety and waste management, the product "{product_name}" has passed its expiration date ({exp_date_str}).

Provide a structured and professional response in English with the following sections (use bold titles and bullet lists):

**Health Risks**: Briefly explain the specific risks for this type of product (2-3 sentences maximum).

**Recycling**: Give clear and concise advice on recycling the packaging (2-3 points maximum).

**Waste Prevention**: Suggest 3-4 practical and actionable tips to avoid this type of waste in the future.

Use a professional, clear, and helpful tone. Format with bold titles (**text**) and bullet lists (- point)."""
        elif status == 'alert':
            prompt = f"""As a culinary expert, the product "{product_name}" expires in {days_remaining} day(s) ({exp_date_str}).

Provide a structured and practical response in English with the following sections:

**Suggested Recipe**: [Recipe name]

**Ingredients**: List the main ingredients needed (3-5 ingredients).

**Preparation**: Give 3-4 simple and clear steps to quickly prepare this dish.

Use an encouraging and practical tone. Format with bold titles (**text**) and bullet lists (- point)."""
        else:
            prompt = f"""The product "{product_name}" is valid until {exp_date_str}.

Provide professional and practical storage advice in English. Structure your response with:

**Storage Tips**: 3-4 specific tips to maximize the freshness of this type of product.

Use an informative and helpful tone. Format with bold titles (**text**) and bullet lists (- point)."""

        # Groq uses an identical API structure to OpenAI's recent versions
        completion = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a culinary and health assistant expert in food management and waste prevention."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7,
            top_p=1,
            stream=False
        )
        
        response = completion.choices[0].message.content.strip()
        print(f"✅ Groq API call successful")
        return response

    def _generate_fallback(self, product_name, expiration_date, status, days_remaining):
        """Rule-based fallback for offline support"""
        if status == 'expired':
            return f"⚠️ EXPIRED PRODUCT - {product_name}\nHigh health risks. Do not consume. Dispose of the product appropriately according to local recycling guidelines."
        elif status == 'alert':
            return f"⚠️ ALERT - {product_name} expires in {days_remaining} day(s).\nConsume quickly or freeze if possible. Idea: use it in a simple recipe today."
        else:
            return f"✅ {product_name} is valid.\nTip: Store in a cool, dry place, away from direct light to maximize freshness."