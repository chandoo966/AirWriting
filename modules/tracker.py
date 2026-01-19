import cv2
import mediapipe as mp

class HandTracker:
    def __init__(self, detection_conf=0.7, track_conf=0.5):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=detection_conf,
            min_tracking_confidence=track_conf
        )
        self.mp_draw = mp.solutions.drawing_utils

    def find_hands(self, img):
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(img_rgb)
        return self.results.multi_hand_landmarks

    def get_finger_position(self, img):
        lm_list = []
        if self.results.multi_hand_landmarks:
            my_hand = self.results.multi_hand_landmarks[0]
            for id, lm in enumerate(my_hand.landmark):
                h, w, c = img.shape
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append([id, cx, cy])
        
        if len(lm_list) != 0:
            # Tip of Index(8) and Middle(12)
            x_tip, y_tip = lm_list[8][1], lm_list[8][2]
            
            # Check if fingers are up (Tip higher than PIP joint [6] and [10])
            # Note: In image coords, 'higher' means smaller Y value
            index_up = lm_list[8][2] < lm_list[6][2]
            middle_up = lm_list[12][2] < lm_list[10][2]
            
            return (x_tip, y_tip), index_up, middle_up
        
        return None, False, False