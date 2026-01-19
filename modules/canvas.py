import numpy as np
import cv2

class VirtualCanvas:
    def __init__(self, width, height):
        # Create a black background canvas
        self.canvas = np.zeros((height, width, 3), dtype=np.uint8)
        self.prev_x, self.prev_y = 0, 0

    def draw_line(self, current_pos, color, thickness):
        x, y = current_pos
        if self.prev_x == 0 and self.prev_y == 0:
            self.prev_x, self.prev_y = x, y
        
        # Draw on the canvas
        cv2.line(self.canvas, (self.prev_x, self.prev_y), (x, y), color, thickness)
        self.prev_x, self.prev_y = x, y

    def reset_prev(self):
        self.prev_x, self.prev_y = 0, 0

    def clear(self):
        self.canvas = np.zeros_like(self.canvas)

    def merge_with_feed(self, frame):
        # Create a mask of the canvas (where we drew)
        img_gray = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
        _, img_inv = cv2.threshold(img_gray, 10, 255, cv2.THRESH_BINARY_INV)
        img_inv = cv2.cvtColor(img_inv, cv2.COLOR_GRAY2BGR)
        
        # Ensure sizes match
        if frame.shape[:2] != self.canvas.shape[:2]:
             frame = cv2.resize(frame, (self.canvas.shape[1], self.canvas.shape[0]))

        # Black out the area in the frame where we want to draw
        frame = cv2.bitwise_and(frame, img_inv)
        # Add the drawing color
        frame = cv2.bitwise_or(frame, self.canvas)
        return frame