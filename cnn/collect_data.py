import cv2
import numpy as np
import os

# --- CHANGE THIS LABEL FOR EACH SYMBOL YOU DRAW ---
# Example: "0", "1", "2", ... "9", "plus", "minus", "div", "sq"
LABEL = "0" 
# --------------------------------------------------

SAVE_PATH = os.path.join("dataset", LABEL)
if not os.path.exists(SAVE_PATH):
    os.makedirs(SAVE_PATH)

canvas = np.zeros((400, 400), dtype="uint8")
drawing = False
counter = len(os.listdir(SAVE_PATH))

def draw(event, x, y, flags, param):
    global canvas, drawing
    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
    elif event == cv2.EVENT_MOUSEMOVE:
        if drawing:
            # Draw white circles (simulating the thickness of your finger)
            cv2.circle(canvas, (x, y), 15, 255, -1)
    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False

cv2.namedWindow(f"Collecting: {LABEL}")
cv2.setMouseCallback(f"Collecting: {LABEL}", draw)

print(f"--- COLLECTING DATA FOR '{LABEL}' ---")
print("1. Draw the symbol.")
print("2. Press 's' to SAVE.")
print("3. Press 'c' to CLEAR.")
print("4. Press 'q' to QUIT.")

while True:
    cv2.imshow(f"Collecting: {LABEL}", canvas)
    key = cv2.waitKey(1) & 0xFF
    
    if key == ord('q'):
        break
    elif key == ord('c'):
        canvas = np.zeros((400, 400), dtype="uint8")
    elif key == ord('s'):
        # Save as 28x28 (Standard CNN input)
        img_small = cv2.resize(canvas, (28, 28))
        filename = f"{SAVE_PATH}/{counter}.png"
        cv2.imwrite(filename, img_small)
        print(f"Saved: {filename}")
        counter += 1
        canvas = np.zeros((400, 400), dtype="uint8")

cv2.destroyAllWindows()