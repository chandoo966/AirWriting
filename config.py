import cv2

# Camera Settings
CAMERA_ID = 0
FRAME_WIDTH = 1280  # Increased for better writing resolution
FRAME_HEIGHT = 720

# Drawing Settings
DRAW_COLOR = (0, 255, 0)   # Green is better for contrast against background
POINTER_COLOR = (0, 0, 255) # Red for hover
THICKNESS = 15

# Smoothing Factor (0.0 to 1.0). Lower = Smoother but more delay.
# 0.5 is a good balance.
SMOOTHING_FACTOR = 0.5 

# UI Settings
THEME_MODE = "Dark"
THEME_COLOR = "blue"