# import easyocr
# import re

# class TextRecognizer:
#     def __init__(self, lang=['en'], gpu=False):
#         # Initialize Reader (downloads model on first run)
#         print("Loading OCR Model...")
#         self.reader = easyocr.Reader(lang, gpu=gpu)
#         print("OCR Ready.")

#     def read_text(self, image_array):
#         try:
#             # detail=0 returns just the list of strings found
#             results = self.reader.readtext(image_array, detail=0)
#             text = " ".join(results)
#             return text
#         except Exception as e:
#             print(f"OCR Error: {e}")
#             return "Error"

#     def evaluate_math(self, text):
#         try:
#             # 1. Clean the text using Regex to keep only numbers and math symbols
#             # Convert 'x' or 'X' to '*' commonly mistaken by OCR
#             clean_text = text.lower().replace("x", "*").replace("X", "*").replace("=", "")
            
#             # Keep only allowed characters: 0-9, +, -, *, /, ., (, )
#             clean_text = re.sub(r'[^0-9+\-*/.()]', '', clean_text)
            
#             if not clean_text:
#                 return "No Math Found"

#             # 2. Evaluate
#             result = eval(clean_text)
            
#             # Format: "2+2 = 4"
#             return f"{clean_text} = {result}"
#         except Exception:
#             return "Invalid Expression"

# import easyocr
# import re
# import math # Import math library

# class TextRecognizer:
#     def __init__(self, lang=['en'], gpu=False):
#         print("Loading OCR Model...")
#         self.reader = easyocr.Reader(lang, gpu=gpu)
#         print("OCR Ready.")

#     def read_text(self, image_array):
#         try:
#             results = self.reader.readtext(image_array, detail=0)
#             text = " ".join(results)
#             return text
#         except Exception as e:
#             print(f"OCR Error: {e}")
#             return "Error"

#     def evaluate_math(self, text):
#         try:
#             # 1. Normalize text
#             clean_text = text.lower()
            
#             # --- CUSTOM REPLACEMENTS ---
            
#             # A. Fix Division (as discussed before)
#             clean_text = clean_text.replace("x", "*").replace("d", "/").replace("div", "/").replace("\\", "/")

#             # B. Fix Power/Square
#             # Map '^' to power operator '**'
#             clean_text = clean_text.replace("^", "**")
#             # Map 'sq' (e.g., "5 sq") to square "**2"
#             clean_text = clean_text.replace("sq", "**2")

#             # C. Fix Square Root
#             # Use Regex to find "root" followed by a number (e.g., "root 9")
#             # And convert it to python syntax: "math.sqrt(9)"
#             clean_text = re.sub(r'root\s*(\d+(\.\d+)?)', r'math.sqrt(\1)', clean_text)
            
#             # ---------------------------

#             # 2. Cleanup: Remove equals sign
#             clean_text = clean_text.replace("=", "")
            
#             # 3. Security: Allow digits, operators, and "math.sqrt"
#             # We strip out everything except allowed characters to be safe
#             # We must temporarily allow letters for "math.sqrt" to pass through the filter
#             if "math.sqrt" not in clean_text:
#                 clean_text = re.sub(r'[^0-9+\-*/.()]', '', clean_text)

#             if not clean_text:
#                 return "No Math Found"

#             # 4. Calculate
#             # We pass the 'math' module to eval so it understands math.sqrt
#             result = eval(clean_text, {"math": math, "__builtins__": {}})
            
#             # Formatting: Round to 2 decimal places if it's a float
#             if isinstance(result, float):
#                 result = round(result, 2)

#             return f"{clean_text} = {result}"
            
#         except SyntaxError:
#             return "Syntax Error"
#         except Exception as e:
#             print(f"Math Error: {e}")
#             return "Invalid Expression"


import cv2
import numpy as np
import tensorflow as tf
import pickle
import math

class TextRecognizer:
    def __init__(self, model_path="my_model.h5", labels_path="model_labels.pickle"):
        self.use_custom_model = False
        try:
            print("Loading Custom CNN...")
            self.model = tf.keras.models.load_model(model_path)
            with open(labels_path, "rb") as f:
                self.lb = pickle.load(f)
            self.use_custom_model = True
            print("CNN Loaded Successfully.")
        except Exception as e:
            print(f"Warning: Could not load custom model ({e}). Using EasyOCR fallback.")
            import easyocr
            self.reader = easyocr.Reader(['en'], gpu=False)

    def prepare_image(self, img):
        """Helper to resize image to 28x28 without distorting aspect ratio"""
        h, w = img.shape
        if h > w:
            pad = (h - w) // 2
            img = cv2.copyMakeBorder(img, 0, 0, pad, pad, cv2.BORDER_CONSTANT, value=0)
        else:
            pad = (w - h) // 2
            img = cv2.copyMakeBorder(img, pad, pad, 0, 0, cv2.BORDER_CONSTANT, value=0)
        return cv2.resize(img, (28, 28))

    def read_text(self, image_color):
        if not self.use_custom_model:
            results = self.reader.readtext(image_color, detail=0)
            return " ".join(results)

        # 1. Image Pre-processing
        gray = cv2.cvtColor(image_color, cv2.COLOR_BGR2GRAY)
        # Threshold to get white text on black background
        _, thresh = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)

        # 2. Find Contours (Separate the letters)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return ""

        # 3. Sort Contours Left-to-Right
        boundingBoxes = [cv2.boundingRect(c) for c in contours]
        (contours, boundingBoxes) = zip(*sorted(zip(contours, boundingBoxes), key=lambda b:b[1][0]))

        full_text = ""

        # 4. Loop through each letter
        for c in contours:
            x, y, w, h = cv2.boundingRect(c)

            # Ignore small noise
            if w < 10 or h < 10: continue

            # Extract the letter (Region of Interest)
            roi = gray[y:y+h, x:x+w]
            
            # Resize nicely to 28x28
            roi = self.prepare_image(roi)
            
            # Normalize for AI
            roi = roi.astype("float") / 255.0
            roi = np.expand_dims(roi, axis=-1)
            roi = np.expand_dims(roi, axis=0)

            # Predict
            preds = self.model.predict(roi, verbose=0)
            i = preds.argmax(axis=1)[0]
            confidence = preds[0][i]
            label = self.lb.classes_[i]

            if confidence > 0.6:
                full_text += label

        return full_text

    def evaluate_math(self, text):
        try:
            # Map your custom labels to Math symbols if needed
            # Example: If you trained a folder named "plus", map it to "+"
            clean_text = text.lower()
            clean_text = clean_text.replace("plus", "+").replace("minus", "-")
            clean_text = clean_text.replace("times", "*").replace("div", "/")
            clean_text = clean_text.replace("sq", "**2") 
            
            # Safe Evaluation
            import re
            if "math.sqrt" not in clean_text:
                 # Remove anything that isn't a number or math operator
                 clean_text = re.sub(r'[^0-9+\-*/.()]', '', clean_text)
            
            result = eval(clean_text, {"math": math})
            if isinstance(result, float):
                result = round(result, 2)
            return f"{clean_text} = {result}"
        except:
            return "Error"