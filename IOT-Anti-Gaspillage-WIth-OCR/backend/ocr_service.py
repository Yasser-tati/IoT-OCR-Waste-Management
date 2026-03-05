import easyocr
import cv2
import numpy as np
from PIL import Image
import re
from datetime import datetime, date, timedelta
from calendar import monthrange
from dateutil import parser
import os
import tempfile

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    print("Warning: pytesseract not installed. Install with: pip install pytesseract")

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("Warning: ultralytics not installed. Install with: pip install ultralytics")

class OCRService:
    def __init__(self, yolo_model_path='best.pt'):
        """Initialize OCR readers (EasyOCR + Tesseract) and YOLO model"""
        print("Initializing OCR service...")
        
        # Initialize YOLO model for date detection
        self.yolo_model = None
        self.yolo_available = YOLO_AVAILABLE
        if self.yolo_available:
            try:
                # Get the directory of this file to find best.pt
                current_dir = os.path.dirname(os.path.abspath(__file__))
                model_path = os.path.join(current_dir, yolo_model_path)
                
                if os.path.exists(model_path):
                    self.yolo_model = YOLO(model_path)
                    print(f"YOLO model loaded successfully from {model_path}")
                else:
                    print(f"Warning: YOLO model not found at {model_path}")
                    self.yolo_available = False
            except Exception as e:
                print(f"Warning: Could not initialize YOLO model: {e}")
                self.yolo_available = False
        else:
            print("Warning: ultralytics not available. YOLO date detection will be skipped.")
        
        # Initialize EasyOCR
        try:
            self.reader = easyocr.Reader(['fr', 'en'], gpu=False)
            print("EasyOCR initialized successfully")
        except Exception as e:
            print(f"Warning: Could not initialize EasyOCR: {e}")
            self.reader = None
        
        # Check Tesseract availability
        self.tesseract_available = TESSERACT_AVAILABLE
        if self.tesseract_available:
            try:
                # Test if Tesseract is installed
                pytesseract.get_tesseract_version()
                print("Tesseract OCR is available")
            except Exception as e:
                print(f"Warning: Tesseract not properly installed: {e}")
                self.tesseract_available = False
    
    def detect_date_region(self, image_path):
        """
        Use YOLO model to detect and crop all date regions from the image
        Returns a list of tuples: (cropped_image, confidence, bbox)
        Returns None if detection fails
        """
        if not self.yolo_available or self.yolo_model is None:
            print("DEBUG: YOLO not available, skipping date region detection")
            return None
        
        try:
            # Run YOLO inference with lower confidence threshold
            # Lower threshold to detect more regions (0.15 instead of 0.25)
            results = self.yolo_model(image_path, conf=0.15, verbose=False)
            
            # Get the first result (assuming single image)
            if len(results) == 0:
                print("DEBUG: YOLO returned no results")
                return None
            
            result = results[0]
            
            # Check if any detections were found
            if result.boxes is None or len(result.boxes) == 0:
                print("DEBUG: YOLO found no date regions")
                return None
            
            # Read the original image once
            img = cv2.imread(image_path)
            if img is None:
                print(f"Error: Could not read image at {image_path}")
                return None
            
            height, width = img.shape[:2]
            boxes = result.boxes
            confidences = boxes.conf.cpu().numpy()
            
            # Get all detections in original order (don't sort - keep YOLO's original detection order)
            all_detections = []
            for idx in range(len(boxes)):
                box = boxes.xyxy[idx].cpu().numpy()
                x1, y1, x2, y2 = map(int, box)
                confidence = float(confidences[idx])
                
                # Add padding around the detected region (10% on each side)
                padding_x = int((x2 - x1) * 0.1)
                padding_y = int((y2 - y1) * 0.1)
                
                x1_padded = max(0, x1 - padding_x)
                y1_padded = max(0, y1 - padding_y)
                x2_padded = min(width, x2 + padding_x)
                y2_padded = min(height, y2 + padding_y)
                
                # Crop the image
                cropped = img[y1_padded:y2_padded, x1_padded:x2_padded]
                
                if cropped.size == 0:
                    print(f"DEBUG: Skipping empty cropped region {idx}")
                    continue
                
                all_detections.append({
                    'cropped': cropped,
                    'confidence': confidence,
                    'bbox': (x1, y1, x2, y2),
                    'bbox_padded': (x1_padded, y1_padded, x2_padded, y2_padded),
                    'original_index': idx  # Keep track of original order
                })
                
                print(f"DEBUG: YOLO detected region {idx+1} at ({x1}, {y1}) to ({x2}, {y2}) with confidence {confidence:.2f}")
            
            # Keep original order (don't sort) - last detected is the last one in the list
            print(f"DEBUG: Found {len(all_detections)} date regions in original YOLO order")
            if len(all_detections) > 0:
                print(f"DEBUG: First region confidence: {all_detections[0]['confidence']:.2f}, Last region confidence: {all_detections[-1]['confidence']:.2f}")
            
            return all_detections
            
        except Exception as e:
            print(f"Error in YOLO date detection: {e}")
            return None
    
    def preprocess_image(self, image_path_or_array, pipeline_name='date_optimized'):
        """
        Advanced preprocessing with multiple pipeline techniques for better OCR accuracy
        Uses pipeline approach from ocr_pipeline.py
        """
        try:
            # Read image or use array
            if isinstance(image_path_or_array, np.ndarray):
                img = image_path_or_array.copy()
            else:
                img = cv2.imread(image_path_or_array)
                if img is None:
                    print(f"Error: Could not read image at {image_path_or_array}")
                    return None
            
            # Helper functions for preprocessing pipelines
            def to_gray(img): 
                return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
            
            def gaussian_blur(img, k=5): 
                return cv2.GaussianBlur(img, (k, k), 0)
            
            def median_blur(img, k=5): 
                return cv2.medianBlur(img, k)
            
            def clahe(img):
                c = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                return c.apply(img)
            
            def adaptive_thresh(img):
                return cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10)
            
            def otsu_thresh(img):
                _, t = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                return t
            
            def morph_open(img, k=2): 
                kernel = np.ones((k, k), np.uint8)
                return cv2.morphologyEx(img, cv2.MORPH_OPEN, kernel)
            
            def contrast_stretch(img):
                xp = [0, 64, 128, 192, 255]
                fp = [0, 16, 128, 240, 255]
                x = np.arange(256)
                table = np.interp(x, xp, fp).astype('uint8')
                return cv2.LUT(img, table)
            
            def blackhat_enhance(img):
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
                blackhat = cv2.morphologyEx(img, cv2.MORPH_BLACKHAT, kernel)
                return cv2.bitwise_not(blackhat)
            
            def upscale(img, factor=2):
                """Upscale image for better OCR accuracy"""
                h, w = img.shape[:2]
                return cv2.resize(img, (w * factor, h * factor), interpolation=cv2.INTER_CUBIC)
            
            def sharpen(img):
                """Sharpen image to improve character detection"""
                kernel_sharpening = np.array([[-1, -1, -1],
                                             [-1,  9, -1],
                                             [-1, -1, -1]])
                return cv2.filter2D(img, -1, kernel_sharpening)
            
            def enhance_contrast(img):
                """Enhance contrast for better character visibility"""
                # Apply CLAHE with higher clip limit for better contrast
                clahe_enhanced = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
                return clahe_enhanced.apply(img)
            
            # Define preprocessing pipelines (from ocr_pipeline.py) with upscaling and sharpening
            pipelines = {
                "date_optimized": [to_gray, upscale, enhance_contrast, sharpen, gaussian_blur, otsu_thresh],
                "inkjet_dark_ink": [to_gray, upscale, contrast_stretch, blackhat_enhance, sharpen, otsu_thresh],
                "photo_clahe": [to_gray, upscale, clahe, sharpen, adaptive_thresh, morph_open],
                "clean_scan": [to_gray, upscale, sharpen, otsu_thresh, morph_open]
            }
            
            # Apply the selected pipeline
            if pipeline_name in pipelines:
                processed = img.copy()
                for step in pipelines[pipeline_name]:
                    processed = step(processed)
                return processed
            else:
                # Fallback to date_optimized
                processed = img.copy()
                for step in pipelines["date_optimized"]:
                    processed = step(processed)
                return processed
            
        except Exception as e:
            print(f"Error preprocessing image: {e}")
            return None
    
    def preprocess_image_multiple(self, image_path):
        """
        Preprocess image with multiple methods (legacy method for compatibility)
        Returns multiple versions for OCR to try
        """
        try:
            # Read image
            img = cv2.imread(image_path)
            if img is None:
                print(f"Error: Could not read image at {image_path}")
                return None
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Upscale image for better OCR (2x resolution)
            height, width = gray.shape
            gray = cv2.resize(gray, (width * 2, height * 2), interpolation=cv2.INTER_CUBIC)
            
            # Apply bilateral filter
            bilateral = cv2.bilateralFilter(gray, 9, 75, 75)
            
            # Enhance contrast using CLAHE
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(bilateral)
            
            # Sharpen the image
            kernel_sharpening = np.array([[-1, -1, -1],
                                         [-1,  9, -1],
                                         [-1, -1, -1]])
            sharpened = cv2.filter2D(enhanced, -1, kernel_sharpening)
            
            # Denoise
            denoised = cv2.fastNlMeansDenoising(sharpened, None, 10, 7, 21)
            
            # Morphological operations
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
            morph = cv2.morphologyEx(denoised, cv2.MORPH_CLOSE, kernel)
            
            # Multiple thresholding methods
            _, otsu = cv2.threshold(morph, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            adaptive = cv2.adaptiveThreshold(
                morph, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 15, 3
            )
            
            adaptive_mean = cv2.adaptiveThreshold(
                morph, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                cv2.THRESH_BINARY, 15, 5
            )
            
            # Also try pipeline-based preprocessing
            date_optimized = self.preprocess_image(img, 'date_optimized')
            photo_clahe = self.preprocess_image(img, 'photo_clahe')
            
            return {
                'primary': adaptive,
                'otsu': otsu,
                'adaptive_mean': adaptive_mean,
                'date_optimized': date_optimized if date_optimized is not None else adaptive,
                'photo_clahe': photo_clahe if photo_clahe is not None else adaptive,
                'original': gray
            }
            
        except Exception as e:
            print(f"Error preprocessing image: {e}")
            return None
    
    def extract_text_tesseract(self, image, config=''):
        """
        Extract text using Tesseract OCR with custom configuration
        """
        if not self.tesseract_available:
            return None
        
        try:
            # Convert numpy array to PIL Image if needed
            if isinstance(image, np.ndarray):
                image_pil = Image.fromarray(image)
            else:
                image_pil = image
            
            # Extract text with Tesseract
            text = pytesseract.image_to_string(image_pil, config=config, lang='eng+fra')
            
            # Get confidence data
            data = pytesseract.image_to_data(image_pil, output_type=pytesseract.Output.DICT, lang='eng+fra')
            confidences = [int(conf) for conf in data['conf'] if conf != '-1']
            avg_confidence = sum(confidences) / len(confidences) / 100.0 if confidences else 0.0
            
            return {
                'text': text.strip(),
                'confidence': avg_confidence
            }
        except Exception as e:
            print(f"Warning: Tesseract extraction failed: {e}")
            return None
    
    def _correct_ocr_apostrophes(self, text):
        """
        Correct common OCR errors: apostrophes in date patterns should be dots
        Examples: "2021'02.04" -> "2021.02.04", "16'02'2021" -> "16.02.2021"
        """
        # Pattern: 4 digits, apostrophe, 1-2 digits, dot/apostrophe, 1-2 digits (YYYY'MM.DD or YYYY'MM'DD)
        text = re.sub(r'(\d{4})[\'\`](\d{1,2})[\.\'\`](\d{1,2})', r'\1.\2.\3', text)
        # Pattern: 1-2 digits, apostrophe, 1-2 digits, dot/apostrophe, 2-4 digits (DD'MM.YYYY or DD'MM'YYYY)
        text = re.sub(r'(\d{1,2})[\'\`](\d{1,2})[\.\'\`](\d{2,4})', r'\1.\2.\3', text)
        return text
    
    def _correct_ocr_errors(self, text):
        """
        Correct common OCR errors in date patterns:
        - Character confusion: 7->2, 0->O, 1->I, 5->S, etc.
        - Missing separators in dates
        - Comma instead of dot
        - Compact formats like "7202108,14" -> "2021.08.14"
        """
        # First, try to correct compact malformed dates like "7202108,14" -> "2021.08.14"
        # Pattern: 7 or 2 followed by 5-7 digits, comma/dot, 1-2 digits (likely YYYYMMDD,DD format)
        # Try to fix: 7202108,14 -> 2021.08.14 (correct 7->2, add dots, comma->dot)
        compact_pattern = r'\b([27])(\d{5,7})[,\.](\d{1,2})\b'
        def fix_compact_date(match):
            first_digit = match.group(1)
            middle = match.group(2)
            last = match.group(3)
            
            # If first digit is 7, likely should be 2 (common OCR error: 7->2)
            if first_digit == '7' and len(middle) >= 5:
                # For "7202108,14": first_digit=7, middle="202108", last="14"
                # The "7" is an OCR error, middle "202108" should be "2021.08"
                if len(middle) == 6:
                    # Try: 202108 -> 2021.08
                    year_candidate = int(middle[:4])
                    month_candidate = int(middle[4:6])
                    if 2000 <= year_candidate <= 2099 and 1 <= month_candidate <= 12:
                        year = middle[:4]
                        month = middle[4:6]
                        day = last
                        print(f"DEBUG: Correcting OCR error: {first_digit}{middle},{day} -> {year}.{month}.{day}")
                        return f"{year}.{month}.{day}"
                # If middle is 5 digits, try: 02108 -> 2021.08 (assuming missing first 2)
                elif len(middle) == 5 and middle.startswith('02'):
                    year = '20' + middle[:2]
                    month = middle[2:4]
                    day = last
                    print(f"DEBUG: Correcting OCR error: {first_digit}{middle},{day} -> {year}.{month}.{day}")
                    return f"{year}.{month}.{day}"
            
            # If first digit is 2, might be correct but missing separator
            if first_digit == '2' and len(middle) >= 5:
                if len(middle) == 6:
                    year_candidate = int(middle[:4])
                    month_candidate = int(middle[4:6])
                    if 2000 <= year_candidate <= 2099 and 1 <= month_candidate <= 12:
                        year = middle[:4]
                        month = middle[4:6]
                        day = last
                        print(f"DEBUG: Correcting compact date: {first_digit}{middle},{day} -> {year}.{month}.{day}")
                        return f"{year}.{month}.{day}"
            
            return match.group(0)  # Return original if can't fix
        
        text = re.sub(compact_pattern, fix_compact_date, text)
        
        # Convert commas to dots in date patterns (after fixing compact formats)
        # Pattern: digits, comma, digits (likely date separator)
        text = re.sub(r'(\d{1,4})[,](\d{1,2})[,]?(\d{1,4})', r'\1.\2.\3', text)
        
        # Fix missing leading zero in months/days: "28.0.7.2021" -> "28.07.2021"
        # Pattern: DD.0.M.YYYY -> DD.0M.YYYY (removes the dot between 0 and month digit)
        # Example: "28.0.7.2021" -> "28.07.2021"
        def fix_zero_dot_digit(match):
            day = match.group(1)
            zero = match.group(2)
            month_digit = match.group(3)
            year = match.group(4)
            # Reconstruct as DD.0M.YYYY (remove the dot between 0 and month)
            if zero == '0' and month_digit in '123456789':
                corrected = f"{day}.0{month_digit}.{year}"
                print(f"DEBUG: Correcting zero-dot-digit: {match.group(0)} -> {corrected}")
                return corrected
            return match.group(0)
        
        # Pattern: DD.0.M.YYYY -> DD.0M.YYYY (removes dot between 0 and single digit month)
        text = re.sub(r'(\d{1,2})\.(0)\.([1-9])\.(\d{4})', fix_zero_dot_digit, text)
        
        # Also handle: YYYY.0.M.DD format
        text = re.sub(r'(\d{4})\.(0)\.([1-9])\.(\d{1,2})', r'\1.0\3.\4', text)
        
        # Fix: DD.0M.YYYY where M is single digit (should already be 0M, but ensure it's correct)
        # This handles cases where OCR already has "0" but might have other issues
        text = re.sub(r'(\d{1,2})\.0([1-9])\.(\d{4})', r'\1.0\2.\3', text)
        
        # Fix common character confusions in date context
        # 7 -> 2 (common in years: 72021 -> 2021)
        # But be careful: only in date-like patterns
        # Pattern: 7 followed by 3 digits (likely year starting with 7 but should be 2)
        text = re.sub(r'\b7(\d{3})\b', r'2\1', text)  # 72021 -> 2021
        
        # Fix missing dots in YYYYMMDD format
        # Pattern: 8 digits that could be YYYYMMDD
        def fix_missing_dots(match):
            digits = match.group(0)
            if len(digits) == 8:
                # Try YYYYMMDD format
                year = digits[:4]
                month = digits[4:6]
                day = digits[6:8]
                # Validate: year should be 2000-2099, month 01-12, day 01-31
                if 2000 <= int(year) <= 2099 and 1 <= int(month) <= 12 and 1 <= int(day) <= 31:
                    return f"{year}.{month}.{day}"
            return digits
        
        text = re.sub(r'\b(\d{8})\b', fix_missing_dots, text)
        
        # Fix YYYYMM.DD format (missing separator between year and month)
        # Pattern: 6 digits (YYYYMM) followed by dot and 1-2 digits (DD) - e.g., "202202.19" -> "2022.02.19"
        def fix_yyyymm_dot_dd(match):
            yyyymm = match.group(1)
            dd = match.group(2)
            year = yyyymm[:4]
            month = yyyymm[4:6]
            if 2000 <= int(year) <= 2099 and 1 <= int(month) <= 12 and 1 <= int(dd) <= 31:
                corrected = f"{year}.{month}.{dd}"
                print(f"DEBUG: Correcting YYYYMM.DD: {match.group(0)} -> {corrected}")
                return corrected
            return match.group(0)
        
        text = re.sub(r'\b(\d{6})\.(\d{1,2})\b', fix_yyyymm_dot_dd, text)
        
        # Fix DD.MMYYYY format (missing separator between month and year)
        # Pattern: 1-2 digits (DD) followed by dot and 6 digits (MMYYYY) - e.g., "19.022022" -> "19.02.2022"
        def fix_dd_dot_mmyyyy(match):
            dd = match.group(1)
            mmyyyy = match.group(2)
            month = mmyyyy[:2]
            year = mmyyyy[2:6]
            if 2000 <= int(year) <= 2099 and 1 <= int(month) <= 12 and 1 <= int(dd) <= 31:
                corrected = f"{dd}.{month}.{year}"
                print(f"DEBUG: Correcting DD.MMYYYY: {match.group(0)} -> {corrected}")
                return corrected
            return match.group(0)
        
        text = re.sub(r'\b(\d{1,2})\.(\d{6})\b', fix_dd_dot_mmyyyy, text)
        
        # Fix DDMM.YYYY format (missing separator between day and month)
        # Pattern: 4 digits (DDMM) followed by dot and 4 digits (YYYY) - e.g., "1902.2022" -> "19.02.2022"
        def fix_ddmm_dot_yyyy(match):
            ddmm = match.group(1)
            yyyy = match.group(2)
            day = ddmm[:2]
            month = ddmm[2:4]
            if 2000 <= int(yyyy) <= 2099 and 1 <= int(month) <= 12 and 1 <= int(day) <= 31:
                corrected = f"{day}.{month}.{yyyy}"
                print(f"DEBUG: Correcting DDMM.YYYY: {match.group(0)} -> {corrected}")
                return corrected
            return match.group(0)
        
        text = re.sub(r'\b(\d{4})\.(\d{4})\b', fix_ddmm_dot_yyyy, text)
        
        # Fix YYYYMM/DD or YYYYMM-DD format (missing separator between year and month)
        # Pattern: 6 digits (YYYYMM) followed by slash/dash and 1-2 digits (DD) - e.g., "202202/19" -> "2022/02/19"
        def fix_yyyymm_sep_dd(match):
            yyyymm = match.group(1)
            sep = match.group(2)
            dd = match.group(3)
            year = yyyymm[:4]
            month = yyyymm[4:6]
            if 2000 <= int(year) <= 2099 and 1 <= int(month) <= 12 and 1 <= int(dd) <= 31:
                corrected = f"{year}{sep}{month}{sep}{dd}"
                print(f"DEBUG: Correcting YYYYMM{sep}DD: {match.group(0)} -> {corrected}")
                return corrected
            return match.group(0)
        
        text = re.sub(r'\b(\d{6})([/-])(\d{1,2})\b', fix_yyyymm_sep_dd, text)
        
        # Fix YYYYMM DD format (missing separator, space between month-day)
        # Pattern: 6 digits (YYYYMM) followed by space and 1-2 digits (DD) - e.g., "202202 19" -> "2022.02.19"
        def fix_yyyymm_space_dd(match):
            yyyymm = match.group(1)
            dd = match.group(2)
            year = yyyymm[:4]
            month = yyyymm[4:6]
            if 2000 <= int(year) <= 2099 and 1 <= int(month) <= 12 and 1 <= int(dd) <= 31:
                corrected = f"{year}.{month}.{dd}"
                print(f"DEBUG: Correcting YYYYMM DD: {match.group(0)} -> {corrected}")
                return corrected
            return match.group(0)
        
        text = re.sub(r'\b(\d{6})\s+(\d{1,2})\b', fix_yyyymm_space_dd, text)
        
        # Fix missing leading digit in dates (e.g., "5.09.2024" -> "15.09.2024")
        # Pattern: single digit, dot, 2 digits (month), dot, 4 digits (year)
        def fix_missing_leading_digit(match):
            day = int(match.group(1))
            month = int(match.group(2))
            year = int(match.group(3))
            
            # If day is 1-9 and month is valid, try adding leading 1 (common OCR error)
            # Only for dates that make sense: 1-9 -> 10-19
            if 1 <= day <= 9 and 1 <= month <= 12 and 2000 <= year <= 2099:
                # Try with leading 1: 5 -> 15
                day_with_leading = 10 + day
                if 1 <= day_with_leading <= 31:
                    try:
                        # Validate the date exists
                        test_date = date(year, month, day_with_leading)
                        print(f"DEBUG: Correcting missing leading digit: {day}.{month}.{year} -> {day_with_leading}.{month}.{year}")
                        return f"{day_with_leading}.{month}.{year}"
                    except ValueError:
                        pass
            
            return match.group(0)  # Return original if can't fix
        
        # Pattern: single digit, dot, 1-2 digits (month), dot, 4 digits (year)
        text = re.sub(r'\b(\d)\.(\d{1,2})\.(\d{4})\b', fix_missing_leading_digit, text)
        
        return text
    
    def extract_text_from_single_image(self, image_path_or_array, use_pipelines=True):
        """
        Extract text from a single image (path or numpy array) using OCR
        Uses pipeline approach from ocr_pipeline.py with multiple preprocessing methods
        Returns the best extracted text from multiple OCR engines and methods
        """
        # Convert numpy array to temporary file if needed
        temp_file_path = None
        if isinstance(image_path_or_array, np.ndarray):
            # Save numpy array to temporary file
            temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
            temp_file_path = temp_file.name
            temp_file.close()
            cv2.imwrite(temp_file_path, image_path_or_array)
            ocr_image_path = temp_file_path
            img_array = image_path_or_array
        else:
            ocr_image_path = image_path_or_array
            img_array = None
        
        try:
            all_texts = []
            
            if use_pipelines:
                # Use pipeline approach from ocr_pipeline.py
                pipeline_names = ['date_optimized', 'inkjet_dark_ink', 'photo_clahe', 'clean_scan']
                
                for pipeline_name in pipeline_names:
                    try:
                        # Preprocess with this pipeline
                        processed = self.preprocess_image(img_array if img_array is not None else ocr_image_path, pipeline_name)
                        if processed is None:
                            continue
                        
                        # Try EasyOCR
                        if self.reader is not None:
                            try:
                                result = self.reader.readtext(processed, detail=1, paragraph=False)
                                # Filter by confidence (minimum 0.2 for date detection, lower threshold to catch all parts)
                                # Also sort by position (left to right, top to bottom) to preserve order
                                filtered_result = [det for det in result if det[2] >= 0.2]
                                if filtered_result:
                                    # Sort by position: top to bottom, then left to right
                                    filtered_result.sort(key=lambda x: (x[0][0][1], x[0][0][0]))  # Sort by y, then x
                                    # Combine text preserving separators (don't add spaces between close detections)
                                    text_parts = []
                                    for i, detection in enumerate(filtered_result):
                                        det_text = detection[1]
                                        if i > 0:
                                            # Check distance to previous detection
                                            prev_bbox = filtered_result[i-1][0]
                                            curr_bbox = detection[0]
                                            # Calculate horizontal distance
                                            prev_right = max([p[0] for p in prev_bbox])
                                            curr_left = min([p[0] for p in curr_bbox])
                                            distance = curr_left - prev_right
                                            # If detections are close (likely part of same date), don't add space
                                            if distance < 20:  # Close detections, likely same date
                                                text_parts.append(det_text)
                                            else:
                                                text_parts.append(' ' + det_text)
                                        else:
                                            text_parts.append(det_text)
                                    text = ''.join(text_parts)
                                    # Post-process: correct OCR errors (apostrophes, character confusion, etc.)
                                    text = self._correct_ocr_apostrophes(text)
                                    text = self._correct_ocr_errors(text)
                                    if text.strip():
                                        avg_confidence = sum([detection[2] for detection in filtered_result]) / len(filtered_result)
                                        all_texts.append({
                                            'engine': 'EasyOCR',
                                            'method': pipeline_name,
                                            'text': text.strip(),
                                            'confidence': avg_confidence
                                        })
                            except Exception as e:
                                print(f"Warning: EasyOCR failed with {pipeline_name}: {e}")
                        
                        # Try Tesseract
                        if self.tesseract_available:
                            try:
                                result = self.extract_text_tesseract(processed, '--psm 6')
                                if result and result['text'].strip():
                                    all_texts.append({
                                        'engine': 'Tesseract',
                                        'method': pipeline_name,
                                        'text': result['text'].strip(),
                                        'confidence': result['confidence']
                                    })
                            except Exception as e:
                                print(f"Warning: Tesseract failed with {pipeline_name}: {e}")
                    except Exception as e:
                        print(f"Warning: Pipeline {pipeline_name} failed: {e}")
            
            # Also try legacy preprocessing methods
            if isinstance(ocr_image_path, str):
                processed_images = self.preprocess_image_multiple(ocr_image_path)
            
            if processed_images is None or not isinstance(processed_images, dict):
                print("Warning: Image preprocessing failed, using original image")
                img = cv2.imread(ocr_image_path, cv2.IMREAD_GRAYSCALE) if img_array is None else cv2.cvtColor(img_array, cv2.COLOR_BGR2GRAY)
                processed_images = {'primary': img}
            
            # === Try EasyOCR with different preprocessing methods ===
            if self.reader is not None:
                methods = ['primary', 'otsu', 'adaptive_mean', 'date_optimized', 'photo_clahe']
                
                for method in methods:
                    if method in processed_images:
                        try:
                            result = self.reader.readtext(processed_images[method], detail=1, paragraph=False)
                            # Filter by confidence (minimum 0.2 for date detection, lower threshold to catch all parts)
                            # Also sort by position (left to right, top to bottom) to preserve order
                            filtered_result = [det for det in result if det[2] >= 0.2]
                            if filtered_result:
                                # Sort by position: top to bottom, then left to right
                                filtered_result.sort(key=lambda x: (x[0][0][1], x[0][0][0]))  # Sort by y, then x
                                # Combine text preserving separators (don't add spaces between close detections)
                                text_parts = []
                                for i, detection in enumerate(filtered_result):
                                    det_text = detection[1]
                                    if i > 0:
                                        # Check distance to previous detection
                                        prev_bbox = filtered_result[i-1][0]
                                        curr_bbox = detection[0]
                                        # Calculate horizontal distance
                                        prev_right = max([p[0] for p in prev_bbox])
                                        curr_left = min([p[0] for p in curr_bbox])
                                        distance = curr_left - prev_right
                                        # If detections are close (likely part of same date), don't add space
                                        if distance < 20:  # Close detections, likely same date
                                            text_parts.append(det_text)
                                        else:
                                            text_parts.append(' ' + det_text)
                                    else:
                                        text_parts.append(det_text)
                                text = ''.join(text_parts)
                                # Post-process: correct OCR errors (apostrophes, character confusion, etc.)
                                text = self._correct_ocr_apostrophes(text)
                                text = self._correct_ocr_errors(text)
                                if text.strip():
                                    avg_confidence = sum([detection[2] for detection in filtered_result]) / len(filtered_result)
                                    all_texts.append({
                                        'engine': 'EasyOCR',
                                        'method': method,
                                        'text': text.strip(),
                                        'confidence': avg_confidence
                                    })
                        except Exception as e:
                            print(f"Warning: EasyOCR failed with {method} method: {e}")
            
            # === Try Tesseract with different PSM modes ===
            if self.tesseract_available:
                tesseract_configs = [
                    ('--psm 6', 'PSM6-block'),
                    ('--psm 7', 'PSM7-line'),
                    ('--psm 11', 'PSM11-sparse'),
                    ('--psm 6 -c tessedit_char_whitelist=0123456789/-.:ABCDEFGHIJKLMNOPQRSTUVWXYZ ', 'PSM6-digits'),
                ]
                
                for config, config_name in tesseract_configs:
                    for method in ['primary', 'otsu', 'adaptive_mean']:
                        if method in processed_images:
                            try:
                                result = self.extract_text_tesseract(processed_images[method], config)
                                if result and result['text'].strip():
                                    all_texts.append({
                                        'engine': 'Tesseract',
                                        'method': f"{config_name}-{method}",
                                        'text': result['text'].strip(),
                                        'confidence': result['confidence']
                                    })
                            except Exception as e:
                                print(f"Warning: Tesseract {config_name} failed with {method}: {e}")
            
            # === Fallback: Try with original image if no results ===
            if not all_texts:
                if img_array is not None:
                    img = img_array
                else:
                    img = cv2.imread(ocr_image_path)
                
                if self.reader is not None and img is not None:
                    result = self.reader.readtext(img, detail=1, paragraph=False)
                    # Filter by confidence (minimum 0.2 for date detection, lower threshold to catch all parts)
                    # Also sort by position (left to right, top to bottom) to preserve order
                    filtered_result = [det for det in result if det[2] >= 0.2]
                    if filtered_result:
                        # Sort by position: top to bottom, then left to right
                        filtered_result.sort(key=lambda x: (x[0][0][1], x[0][0][0]))  # Sort by y, then x
                        # Combine text preserving separators (don't add spaces between close detections)
                        text_parts = []
                        for i, detection in enumerate(filtered_result):
                            det_text = detection[1]
                            if i > 0:
                                # Check distance to previous detection
                                prev_bbox = filtered_result[i-1][0]
                                curr_bbox = detection[0]
                                # Calculate horizontal distance
                                prev_right = max([p[0] for p in prev_bbox])
                                curr_left = min([p[0] for p in curr_bbox])
                                distance = curr_left - prev_right
                                # If detections are close (likely part of same date), don't add space
                                if distance < 20:  # Close detections, likely same date
                                    text_parts.append(det_text)
                                else:
                                    text_parts.append(' ' + det_text)
                            else:
                                text_parts.append(det_text)
                        text = ''.join(text_parts)
                        # Post-process: correct apostrophes in date patterns
                        text = self._correct_ocr_apostrophes(text)
                        if text.strip():
                            avg_confidence = sum([detection[2] for detection in filtered_result]) / len(filtered_result)
                    all_texts.append({
                        'engine': 'EasyOCR',
                        'method': 'original',
                        'text': text.strip(),
                        'confidence': avg_confidence
                    })
            
            # === Select the best result based on confidence ===
            if all_texts:
                best_result = max(all_texts, key=lambda x: x['confidence'])
                print(f"DEBUG: Best OCR result: {best_result['engine']}-{best_result['method']} (confidence: {best_result['confidence']:.2f})")
                # Return text and filter info
                return best_result['text'], {
                    'engine': best_result['engine'],
                    'method': best_result['method'],
                    'confidence': best_result['confidence'],
                    'all_results': all_texts  # Include all results for debugging
                }
            
            return "", {'engine': None, 'method': None, 'confidence': 0, 'all_results': []}
        finally:
            # Clean up temporary file if created
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except:
                    pass
    
    def extract_text(self, image_path, save_cropped_path=None, save_all_cropped_paths=None):
        """
        Extract text from image using YOLO to detect date region first,
        then OCR with multiple engines and preprocessing methods
        Processes ALL detected regions and combines their text
        
        Args:
            image_path: Path to the input image
            save_cropped_path: Optional path to save the most confident cropped image for debugging
            save_all_cropped_paths: Optional list of paths to save all detected regions for debugging
        
        Returns:
            tuple: (extracted_text, cropped_image_path, all_cropped_paths)
                   extracted_text is combined text from ALL detected regions
                   cropped_image_path is the most confident one
                   all_cropped_paths is a list of all saved cropped images
        """
        try:
            if self.reader is None and not self.tesseract_available:
                # Fallback: return mock data for testing
                return ("DLC: 25/12/2024", None, [])
            
            # Step 1: Use YOLO to detect and crop all date regions
            all_detections = self.detect_date_region(image_path)
            cropped_image_path = None
            all_cropped_paths = []
            all_extracted_texts = []
            
            # If YOLO successfully detected date regions, process ALL of them
            if all_detections is not None and len(all_detections) > 0:
                print(f"DEBUG: YOLO detected {len(all_detections)} regions, processing ALL regions for OCR")
                
                base, ext = os.path.splitext(image_path)
                all_extracted_texts = []
                best_text = ""
                best_confidence = 0
                best_region_idx = 0
                
                # Process each detected region with multiple pipelines
                for idx, detection in enumerate(all_detections):
                    cropped_img = detection['cropped']
                    confidence = detection['confidence']
                    
                    print(f"DEBUG: Processing region {idx+1}/{len(all_detections)} (confidence: {confidence:.2f})")
                    
                    # Extract text from this region using pipeline approach
                    region_text, filter_info = self.extract_text_from_single_image(cropped_img, use_pipelines=True)
                    
                    if region_text.strip():
                        all_extracted_texts.append({
                            'text': region_text.strip(),
                            'filter_info': filter_info,
                            'region_idx': idx,
                            'confidence': confidence
                        })
                        # Track the best result (we'll use this for the main cropped image)
                        # For now, use confidence as a simple metric
                        if confidence > best_confidence:
                            best_confidence = confidence
                            best_text = region_text.strip()
                            best_region_idx = idx
                        print(f"DEBUG: Region {idx+1} extracted text: {region_text.strip()[:100]}... (filter: {filter_info['method']})")
                    
                    # Save all cropped regions for debugging
                    if idx == 0:
                        # First region - save as main cropped image
                        if save_cropped_path:
                            cropped_image_path = save_cropped_path
                        else:
                            cropped_image_path = f"{base}_cropped{ext}"
                        cv2.imwrite(cropped_image_path, cropped_img)
                        all_cropped_paths.append(cropped_image_path)
                    else:
                        # Additional regions
                        if save_all_cropped_paths is not None and (idx - 1) < len(save_all_cropped_paths):
                            path = save_all_cropped_paths[idx - 1]
                        else:
                            path = f"{base}_cropped_{idx}{ext}"
                        cv2.imwrite(path, cropped_img)
                        all_cropped_paths.append(path)
                        print(f"DEBUG: Saved cropped region {idx+1} to {path} (confidence: {confidence:.2f})")
                
                # Combine all extracted texts from all regions
                if all_extracted_texts:
                    # Combine unique texts (remove duplicates)
                    unique_texts = []
                    seen = set()
                    for text_info in all_extracted_texts:
                        text = text_info['text'] if isinstance(text_info, dict) else text_info
                        text_lower = text.lower().strip()
                        if text_lower and text_lower not in seen:
                            seen.add(text_lower)
                            unique_texts.append(text)
                    
                    combined_text = ' '.join(unique_texts)
                    print(f"DEBUG: Combined text from {len(all_extracted_texts)} regions: {combined_text[:200]}...")
                    
                    # Use the best region's text as primary, but combine with others
                    if best_text:
                        # Prepend best text if not already included
                        if best_text.lower() not in combined_text.lower():
                            combined_text = f"{best_text} {combined_text}"
                    
                    # Get filter info from best result
                    best_filter_info = None
                    if all_extracted_texts and isinstance(all_extracted_texts[0], dict):
                        best_result = max(all_extracted_texts, key=lambda x: x.get('confidence', 0))
                        best_filter_info = best_result.get('filter_info', {})
                    
                    return (combined_text, cropped_image_path, all_cropped_paths, all_extracted_texts)
                else:
                    print("DEBUG: No text extracted from any region, using full image")
                    ocr_image_path = image_path
            else:
                print("DEBUG: YOLO detection failed or not available, using full image")
                ocr_image_path = image_path
            
            # Fallback: Process full image if no regions detected or no text extracted
            print("DEBUG: Processing full image as fallback")
            extracted_text, filter_info = self.extract_text_from_single_image(ocr_image_path, use_pipelines=True)
            # Store filter info for the fallback case
            all_extracted_texts = [{
                'text': extracted_text,
                'filter_info': filter_info,
                'region_idx': -1,
                'confidence': filter_info.get('confidence', 0)
            }]
            return (extracted_text, cropped_image_path, all_cropped_paths, all_extracted_texts)
        
        except Exception as e:
            print(f"Error in OCR extraction: {e}")
            import traceback
            traceback.print_exc()
            # Fallback: return mock data
            return ("DLC: 25/12/2024", None, [], [])
    
    def extract_date(self, text):
        """
        Extract date from OCR text using comprehensive regex patterns
        Integrates patterns from Colab notebook + production enhancements
        Returns the LATEST date found (most recent/future) for expiry dates
        """
        if not text:
            return None
        
        print(f"DEBUG: Extracting date from text: {text[:200]}...")
        
        # First, apply OCR error correction (fixes character confusion, compact formats, etc.)
        text = self._correct_ocr_errors(text)
        text = self._correct_ocr_apostrophes(text)
        
        # Clean text: normalize spaces around separators (dots, commas, apostrophes) in date patterns
        # This handles cases like "2021.01 . 16" -> "2021.01.16", "2021.01 , 16" -> "2021.01.16", "2021'02.04" -> "2021.02.04"
        text_cleaned = text
        # Convert apostrophes to dots in date patterns: "2021'02.04" -> "2021.02.04"
        # Pattern: 4 digits, apostrophe, 1-2 digits, dot, 1-2 digits (YYYY'MM.DD)
        text_cleaned = re.sub(r'(\d{4})[\'\`]\s*(\d{1,2})\s*\.\s*(\d{1,2})', r'\1.\2.\3', text_cleaned)
        # Pattern: 4 digits, dot, 1-2 digits, apostrophe, 1-2 digits (YYYY.MM'DD)
        text_cleaned = re.sub(r'(\d{4})\s*\.\s*(\d{1,2})[\'\`]\s*(\d{1,2})', r'\1.\2.\3', text_cleaned)
        # Pattern: 4 digits, apostrophe, 1-2 digits, apostrophe, 1-2 digits (YYYY'MM'DD)
        text_cleaned = re.sub(r'(\d{4})[\'\`]\s*(\d{1,2})[\'\`]\s*(\d{1,2})', r'\1.\2.\3', text_cleaned)
        # Pattern: 1-2 digits, apostrophe, 1-2 digits, dot, 2-4 digits (DD'MM.YYYY)
        text_cleaned = re.sub(r'(\d{1,2})[\'\`]\s*(\d{1,2})\s*\.\s*(\d{2,4})', r'\1.\2.\3', text_cleaned)
        # Pattern: 1-2 digits, dot, 1-2 digits, apostrophe, 2-4 digits (DD.MM'YYYY)
        text_cleaned = re.sub(r'(\d{1,2})\s*\.\s*(\d{1,2})[\'\`]\s*(\d{2,4})', r'\1.\2.\3', text_cleaned)
        # Remove spaces around dots in YYYY.MM.DD format: "2021.01 . 16" -> "2021.01.16"
        text_cleaned = re.sub(r'(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})', r'\1.\2.\3', text_cleaned)
        # Convert commas to dots in YYYY.MM,DD format: "2021.01 , 16" -> "2021.01.16"
        text_cleaned = re.sub(r'(\d{4})\s*\.\s*(\d{1,2})\s*,\s*(\d{1,2})', r'\1.\2.\3', text_cleaned)
        # Remove spaces around dots in DD.MM.YYYY format: "16 . 01 . 2021" -> "16.01.2021"
        text_cleaned = re.sub(r'(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{2,4})', r'\1.\2.\3', text_cleaned)
        # Convert commas to dots in DD.MM,YYYY format: "16 . 01 , 2021" -> "16.01.2021"
        text_cleaned = re.sub(r'(\d{1,2})\s*\.\s*(\d{1,2})\s*,\s*(\d{2,4})', r'\1.\2.\3', text_cleaned)
        
        print(f"DEBUG: Cleaned text: {text_cleaned[:200]}...")
        
        # Normalize text for better matching
        text_normalized = text_cleaned.upper()
        
        # Extract manufacturing date first for validation
        mfg_date_extracted = None
        mfg_patterns = [
            r'mfg\s+date\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})',
            r'mfo\s+date\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})',
            r'mfg[\s./-]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})',
            r'manufacturing\s+date\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})',
            r'manuf\.?\s+date\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})',
        ]
        for pattern in mfg_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
                    if year < 100:
                        year += 2000 if year < 50 else 1900
                    if 1 <= month <= 12 and 1 <= day <= 31 and 2000 <= year <= 2100:
                        try:
                            mfg_date_extracted = date(year, month, day)
                            print(f"DEBUG: Manufacturing date reference found: {mfg_date_extracted}")
                            break
                        except ValueError:
                            pass
                except (ValueError, IndexError):
                    pass
        
        # Comprehensive Expiry date patterns (HIGH PRIORITY)
        # Integrates patterns from Colab notebook + production enhancements
        expiry_patterns = [
            # === Year + Month Name patterns (HIGHEST PRIORITY for 4-digit years) ===
            # 2019 JAN, 2025 JANUARY (year comes first)
            (r'(\d{4})[\s\-\/]+'
             r'(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUN(?:E)?|JUL(?:Y)?|AUG(?:UST)?|SEP(?:TEMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)'
             r'\b', 'year_month_name'),
            
            # === BBE (Best Before End) patterns with apostrophe ===
            # BBE 12'27 (MM'YY format - common on UK/EU packaging)
            # BUT: Skip if it looks like a time (preceded by colon or followed by colon)
            (r'BBE[\s:]+(\d{1,2})[\'\`](\d{2})(?![:\d])', 'bbe_apostrophe'),  # Negative lookahead for time
            (r'BEST\s+BEFORE\s+END[\s:]+(\d{1,2})[\'\`](\d{2})(?![:\d])', 'bbe_full_apostrophe'),
            (r'BB[\s:]+(\d{1,2})[\'\`](\d{2})(?![:\d])', 'bb_apostrophe'),
            
            # BBE with month names: BBE JAN 2019, BBE JANUARY 2027
            (r'BBE[\s:]+' # Require space/colon after BBE
             r'(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUN(?:E)?|JUL(?:Y)?|AUG(?:UST)?|SEP(?:TEMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)'
             r'[\s\-\/]+(\d{2,4})', 'bbe_month_year'),  # Standard separators only
            
            # === Keyword-based patterns (HIGHEST PRIORITY) ===
            # English keywords with dates
            (r'(?:EXP(?:IRY)?|BEST BEFORE|USE BY|VALID UNTIL)[\s:]*(\d{1,2}[\s./-]+\d{1,2}[\s./-]+\d{2,4})', 'keyword_full'),
            (r'expiry\s+date\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'expiry'),
            (r'exp\s+date\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'exp_date'),
            (r'exp\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'exp_short'),
            (r'best\s+before\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'best_before'),
            (r'best\s+by\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'best_by'),
            (r'use\s+by\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'use_by'),
            (r'use\s+before\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'use_before'),
            (r'sell\s+by\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'sell_by'),
            (r'valid\s+until\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'valid_until'),
            
            # French keywords
            (r'(?:PÉREMPTION|DATE LIMITE)[\s:]*(\d{1,2}[\s./-]+\d{1,2}[\s./-]+\d{2,4})', 'french_keyword'),
            (r'DLC\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'dlc'),
            (r'date\s+limite\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'date_limite'),
            (r'date\s+de\s+p[ée]remption\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'date_peremption'),
            (r'[àa]\s+consommer\s+avant\s*[:\s]+(\d{1,2})[\s./-]+(\d{1,2})[\s./-]+(\d{2,4})', 'consommer_avant'),
            
            # === Month name patterns (from Colab) ===
            # EXP + Month name + Year
            (r'(?:EXP(?:IRY)?|BEST BEFORE|USE BY)[\s:]*'
             r'(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUN(?:E)?|JUL(?:Y)?|AUG(?:UST)?|SEP(?:TEMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)'
             r'[\s\-\/]*(\d{2,4})', 'exp_month_year'),
            
            # Day + Month name + Year (from Colab) - with flexible spacing
            (r'(\d{1,2})[\s\-\/]+'
             r'(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUN(?:E)?|JUL(?:Y)?|AUG(?:UST)?|SEP(?:TEMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)'
             r'[\s\-\/,]*(\d{2,4})', 'day_month_year'),
            
            # Day + Month name + Year with OCR errors and flexible spacing (e.g., "08 Au6  26")
            # This pattern handles month names with OCR errors (numbers instead of letters)
            # Case-insensitive, allows mixed case like "Au6"
            (r'(\d{1,2})\s+'
             r'([A-Za-z][A-Za-z0-9]{1,6})\s+'
             r'(\d{2,4})', 'day_month_year_ocr'),
            
            # Day + Month name + Year with very flexible spacing (multiple spaces allowed)
            (r'(\d{1,2})\s+'
             r'(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUN(?:E)?|JUL(?:Y)?|AUG(?:UST)?|SEP(?:TEMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)'
             r'\s+(\d{2,4})', 'day_month_year_spaces'),
            
            # Month name + Year (flexible separators)
            (r'(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUN(?:E)?|JUL(?:Y)?|AUG(?:UST)?|SEP(?:TEMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)'
             r'[\s\-\/,\.]*(\d{2,4})', 'month_year'),
            
            # Month name with optional separators (more flexible)
            (r'\b(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUN(?:E)?|JUL(?:Y)?|AUG(?:UST)?|SEP(?:TEMBER)?|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)'
             r'[\s\-\/,\.\'\`]*(\d{2,4})\b', 'month_year_flexible'),
            
            # Month name with OCR errors + Year (e.g., "Au6 26", "Ju1 25")
            # Case-insensitive, allows mixed case
            (r'\b([A-Za-z][A-Za-z0-9]{1,6})\s+(\d{2,4})\b', 'month_year_ocr'),
            
            # === Compact formats (from Colab) ===
            (r'(?:EXP|BB|UB)[\s:]*(\d{2})(\d{2})(\d{4})', 'compact_8digit'),
            (r'(?:EXP|BB|UB)[\s:]*(\d{2})(\d{2})(\d{2})', 'compact_6digit'),
            (r'\b(\d{2})(\d{2})(\d{4})\b', 'generic_8digit'),
            
            # === Standard formats ===
            # YYYY.MM.DD format (year first with dots) - e.g., "2022.01.19"
            (r'\b(\d{4})\.(\d{1,2})\.(\d{1,2})\b', 'year_first_dotted'),
            
            # DD.MM.YYYY (European, dotted)
            (r'\b(\d{1,2})\.(\d{1,2})\.(\d{2,4})\b', 'dotted'),
            
            # DD.MMYYYY (missing separator between month and year) - e.g., "11.072021"
            (r'\b(\d{1,2})\.(\d{2})(\d{4})\b', 'dotted_no_sep'),
            
            # YYYYMM.DD (missing separator between year and month) - e.g., "202202.19" -> 2022-02-19
            (r'\b(\d{4})(\d{2})\.(\d{1,2})\b', 'yyyymm_dot_dd'),
            
            # YYYYMM/DD or YYYYMM-DD (missing separator between year and month) - e.g., "202202/19"
            (r'\b(\d{4})(\d{2})[/-](\d{1,2})\b', 'yyyymm_sep_dd'),
            
            # DDMM.YYYY (missing separator between day and month) - e.g., "1902.2022"
            (r'\b(\d{2})(\d{2})\.(\d{4})\b', 'ddmm_dot_yyyy'),
            
            # DDMMYYYY (no separators, 8 digits) - e.g., "11072021"
            (r'\b(\d{2})(\d{2})(\d{4})\b', 'compact_no_sep'),
            
            # Stamped/Embossed
            (r'EXP[:\s]*(\d{1,2})[\s./-]*(\d{1,2})[\s./-]*(\d{2,4})', 'exp_stamped'),
            
            # === Standard date formats (HIGH PRIORITY - must be before MM/YYYY to avoid false matches) ===
            # DD/MM/YYYY or DD-MM-YYYY format (European format with slashes/dashes)
            (r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b', 'dd_mm_yyyy_slash'),
            
            # === Month/Year only formats (LOWER PRIORITY - only if no full date found) ===
            # MM.YYYY format (month and year only) - e.g., "02.2023"
            (r'\b(\d{1,2})\.(\d{4})\b', 'numeric_month_year'),
            # MM/YYYY format (month and year only) - e.g., "02/2023"
            (r'\b(\d{1,2})[/-](\d{4})\b', 'numeric_month_year_slash'),
            # MM YYYY format (month and year with space) - e.g., "02 2023"
            (r'\b(\d{1,2})\s+(\d{4})\b', 'numeric_month_year_space'),
            
            # === Generic apostrophe formats ===
            # MM'YY or MM'YYYY (without BBE keyword)
            (r'\b(\d{1,2})[\'\`](\d{2,4})\b', 'apostrophe_month_year'),
        ]
        
        # Manufacturing date patterns (LOW PRIORITY) - these should be excluded or used as fallback
        manufacturing_patterns = [
            # Mfg Date (Manufacturing Date)
            (r'mfg\s+date\s*:\s*(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'mfg'),
            (r'mfo\s+date\s*:\s*(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'mfo'),
            (r'mfo[:\s]+date[:\s]+(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'mfo'),
            (r'manufacturing\s+date\s*:\s*(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'manufacturing'),
            (r'manufacturing[:\s]+date[:\s]+(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'manufacturing'),
            (r'manuf[:\s]+date[:\s]+(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'manuf'),
            (r'prod[:\s]+date[:\s]+(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'prod'),
            (r'pack[:\s]+date[:\s]+(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', 'pack'),
        ]
        
        # Generic date patterns (MEDIUM PRIORITY) - only if no expiry date found
        generic_patterns = [
            # YYYY.MM.DD format (year first with dots) - HIGH PRIORITY - e.g., "2022.01.19"
            r'\b(\d{4})\.(\d{1,2})\.(\d{1,2})\b',
            # YYYYMM.DD format (missing separator between year and month) - e.g., "202202.19"
            r'\b(\d{4})(\d{2})\.(\d{1,2})\b',
            # YYYYMM/DD or YYYYMM-DD format - e.g., "202202/19", "202202-19"
            r'\b(\d{4})(\d{2})[/-](\d{1,2})\b',
            # YYYYMM DD format (space separator) - e.g., "202202 19"
            r'\b(\d{4})(\d{2})\s+(\d{1,2})\b',
            # DD.MMYYYY format (missing separator between month and year) - e.g., "19.022022"
            r'\b(\d{1,2})\.(\d{2})(\d{4})\b',
            # DDMM.YYYY format (missing separator between day and month) - e.g., "1902.2022"
            r'\b(\d{2})(\d{2})\.(\d{4})\b',
            # Compact malformed dates (OCR errors) - HIGH PRIORITY - e.g., "7202108,14" -> "2021.08.14"
            # Pattern: 7 or 2, followed by 5-7 digits, comma/dot, 1-2 digits
            r'\b([27])(\d{5,7})[,\.](\d{1,2})\b',
            # Pattern: 7 or 2, followed by 6 digits (YYYYMM), comma/dot, 2 digits (DD)
            r'\b([27])(\d{6})[,\.](\d{2})\b',
            # YYYY'MM.DD format (with apostrophe OCR error) - HIGH PRIORITY - e.g., "2021'02.04"
            r'\b(\d{4})[\'\`](\d{1,2})\.(\d{1,2})\b',
            # YYYY.MM'DD format (with apostrophe OCR error) - HIGH PRIORITY - e.g., "2021.02'04"
            r'\b(\d{4})\.(\d{1,2})[\'\`](\d{1,2})\b',
            # YYYY'MM'DD format (with apostrophes OCR error) - HIGH PRIORITY - e.g., "2021'02'04"
            r'\b(\d{4})[\'\`](\d{1,2})[\'\`](\d{1,2})\b',
            # YYYY.MM . DD format (with spaces around separators) - HIGH PRIORITY - e.g., "2021.01 . 16"
            r'\b(\d{4})\.(\d{1,2})\s*\.\s*(\d{1,2})\b',
            # YYYY'MM . DD format (with apostrophe and spaces) - HIGH PRIORITY - e.g., "2021'02 . 04"
            r'\b(\d{4})[\'\`](\d{1,2})\s*\.\s*(\d{1,2})\b',
            # YYYY.MM,DD format (with comma) - HIGH PRIORITY - e.g., "2021.01,16"
            r'\b(\d{4})\.(\d{1,2}),(\d{1,2})\b',
            # YYYY.MM , DD format (with comma and spaces) - HIGH PRIORITY - e.g., "2021.01 , 16"
            r'\b(\d{4})\.(\d{1,2})\s*,\s*(\d{1,2})\b',
            # YYYY . MM . DD format (with spaces everywhere) - HIGH PRIORITY - e.g., "2021 . 01 . 16"
            r'\b(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})\b',
            # YYYY , MM , DD format (with commas and spaces) - HIGH PRIORITY - e.g., "2021 , 01 , 16"
            r'\b(\d{4})\s*,\s*(\d{1,2})\s*,\s*(\d{1,2})\b',
            # YYYY/MM/DD format (4-digit year first) - HIGH PRIORITY
            r'\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b',  # 2021/02/02, 2024/02/02
            # YYYY MM.DD format (year first with space and dot) - HIGH PRIORITY - e.g., "2021 08.03"
            r'\b(\d{4})\s+(\d{1,2})\.(\d{1,2})\b',
            # YYYY MM DD format (year first with spaces) - HIGH PRIORITY - e.g., "2021 08 03"
            r'\b(\d{4})\s+(\d{1,2})\s+(\d{1,2})\b',
            # YYYY MM-DD format (year first with space and dash) - HIGH PRIORITY - e.g., "2021 08-03"
            r'\b(\d{4})\s+(\d{1,2})[-/](\d{1,2})\b',
            # DD.MMYYYY format (missing separator) - e.g., "11.072021"
            r'\b(\d{1,2})\.(\d{2})(\d{4})\b',
            # DDMMYYYY format (no separators, 8 digits) - e.g., "11072021"
            r'\b(\d{2})(\d{2})(\d{4})\b',
            # Standard formats
            r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b',
            r'\b(\d{1,2})\.(\d{1,2})\.(\d{2,4})\b',
            # Dates with zero-dot-digit in month (OCR error) - e.g., "28.0.7.2021" -> "28.07.2021"
            # Pattern: DD.0.M.YYYY where M is single digit (1-9)
            r'\b(\d{1,2})\.0\.([1-9])\.(\d{4})\b',
            # Dates with missing leading digit (OCR error) - e.g., "5.09.2024" -> "15.09.2024"
            # Pattern: single digit, dot, 1-2 digits (month), dot, 4 digits (year)
            r'\b(\d)\.(\d{1,2})\.(\d{4})\b',
            # DD'MM.YYYY format (with apostrophe OCR error) - e.g., "16'02.2021"
            r'\b(\d{1,2})[\'\`](\d{1,2})\.(\d{2,4})\b',
            # DD.MM'YYYY format (with apostrophe OCR error) - e.g., "16.02'2021"
            r'\b(\d{1,2})\.(\d{1,2})[\'\`](\d{2,4})\b',
            # DD'MM'YYYY format (with apostrophes OCR error) - e.g., "16'02'2021"
            r'\b(\d{1,2})[\'\`](\d{1,2})[\'\`](\d{2,4})\b',
            # DD.MM . YYYY format (with spaces around separators)
            r'\b(\d{1,2})\.(\d{1,2})\s*\.\s*(\d{2,4})\b',
            # DD'MM . YYYY format (with apostrophe and spaces) - e.g., "16'02 . 2021"
            r'\b(\d{1,2})[\'\`](\d{1,2})\s*\.\s*(\d{2,4})\b',
            # DD.MM,YYYY format (with comma)
            r'\b(\d{1,2})\.(\d{1,2}),(\d{2,4})\b',
            # DD.MM , YYYY format (with comma and spaces)
            r'\b(\d{1,2})\.(\d{1,2})\s*,\s*(\d{2,4})\b',
            # DD . MM . YYYY format (with spaces everywhere)
            r'\b(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*(\d{2,4})\b',
            r'\b(\d{1,2})\s+(\d{1,2})\s+(\d{2,4})\b',  # Flexible spacing
            r'\b(\d{1,2})[\'\`](\d{2,4})\b',  # MM'YY or MM'YYYY
            # MM.YYYY format (month and year only) - LOW PRIORITY (only if no 3-group pattern matches) - e.g., "02.2023"
            # Note: These patterns are checked AFTER 3-group patterns to avoid false matches like "9.2024" in "15.9.2024"
            r'\b(\d{1,2})\.(\d{4})\b',
            # MM/YYYY format (month and year only) - LOW PRIORITY - e.g., "02/2023"
            r'\b(\d{1,2})[/-](\d{4})\b',
            # MM YYYY format (month and year with space) - LOW PRIORITY - e.g., "02 2023"
            r'\b(\d{1,2})\s+(\d{4})\b',
            # Day + Month name (with OCR errors) + Year with flexible spacing
            # Case-insensitive, allows mixed case
            r'(\d{1,2})\s+([A-Za-z][A-Za-z0-9]{1,6})\s+(\d{2,4})',  # "08 Au6  26"
        ]
        
        expiry_dates = []  # High priority - expiry dates
        manufacturing_dates = []  # Low priority - manufacturing dates (to exclude)
        generic_dates = []  # Medium priority - generic dates
        
        def parse_month_name(month_str):
            """Convert month name to month number, handling OCR errors"""
            if not month_str:
                return None
            
            month_str_upper = month_str.upper().strip()
            
            # Standard month map
            month_map = {
                'JAN': 1, 'JANUARY': 1,
                'FEB': 2, 'FEBRUARY': 2,
                'MAR': 3, 'MARCH': 3,
                'APR': 4, 'APRIL': 4,
                'MAY': 5,
                'JUN': 6, 'JUNE': 6,
                'JUL': 7, 'JULY': 7,
                'AUG': 8, 'AUGUST': 8,
                'SEP': 9, 'SEPTEMBER': 9,
                'OCT': 10, 'OCTOBER': 10,
                'NOV': 11, 'NOVEMBER': 11,
                'DEC': 12, 'DECEMBER': 12
            }
            
            # Direct match
            if month_str_upper in month_map:
                return month_map[month_str_upper]
            
            # Handle OCR errors - common character substitutions
            # Replace common OCR mistakes: 6->G, 0->O, 1->I, 5->S, etc.
            ocr_corrections = {
                '6': 'G', '0': 'O', '1': 'I', '5': 'S',
                '8': 'B', '3': 'E', '4': 'A'
            }
            
            # Try correcting OCR errors
            corrected = month_str_upper
            for wrong, correct in ocr_corrections.items():
                corrected = corrected.replace(wrong, correct)
            
            if corrected in month_map:
                print(f"DEBUG: Corrected OCR error '{month_str_upper}' -> '{corrected}'")
                return month_map[corrected]
            
            # Try fuzzy matching for common OCR errors in month names
            # Au6 -> Aug, Ju1 -> Jul, etc.
            fuzzy_patterns = {
                r'^AU[0-9]$': 8,  # Au6, Au0, etc. -> August
                r'^JU[0-9]$': 7,  # Ju1, Ju6, etc. -> July
                r'^FE[0-9]$': 2,  # Fe6, etc. -> February
                r'^MA[0-9]$': 5,  # Ma5, etc. -> May
                r'^AP[0-9]$': 4,  # Ap6, etc. -> April
                r'^OC[0-9]$': 10, # Oc0, etc. -> October
                r'^NO[0-9]$': 11, # No1, etc. -> November
                r'^DE[0-9]$': 12, # De0, etc. -> December
                r'^SE[0-9]$': 9,  # Se6, etc. -> September
                r'^JA[0-9]$': 1,  # Ja0, etc. -> January
                r'^MR[0-9]$': 3,  # Mr0, etc. -> March
            }
            
            for pattern, month_num in fuzzy_patterns.items():
                if re.match(pattern, month_str_upper):
                    print(f"DEBUG: Fuzzy matched '{month_str_upper}' -> month {month_num}")
                    return month_num
            
            # Try partial matches (first 3 letters)
            if len(month_str_upper) >= 3:
                prefix = month_str_upper[:3]
                # Try with OCR corrections on prefix
                corrected_prefix = prefix
                for wrong, correct in ocr_corrections.items():
                    corrected_prefix = corrected_prefix.replace(wrong, correct)
                
                if corrected_prefix in month_map:
                    print(f"DEBUG: Partial match '{month_str_upper}' -> '{corrected_prefix}'")
                    return month_map[corrected_prefix]
            
            return None
        
        def parse_date_from_groups(groups, pattern_type=''):
            """Helper function to parse date from regex groups"""
            try:
                # Handle YEAR + MONTH NAME format (2019 JAN)
                if pattern_type == 'year_month_name':
                    # Format: 2019 JAN (year comes first)
                    if len(groups) >= 2:
                        year = int(groups[0])
                        month = parse_month_name(groups[1])
                        
                        if month is None:
                            return None
                        
                        try:
                            # Use last day of month for BBE-style dates
                            _, last_day = monthrange(year, month)
                            return date(year, month, last_day)
                        except ValueError:
                            return None
                
                # Handle DD/MM/YYYY or DD-MM-YYYY format (European format with slashes/dashes)
                elif pattern_type == 'dd_mm_yyyy_slash':
                    # Format: DD/MM/YYYY or DD-MM-YYYY (e.g., "19/12/2021" = 19 December 2021)
                    if len(groups) >= 3:
                        day = int(groups[0])
                        month = int(groups[1])
                        year = int(groups[2])
                        
                        # Handle 2-digit years
                        if year < 100:
                            if year < 50:
                                year += 2000
                            else:
                                year += 1900
                        
                        # Validate day and month
                        if not (1 <= day <= 31) or not (1 <= month <= 12):
                            return None
                        
                        try:
                            parsed_date = date(year, month, day)
                            # Check if date is reasonable
                            today = date.today()
                            if parsed_date >= today - timedelta(days=365*10) and parsed_date <= today + timedelta(days=365*5):
                                return parsed_date
                        except ValueError:
                            return None
                    return None
                
                # Handle YYYY.MM.DD format (year first with dots) - e.g., "2022.01.19"
                elif pattern_type == 'year_first_dotted':
                    # Format: YYYY.MM.DD (e.g., "2022.01.19" = 19 January 2022)
                    if len(groups) >= 3:
                        year = int(groups[0])
                        month = int(groups[1])
                        day = int(groups[2])
                        
                        # Validate month
                        if not (1 <= month <= 12):
                            return None
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle BBE apostrophe format (MM'YY)
                elif pattern_type in ['bbe_apostrophe', 'bb_apostrophe', 'bbe_full_apostrophe']:
                    # Format: BBE 12'27 (December 2027)
                    if len(groups) >= 2:
                        month = int(groups[0])
                        year = int(groups[1])
                        day = 1  # Default to first day of month (end of month implied)
                        
                        # Handle 2-digit year
                        if year < 100:
                            year += 2000 if year < 50 else 1900
                        
                        # Validate month
                        if not (1 <= month <= 12):
                            return None
                        
                        try:
                            # For BBE, use last day of month
                            _, last_day = monthrange(year, month)
                            return date(year, month, last_day)
                        except ValueError:
                            return None
                
                # Handle BBE with month name (BBE JAN 27)
                elif pattern_type == 'bbe_month_year':
                    # Format: BBE JANUARY 2027
                    if len(groups) >= 2:
                        month = parse_month_name(groups[0])
                        year = int(groups[1])
                        
                        if month is None:
                            return None
                        
                        # Handle 2-digit year
                        if year < 100:
                            year += 2000 if year < 50 else 1900
                        
                        try:
                            # For BBE, use last day of month
                            _, last_day = monthrange(year, month)
                            return date(year, month, last_day)
                        except ValueError:
                            return None
                
                # Handle generic apostrophe format (MM'YY without BBE)
                elif pattern_type == 'apostrophe_month_year':
                    # Format: 12'27 (December 2027)
                    if len(groups) >= 2:
                        month = int(groups[0])
                        year = int(groups[1])
                        day = 1  # Default to first day
                        
                        # Handle 2-digit year
                        if year < 100:
                            year += 2000 if year < 50 else 1900
                        
                        # Validate month
                        if not (1 <= month <= 12):
                            return None
                        
                        try:
                            # Use last day of month for apostrophe format
                            _, last_day = monthrange(year, month)
                            return date(year, month, last_day)
                        except ValueError:
                            return None
                
                # Handle month name patterns (from Colab notebook)
                elif pattern_type in ['exp_month_year', 'month_year', 'month_year_flexible']:
                    # Format: Month Year (e.g., "JAN 2026", "jan 26", "January.2026")
                    if len(groups) >= 2:
                        month = parse_month_name(groups[0])
                        year = int(groups[1])
                        day = 1  # Default to first day of month
                        
                        if month is None:
                            return None
                        
                        # Handle 2-digit years
                        if year < 100:
                            year += 2000 if year < 50 else 1900
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle month name with OCR errors + year
                elif pattern_type == 'month_year_ocr':
                    # Format: "Au6 26", "Ju1 25" - month with OCR errors, year
                    if len(groups) >= 2:
                        month_str = groups[0].strip()
                        year = int(groups[1])
                        
                        # Parse month name with OCR error handling
                        month = parse_month_name(month_str)
                        
                        if month is None:
                            return None
                        
                        # Handle 2-digit years
                        if year < 100:
                            year += 2000 if year < 50 else 1900
                        
                        try:
                            # Use last day of month for month-year only formats
                            _, last_day = monthrange(year, month)
                            return date(year, month, last_day)
                        except ValueError:
                            return None
                
                # Handle numeric month/year only formats (MM.YYYY, MM/YYYY, MM YYYY)
                elif pattern_type in ['numeric_month_year', 'numeric_month_year_slash', 'numeric_month_year_space']:
                    # Format: MM.YYYY, MM/YYYY, or MM YYYY (e.g., "02.2023", "02/2023", "02 2023")
                    if len(groups) >= 2:
                        first_group_str = str(groups[0])
                        # Reject if month starts with 0 and is followed by a dot (e.g., "0.7" is invalid)
                        # This prevents "0.7.2021" from being interpreted as MM.YYYY
                        if first_group_str.startswith('0') and len(first_group_str) == 1:
                            # Single "0" is not a valid month
                            return None
                        
                        month = int(groups[0])
                        year = int(groups[1])
                        
                        # Validate month (must be 1-12, not 0)
                        if month == 0 or not (1 <= month <= 12):
                            return None
                        
                        # Validate year (should be 4 digits for these patterns)
                        if year < 1000:
                            # If 2-digit year, convert to 4-digit
                            year += 2000 if year < 50 else 1900
                        
                        try:
                            # Use last day of month for expiry dates (common practice: product expires at end of month)
                            _, last_day = monthrange(year, month)
                            return date(year, month, last_day)
                        except ValueError:
                            return None
                
                elif pattern_type in ['day_month_year', 'day_month_year_spaces']:
                    # Format: Day Month Year (e.g., "12 JAN 2026" or "08 Au6  26")
                    if len(groups) >= 3:
                        day = int(groups[0])
                        month = parse_month_name(groups[1])
                        year = int(groups[2])
                        
                        if month is None:
                            return None
                        
                        # Handle 2-digit years
                        if year < 100:
                            year += 2000 if year < 50 else 1900
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle day + month (with OCR errors) + year format
                elif pattern_type == 'day_month_year_ocr':
                    # Format: "08 Au6  26" - day, month with OCR errors, year
                    if len(groups) >= 3:
                        day = int(groups[0])
                        month_str = groups[1].strip()
                        year = int(groups[2])
                        
                        # Parse month name with OCR error handling
                        month = parse_month_name(month_str)
                        
                        if month is None:
                            return None
                        
                        # Handle 2-digit years
                        if year < 100:
                            year += 2000 if year < 50 else 1900
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle DD.MMYYYY format (missing separator) - e.g., "11.072021"
                elif pattern_type == 'dotted_no_sep':
                    # Format: DD.MMYYYY (e.g., "11.072021" = 11 July 2021)
                    if len(groups) >= 3:
                        day = int(groups[0])
                        month = int(groups[1])
                        year = int(groups[2])
                        
                        # Validate month
                        if not (1 <= month <= 12):
                            return None
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle YYYYMM.DD format (missing separator between year and month)
                # e.g., "202202.19" -> year=2022, month=02, day=19
                elif pattern_type in ['yyyymm_dot_dd', 'yyyymm_sep_dd']:
                    if len(groups) >= 3:
                        year = int(groups[0])
                        month = int(groups[1])
                        day = int(groups[2])
                        
                        if not (1 <= month <= 12):
                            return None
                        if not (1 <= day <= 31):
                            return None
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle DDMM.YYYY format (missing separator between day and month)
                # e.g., "1902.2022" -> day=19, month=02, year=2022
                elif pattern_type == 'ddmm_dot_yyyy':
                    if len(groups) >= 3:
                        day = int(groups[0])
                        month = int(groups[1])
                        year = int(groups[2])
                        
                        if not (1 <= month <= 12):
                            return None
                        if not (1 <= day <= 31):
                            return None
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle DDMMYYYY format (no separators) - e.g., "11072021"
                elif pattern_type == 'compact_no_sep':
                    # Format: DDMMYYYY (e.g., "11072021" = 11 July 2021)
                    if len(groups) >= 3:
                        day = int(groups[0])
                        month = int(groups[1])
                        year = int(groups[2])
                        
                        # Validate month and day ranges
                        if not (1 <= month <= 12):
                            return None
                        if not (1 <= day <= 31):
                            return None
                        
                        try:
                            return date(year, month, day)
                        except ValueError:
                            return None
                
                # Handle numeric date patterns (generic patterns)
                # ALWAYS check 3-group patterns FIRST (complete dates) before 2-group patterns (MM.YYYY)
                # This prevents "01.2021" from being matched in "2021.01.08"
                if len(groups) >= 3:
                    # Check if second group is a month name (string) or a number
                    # This handles patterns like "08 Au6  26" where groups[1] is a month name
                    try:
                        # Try to parse as integer (numeric month)
                        month_num = int(groups[1])
                        is_month_name = False
                    except (ValueError, TypeError):
                        # It's a string, likely a month name (possibly with OCR errors)
                        is_month_name = True
                    
                    if is_month_name:
                        # Format: Day MonthName Year (e.g., "08 Au6  26")
                        day = int(groups[0])
                        month_str = str(groups[1]).strip()
                        year = int(groups[2])
                        
                        # Parse month name with OCR error handling
                        month = parse_month_name(month_str)
                        if month is None:
                            return None
                    else:
                        # Check if this is DD.MMYYYY format (e.g., "11.072021")
                        # Pattern: first group is 1-2 digits, second is exactly 2 digits, third is exactly 4 digits
                        first_group_str = str(groups[0])
                        second_group_str = str(groups[1])
                        third_group_str = str(groups[2])
                        
                        # Check for compact malformed dates (OCR errors) like "7202108,14"
                        # Pattern: first group is 7 or 2, second is 5-7 digits, third is 1-2 digits
                        if first_group_str in ['7', '2'] and len(second_group_str) >= 5 and len(third_group_str) <= 2:
                            # Try to reconstruct: 7202108,14 -> 2021.08.14
                            first_digit = int(first_group_str)
                            middle = second_group_str
                            day = int(third_group_str)
                            
                            # If first digit is 7, likely should be 2 (common OCR error: 7->2)
                            # The pattern "7202108" should be interpreted as "2021.08" (year.month)
                            if first_digit == 7:
                                # Remove the erroneous "7" and try to parse middle as YYYYMM
                                if len(middle) == 6:
                                    # Try: 202108 -> 2021.08
                                    year_candidate = int(middle[:4])
                                    month_candidate = int(middle[4:6])
                                    if 2000 <= year_candidate <= 2099 and 1 <= month_candidate <= 12:
                                        year = year_candidate
                                        month = month_candidate
                                        print(f"DEBUG: Parsing compact malformed date: {first_digit}{middle},{day} -> {year}.{month}.{day} (corrected 7->2)")
                                    else:
                                        # Can't parse, skip
                                        return None
                                elif len(middle) == 5:
                                    # Try: 02108 -> 2021.08 (assuming missing first 2)
                                    year = 2000 + int(middle[:2])
                                    month = int(middle[2:4])
                                    day_from_middle = int(middle[4:5])
                                    # Use day from third group, not from middle
                                    print(f"DEBUG: Parsing compact malformed date: {first_digit}{middle},{day} -> {year}.{month}.{day}")
                                else:
                                    # Can't parse, skip
                                    return None
                            else:
                                # First digit is 2, might be correct but missing separator
                                if len(middle) == 6:
                                    year_candidate = int(middle[:4])
                                    month_candidate = int(middle[4:6])
                                    if 2000 <= year_candidate <= 2099 and 1 <= month_candidate <= 12:
                                        year = year_candidate
                                        month = month_candidate
                                        print(f"DEBUG: Parsing compact date: {first_digit}{middle},{day} -> {year}.{month}.{day}")
                                    else:
                                        return None
                                else:
                                    return None
                            
                            # Validate and create date
                            if 2000 <= year <= 2099 and 1 <= month <= 12 and 1 <= day <= 31:
                                try:
                                    return date(year, month, day)
                                except ValueError:
                                    return None
                            return None
                        elif (len(first_group_str) <= 2 and len(second_group_str) == 2 and len(third_group_str) == 4):
                            # Could be DD.MMYYYY or DDMMYYYY format
                            day = int(groups[0])
                            month = int(groups[1])
                            year = int(groups[2])
                            print(f"DEBUG: Parsing as DD.MMYYYY or DDMMYYYY format: {day}.{month}{year}")
                        elif (len(first_group_str) <= 2 and len(second_group_str) == 1 and 
                              second_group_str.isdigit() and int(second_group_str) >= 1 and int(second_group_str) <= 9 and
                              len(third_group_str) == 4):
                            # Pattern: DD.0.M.YYYY (e.g., "28.0.7.2021") where second_group is the month digit (1-9)
                            # The "0" is not captured, so groups are: [day, month_digit, year]
                            # We need to reconstruct: day.0.month_digit.year -> day.0month_digit.year
                            day = int(groups[0])
                            month = int('0' + second_group_str)  # "0" + "7" = "07" = 7
                            year = int(groups[2])
                            print(f"DEBUG: Parsing as DD.0.M.YYYY format (corrected): {day}.0.{second_group_str}.{year} -> {day}.{month}.{year}")
                        elif len(first_group_str) == 4 and int(first_group_str) >= 2000:
                            # YYYY-MM-DD, YYYY MM.DD, YYYY MM DD, YYYY MM-DD format (e.g., 2021/02/02, 2021 08.03)
                            year = int(groups[0])
                            month = int(groups[1])
                            day = int(groups[2])
                            print(f"DEBUG: Parsing as YYYY-MM-DD/YYYY MM.DD format: {year}/{month}/{day}")
                        else:
                            # DD-MM-YYYY or DD-MM-YY format
                            # But also check if it could be YY.MM.DD format (ambiguous)
                            first_group_str = str(groups[0])
                            second_group_str = str(groups[1])
                            third_group_str = str(groups[2])
                            
                            # If all groups are 2 digits, it's ambiguous: could be DD.MM.YY or YY.MM.DD
                            if (len(first_group_str) == 2 and len(second_group_str) == 2 and len(third_group_str) == 2):
                                first_num = int(groups[0])
                                second_num = int(groups[1])
                                third_num = int(groups[2])
                                
                                # Check which interpretation makes more sense
                                # Try DD.MM.YY first (most common in European format)
                                day_candidate = first_num
                                month_candidate = second_num
                                year_candidate = third_num
                                
                                # Validate day and month for DD.MM.YY interpretation
                                if 1 <= day_candidate <= 31 and 1 <= month_candidate <= 12:
                                    # Convert 2-digit year
                                    if year_candidate < 50:
                                        year_candidate += 2000
                                    else:
                                        year_candidate += 1900
                                    
                                    # Check if date is reasonable (within 10 years past to 5 years future)
                                    today = date.today()
                                    try:
                                        test_date = date(year_candidate, month_candidate, day_candidate)
                                        if test_date >= today - timedelta(days=365*10) and test_date <= today + timedelta(days=365*5):
                                            day = day_candidate
                                            month = month_candidate
                                            year = year_candidate
                                            print(f"DEBUG: Parsing as DD.MM.YY format: {groups[0]}.{groups[1]}.{groups[2]} -> {day}/{month}/{year}")
                                        else:
                                            # Date out of range, try YY.MM.DD interpretation
                                            day_candidate = third_num
                                            month_candidate = second_num
                                            year_candidate = first_num
                                            if year_candidate < 50:
                                                year_candidate += 2000
                                            else:
                                                year_candidate += 1900
                                            
                                            try:
                                                test_date = date(year_candidate, month_candidate, day_candidate)
                                                if test_date >= today - timedelta(days=365*10) and test_date <= today + timedelta(days=365*5):
                                                    day = day_candidate
                                                    month = month_candidate
                                                    year = year_candidate
                                                    print(f"DEBUG: Parsing as YY.MM.DD format: {groups[0]}.{groups[1]}.{groups[2]} -> {day}/{month}/{year}")
                                                else:
                                                    # Both interpretations out of range, use DD.MM.YY as default
                                                    day = first_num
                                                    month = second_num
                                                    year = third_num
                                                    # Convert 2-digit year
                                                    if year < 50:
                                                        year += 2000
                                                    else:
                                                        year += 1900
                                                    print(f"DEBUG: Ambiguous date, using DD.MM.YY interpretation: {day}/{month}/{year}")
                                            except ValueError:
                                                # Invalid date, use DD.MM.YY as default
                                                day = first_num
                                                month = second_num
                                                year = third_num
                                                # Convert 2-digit year
                                                if year < 50:
                                                    year += 2000
                                                else:
                                                    year += 1900
                                    except ValueError:
                                        # Invalid date for DD.MM.YY, try YY.MM.DD
                                        day_candidate = third_num
                                        month_candidate = second_num
                                        year_candidate = first_num
                                        if year_candidate < 50:
                                            year_candidate += 2000
                                        else:
                                            year_candidate += 1900
                                        
                                        try:
                                            test_date = date(year_candidate, month_candidate, day_candidate)
                                            if test_date >= today - timedelta(days=365*10) and test_date <= today + timedelta(days=365*5):
                                                day = day_candidate
                                                month = month_candidate
                                                year = year_candidate
                                                print(f"DEBUG: Parsing as YY.MM.DD format: {groups[0]}.{groups[1]}.{groups[2]} -> {day}/{month}/{year}")
                                            else:
                                                # Out of range, use DD.MM.YY as default
                                                day = first_num
                                                month = second_num
                                                year = third_num
                                                # Convert 2-digit year
                                                if year < 50:
                                                    year += 2000
                                                else:
                                                    year += 1900
                                        except ValueError:
                                            # Invalid date, use DD.MM.YY as default
                                            day = first_num
                                            month = second_num
                                            year = third_num
                                            # Convert 2-digit year
                                            if year < 50:
                                                year += 2000
                                            else:
                                                year += 1900
                                else:
                                    # Day or month invalid for DD.MM.YY, try YY.MM.DD
                                    day_candidate = third_num
                                    month_candidate = second_num
                                    year_candidate = first_num
                                    if year_candidate < 50:
                                        year_candidate += 2000
                                    else:
                                        year_candidate += 1900
                                    
                                    try:
                                        test_date = date(year_candidate, month_candidate, day_candidate)
                                        today = date.today()
                                        if test_date >= today - timedelta(days=365*10) and test_date <= today + timedelta(days=365*5):
                                            day = day_candidate
                                            month = month_candidate
                                            year = year_candidate
                                            print(f"DEBUG: Parsing as YY.MM.DD format: {groups[0]}.{groups[1]}.{groups[2]} -> {day}/{month}/{year}")
                                        else:
                                            # Out of range, but use it anyway
                                            day = day_candidate
                                            month = month_candidate
                                            year = year_candidate
                                    except ValueError:
                                        # Invalid date, return None
                                        return None
                            else:
                                # Not ambiguous, use standard DD.MM.YYYY interpretation
                                day = int(groups[0])
                                month = int(groups[1])
                                year = int(groups[2])
                                print(f"DEBUG: Parsing as DD/MM/YYYY format: {day}/{month}/{year}")
                    
                    # Handle 2-digit years (for both numeric and month name patterns)
                    # Only if year wasn't already converted in ambiguous date handling above
                    if year < 100:
                        if year < 50:
                            year += 2000
                        else:
                            year += 1900
                    
                    # Validate date ranges
                    # For month names, validation is already done in parse_month_name
                    if not is_month_name:
                        if not (1 <= month <= 12):
                            return None
                    if not (2000 <= year <= 2100):
                        return None
                    
                    # Try to create date and validate it exists
                    try:
                        # Validate against manufacturing date if available
                        if mfg_date_extracted:
                            # Check if year is incorrect (OCR error: 2026 vs 2025, etc.)
                            if year != mfg_date_extracted.year:
                                print(f"DEBUG: Year mismatch - Expiry: {year}, Mfg: {mfg_date_extracted.year}")
                                # Try with manufacturing year (most likely correct)
                                year_corrected = mfg_date_extracted.year
                                
                                # Also check if month/day make sense with mfg date
                                # Expiry should be after manufacturing
                                try:
                                    # Try original month/day with corrected year
                                    test_date = date(year_corrected, month, day)
                                    if test_date > mfg_date_extracted:
                                        parsed_date = test_date
                                        today = date.today()
                                        if parsed_date >= today - timedelta(days=365) and parsed_date <= today + timedelta(days=365*3):
                                            print(f"DEBUG: Corrected year from {year} to {year_corrected} based on mfg date")
                                            return parsed_date
                                except ValueError:
                                    # Date invalid, try correcting month too (common OCR error: 6 vs 5)
                                    # Try month - 1
                                    if month > 1:
                                        try:
                                            test_date = date(year_corrected, month - 1, day)
                                            if test_date > mfg_date_extracted:
                                                today = date.today()
                                                if test_date >= today - timedelta(days=365) and test_date <= today + timedelta(days=365*3):
                                                    print(f"DEBUG: Corrected date from {day}-{month}-{year} to {day}-{month-1}-{year_corrected} (year and month corrected)")
                                                    return test_date
                                        except ValueError:
                                            pass
                                    
                                    # Try month + 1
                                    if month < 12:
                                        try:
                                            test_date = date(year_corrected, month + 1, day)
                                            if test_date > mfg_date_extracted:
                                                today = date.today()
                                                if test_date >= today - timedelta(days=365) and test_date <= today + timedelta(days=365*3):
                                                    print(f"DEBUG: Corrected date from {day}-{month}-{year} to {day}-{month+1}-{year_corrected} (year and month corrected)")
                                                    return test_date
                                        except ValueError:
                                            pass
                        
                        parsed_date = date(year, month, day)
                        # Check if date is reasonable
                        today = date.today()
                        # Accept dates from 10 years ago to 5 years in future
                        # Also accept dates up to 10 years in the past (for products with long shelf life)
                        if parsed_date >= today - timedelta(days=365*10) and parsed_date <= today + timedelta(days=365*5):
                            return parsed_date
                        else:
                            print(f"DEBUG: Date {parsed_date} is outside reasonable range ({(today - timedelta(days=365*10)).isoformat()} to {(today + timedelta(days=365*5)).isoformat()})")
                    except ValueError as e:
                        # Invalid date (e.g., 31-06-2026 doesn't exist)
                        # Try to correct common OCR errors
                        print(f"DEBUG: Invalid date {day}-{month}-{year}: {e}")
                        
                        # Try with last valid day of the month
                        max_days = {1: 31, 2: 29, 3: 31, 4: 30, 5: 31, 6: 30, 
                                    7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}
                        
                        if day > max_days.get(month, 31):
                            # Invalid day for this month - likely OCR errors
                            # Try multiple corrections
                            corrected_day = max_days.get(month, 31)
                            
                            # If we have mfg date, use it as reference
                            if mfg_date_extracted:
                                year_corrected = mfg_date_extracted.year
                                
                                # Try correcting both day and year
                                try:
                                    test_date = date(year_corrected, month, corrected_day)
                                    if test_date > mfg_date_extracted:
                                        today = date.today()
                                        if test_date >= today - timedelta(days=365) and test_date <= today + timedelta(days=365*3):
                                            print(f"DEBUG: Corrected date from {day}-{month}-{year} to {corrected_day}-{month}-{year_corrected}")
                                            return test_date
                                except ValueError:
                                    pass
                                
                                # Try correcting day, year, and month (OCR often confuses 5 and 6)
                                for month_offset in [-1, 1, 0]:
                                    try_month = month + month_offset
                                    if 1 <= try_month <= 12:
                                        try:
                                            # Recalculate max day for new month
                                            try_day = min(day, max_days.get(try_month, 31))
                                            test_date = date(year_corrected, try_month, try_day)
                                            if test_date > mfg_date_extracted:
                                                today = date.today()
                                                if test_date >= today - timedelta(days=365) and test_date <= today + timedelta(days=365*3):
                                                    print(f"DEBUG: Corrected date from {day}-{month}-{year} to {try_day}-{try_month}-{year_corrected}")
                                                    return test_date
                                        except ValueError:
                                            continue
                            
                            # Fallback: just correct the day with original year
                            try:
                                parsed_date = date(year, month, corrected_day)
                                today = date.today()
                                if parsed_date >= today - timedelta(days=365) and parsed_date <= today + timedelta(days=365*3):
                                    print(f"DEBUG: Corrected date from {day}-{month}-{year} to {corrected_day}-{month}-{year}")
                                    return parsed_date
                            except ValueError:
                                pass
                        
                        return None
                
                # Handle 2-group patterns (MM.YYYY, MM/YYYY, MM YYYY) ONLY if no 3-group pattern matched
                # This prevents "01.2021" from being matched in "2021.01.08"
                if len(groups) == 2:
                    # Check if this looks like MM.YYYY format (month and year only)
                    first_group_str = str(groups[0])
                    second_group_str = str(groups[1])
                    
                    # Reject if month is "0" or starts with "0" followed by a dot (e.g., "0.7" is invalid)
                    # This prevents "0.7.2021" from being interpreted as MM.YYYY
                    if first_group_str == '0' or (first_group_str.startswith('0') and len(first_group_str) == 1):
                        return None
                    
                    # If first group is 1-2 digits and second is 4 digits, likely MM.YYYY
                    if len(first_group_str) <= 2 and len(second_group_str) == 4:
                        month = int(groups[0])
                        year = int(groups[1])
                        
                        # Validate month (must be 1-12, not 0)
                        if month == 0 or not (1 <= month <= 12):
                            return None
                        
                        # Validate year
                        if not (2000 <= year <= 2099):
                            return None
                        
                        try:
                            # Use last day of month for expiry dates (common practice)
                            _, last_day = monthrange(year, month)
                            print(f"DEBUG: Parsing as MM.YYYY format: {month}.{year} -> {year}.{month}.{last_day}")
                            return date(year, month, last_day)
                        except ValueError:
                            return None
                
                return None
            except (ValueError, IndexError, TypeError):
                return None
        
        # First, extract EXPIRY dates (HIGH PRIORITY)
        # But prioritize 3-group patterns (complete dates) over 2-group patterns (MM.YYYY)
        print(f"DEBUG: Searching for expiry dates in text: {text[:200]}...")
        
        # Separate patterns by group count to prioritize complete dates
        three_group_patterns = [(p, pt) for p, pt in expiry_patterns if len(re.findall(r'\(', p)) >= 3]
        two_group_patterns = [(p, pt) for p, pt in expiry_patterns if len(re.findall(r'\(', p)) == 2]
        other_patterns = [(p, pt) for p, pt in expiry_patterns if (p, pt) not in three_group_patterns and (p, pt) not in two_group_patterns]
        
        # Track matched positions to avoid overlapping matches
        matched_positions = set()
        
        # Process 3-group patterns first (complete dates like YYYY.MM.DD, DD.MM.YYYY)
        for pattern, pattern_type in three_group_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                match_start, match_end = match.start(), match.end()
                match_pos = (match_start, match_end)
                
                # Skip if this position was already matched
                if match_pos in matched_positions:
                    continue
                
                print(f"DEBUG: Found expiry pattern '{pattern_type}': {match.group(0)}")
                
                groups = match.groups()
                parsed_date = parse_date_from_groups(groups, pattern_type)
                if parsed_date:
                    print(f"DEBUG: Parsed expiry date: {parsed_date}")
                    expiry_dates.append((parsed_date, pattern_type))
                    matched_positions.add(match_pos)
        
        # Process other patterns (keywords, month names, etc.)
        for pattern, pattern_type in other_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                match_start, match_end = match.start(), match.end()
                match_pos = (match_start, match_end)
                
                # Skip if this position overlaps with a 3-group match
                overlaps = any(start <= match_start < end or start < match_end <= end 
                             for start, end in matched_positions)
                if overlaps:
                    continue
                
                print(f"DEBUG: Found expiry pattern '{pattern_type}': {match.group(0)}")
                
                # Filter out BBE apostrophe patterns that look like times
                if pattern_type in ['bbe_apostrophe', 'bb_apostrophe', 'bbe_full_apostrophe']:
                    matched_text = match.group(0)
                    start_pos = match.start()
                    end_pos = match.end()
                    context_before = text[max(0, start_pos - 10):start_pos].lower()
                    context_after = text[end_pos:min(len(text), end_pos + 10)].lower()
                    
                    if any(indicator in context_before + context_after for indicator in 
                           ['f436', 'f4136', 'batch', 'lot', 'time', ':']):
                        print(f"DEBUG: Skipping '{matched_text}' - looks like time/batch code")
                        continue
                
                groups = match.groups()
                parsed_date = parse_date_from_groups(groups, pattern_type)
                if parsed_date:
                    print(f"DEBUG: Parsed expiry date: {parsed_date}")
                    expiry_dates.append((parsed_date, pattern_type))
                    matched_positions.add(match_pos)
        
        # Process 2-group patterns (MM.YYYY) LAST and only if they don't overlap with complete dates
        # This prevents "01.2021" from being matched in "2021.01.08"
        for pattern, pattern_type in two_group_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                match_start, match_end = match.start(), match.end()
                match_pos = (match_start, match_end)
                
                # Skip if this position overlaps with any 3-group match (complete date)
                overlaps = any(start <= match_start < end or start < match_end <= end 
                             for start, end in matched_positions)
                if overlaps:
                    print(f"DEBUG: Skipping MM.YYYY pattern '{match.group(0)}' - overlaps with complete date")
                    continue
                
                # Also check if there's a complete date pattern nearby (within 10 characters)
                # This prevents "01.2021" from being matched when "2021.01.08" is nearby
                nearby_complete_date = False
                for start, end in matched_positions:
                    if abs(match_start - start) < 15 or abs(match_end - end) < 15:
                        nearby_complete_date = True
                        break
                
                if nearby_complete_date:
                    print(f"DEBUG: Skipping MM.YYYY pattern '{match.group(0)}' - complete date nearby")
                    continue
                
                print(f"DEBUG: Found expiry pattern '{pattern_type}': {match.group(0)}")
                
                groups = match.groups()
                parsed_date = parse_date_from_groups(groups, pattern_type)
                if parsed_date:
                    print(f"DEBUG: Parsed expiry date: {parsed_date}")
                    expiry_dates.append((parsed_date, pattern_type))
                    matched_positions.add(match_pos)
        
        # Second, extract MANUFACTURING dates (to exclude them)
        print(f"DEBUG: Searching for manufacturing dates...")
        for pattern, pattern_type in manufacturing_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                print(f"DEBUG: Found manufacturing pattern '{pattern_type}': {match.group(0)}")
                groups = match.groups()
                parsed_date = parse_date_from_groups(groups, pattern_type)
                if parsed_date:
                    print(f"DEBUG: Parsed manufacturing date: {parsed_date} (will be excluded)")
                    manufacturing_dates.append(parsed_date)
        
        # Third, extract GENERIC dates (only if no expiry date found)
        # Process 3-group patterns first, then 2-group patterns to avoid false matches
        if not expiry_dates:
            # Track matched positions to avoid overlapping matches
            matched_positions = set()
            
            # First, try all patterns and collect matches with their group counts
            all_matches = []
            for pattern in generic_patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    groups = match.groups()
                    all_matches.append({
                        'match': match,
                        'groups': groups,
                        'group_count': len(groups),
                        'start': match.start(),
                        'end': match.end()
                    })
            
            # Sort by group count (descending) to prioritize 3-group patterns over 2-group patterns
            all_matches.sort(key=lambda x: x['group_count'], reverse=True)
            
            # Process matches in order of priority (3-group first)
            for match_info in all_matches:
                match_start, match_end = match_info['start'], match_info['end']
                
                # Check if this position overlaps with any already matched position
                overlaps = any(start <= match_start < end or start < match_end <= end 
                             for start, end in matched_positions)
                if overlaps:
                    continue
                
                matched_positions.add((match_start, match_end))
                
                groups = match_info['groups']
                parsed_date = parse_date_from_groups(groups, 'generic')
                if parsed_date:
                        # Exclude manufacturing dates from generic dates
                        if parsed_date not in manufacturing_dates:
                            generic_dates.append(parsed_date)
        
        # Return the most likely EXPIRY date (prioritize expiry dates over manufacturing dates)
        print(f"DEBUG: Found {len(expiry_dates)} expiry dates, {len(manufacturing_dates)} manufacturing dates, {len(generic_dates)} generic dates")
        
        if expiry_dates:
            # Prioritize patterns with 4-digit years
            high_priority_patterns = ['year_month_name', 'keyword_full', 'expiry', 'exp_date', 'bbe_month_year']
            
            # Separate high priority dates (those with 4-digit years or explicit keywords)
            high_priority_dates = [(d, t) for d, t in expiry_dates if t in high_priority_patterns]
            
            # If we have high priority dates, use only those
            if high_priority_dates:
                dates_with_types = high_priority_dates
                print(f"DEBUG: Using {len(high_priority_dates)} high-priority dates")
            else:
                dates_with_types = expiry_dates
            
            # Extract just the dates from tuples
            dates_only = [d for d, t in dates_with_types]
            today = date.today()
            
            # For expiry dates, return the LATEST date (most recent/future)
            # This ensures we get the actual expiry date, not a manufacturing date
            today = date.today()
            future_dates = [d for d in dates_only if d >= today]
            if future_dates:
                # Return the LATEST future expiry date (furthest in future)
                # This is the actual expiry date, not the earliest one
                result = max(future_dates)
                print(f"DEBUG: Returning latest future expiry date: {result} (from {len(future_dates)} future dates)")
                return result
            else:
                # If no future dates, return the most recent past date (latest past date)
                result = max(dates_only)
                print(f"DEBUG: Returning latest past expiry date: {result} (from {len(dates_only)} past dates)")
                return result
        
        # If no expiry date found, use generic dates (excluding manufacturing dates)
        if generic_dates:
            today = date.today()
            # For expiry dates, return the LATEST date (most recent/future)
            future_dates = [d for d in generic_dates if d >= today]
            if future_dates:
                # Return the LATEST future date (furthest in future)
                result = max(future_dates)
                print(f"DEBUG: Returning latest generic future date: {result} (from {len(future_dates)} future dates)")
                return result
            else:
                # If no future dates, return the most recent past date (latest past date)
                result = max(generic_dates)
                print(f"DEBUG: Returning latest generic past date: {result} (from {len(generic_dates)} past dates)")
                return result
        
        print("DEBUG: No valid date found")
        
        # Try using dateutil parser as fallback for common date formats
        try:
            # Look for date-like strings in the text
            date_strings = re.findall(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', text)
            for date_str in date_strings:
                try:
                    # Try parsing with dateutil (dayfirst=True for DD/MM/YYYY format)
                    parsed = parser.parse(date_str, dayfirst=True, default=datetime.now())
                    parsed_date = parsed.date()
                    # Validate it's reasonable
                    today = date.today()
                    if parsed_date >= today - timedelta(days=365) and parsed_date <= today + timedelta(days=365*3):
                        return parsed_date
                except:
                    continue
        except:
            pass
        
        return None
