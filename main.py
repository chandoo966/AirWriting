import customtkinter as ctk
import cv2
import os
from datetime import datetime
from PIL import Image, ImageTk
import database
import config
from modules.tracker import HandTracker
from modules.recognizer import TextRecognizer
from modules.canvas import VirtualCanvas

# Set UI Appearance
ctk.set_appearance_mode(config.THEME_MODE)
ctk.set_default_color_theme(config.THEME_COLOR)

class AirWritingApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Air Writer Pro")
        self.geometry("1200x750")

        # Initialize Database
        database.init_db()

        # State Variables
        self.current_user = None
        
        # Smoothing Variables (To fix jitter)
        self.curr_x, self.curr_y = 0, 0
        self.smooth_x, self.smooth_y = 0, 0

        # Placeholders
        self.tracker = None 
        self.canvas_layer = None
        self.ocr = None
        self.cap = None

        # Start with Login Screen
        self.show_login_screen()

    # ------------------ LOGIN SCREEN ------------------
    def save_rough_work(self):
        # 1. Create the folder if it doesn't exist
        if not os.path.exists("saved_notes"):
            os.makedirs("saved_notes")
        
        # 2. Generate a unique filename using the current time
        # Example: note_20231027_103045.png
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"saved_notes/note_{timestamp}.png"
        
        # 3. Save the canvas image (using OpenCV)
        # self.canvas_layer.canvas is the raw image data (black background with colored drawing)
        success = cv2.imwrite(filename, self.canvas_layer.canvas)
        
        if success:
            self.lbl_result.configure(text=f"Saved!")
            # Add to history so you know you saved it
            database.add_history(self.current_user, f"Saved: note_{timestamp}")
            self.refresh_history()
        else:
            self.lbl_result.configure(text="Error Saving")
    def show_login_screen(self):
        for widget in self.winfo_children():
            widget.destroy()

        self.frame_login = ctk.CTkFrame(self, width=400, height=450, corner_radius=20)
        self.frame_login.place(relx=0.5, rely=0.5, anchor="center")

        label = ctk.CTkLabel(self.frame_login, text="Air Writer Pro", font=("Roboto", 28, "bold"))
        label.pack(pady=40)

        self.entry_user = ctk.CTkEntry(self.frame_login, placeholder_text="Username", width=250)
        self.entry_user.pack(pady=10)

        self.entry_pass = ctk.CTkEntry(self.frame_login, placeholder_text="Password", show="*", width=250)
        self.entry_pass.pack(pady=10)

        self.lbl_error = ctk.CTkLabel(self.frame_login, text="", text_color="red")
        self.lbl_error.pack(pady=5)

        btn_login = ctk.CTkButton(self.frame_login, text="Login", width=250, command=self.login_event)
        btn_login.pack(pady=10)

        btn_reg = ctk.CTkButton(self.frame_login, text="Create Account", width=250,
                                fg_color="transparent", border_width=1, command=self.register_event)
        btn_reg.pack(pady=10)

    def login_event(self):
        user = self.entry_user.get()
        pwd = self.entry_pass.get()
        if database.check_login(user, pwd):
            self.current_user = user
            self.start_main_app()
        else:
            self.lbl_error.configure(text="Invalid Username or Password")

    def register_event(self):
        user = self.entry_user.get()
        pwd = self.entry_pass.get()
        if user and pwd:
            if database.register_user(user, pwd):
                self.lbl_error.configure(text="Account Created! Please Login.", text_color="green")
            else:
                self.lbl_error.configure(text="Username already exists.", text_color="red")
        else:
            self.lbl_error.configure(text="Fields cannot be empty.", text_color="red")

    # ------------------ MAIN DASHBOARD ------------------
    def start_main_app(self):
        for widget in self.winfo_children():
            widget.destroy()

        # Initialize AI Modules
        self.tracker = HandTracker()
        self.canvas_layer = VirtualCanvas(config.FRAME_WIDTH, config.FRAME_HEIGHT)
        # Note: OCR loads here, might take a second
        self.ocr = TextRecognizer()
        
        # Setup Camera
        self.cap = cv2.VideoCapture(config.CAMERA_ID)
        self.cap.set(3, config.FRAME_WIDTH)
        self.cap.set(4, config.FRAME_HEIGHT)

        # --- Sidebar (Left) ---
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        lbl_title = ctk.CTkLabel(self.sidebar, text=f"Welcome, {self.current_user}", font=("Roboto", 18, "bold"))
        lbl_title.pack(pady=20)

        # Controls
        ctk.CTkButton(self.sidebar, text="Read Text", command=self.read_text, height=40).pack(pady=10, padx=20)
        ctk.CTkButton(self.sidebar, text="Solve Math", command=self.solve_math, height=40).pack(pady=10, padx=20)
        # --- NEW BUTTON ---
        ctk.CTkButton(self.sidebar, text="Save Notes", command=self.save_rough_work, 
                      fg_color="green", hover_color="darkgreen", height=40).pack(pady=10, padx=20)
        # ------------------
        ctk.CTkButton(self.sidebar, text="Clear Canvas", command=self.clear_canvas, 
                      fg_color="red", hover_color="#8B0000", height=40).pack(pady=10, padx=20)
        
        # Current Result
        self.lbl_result_title = ctk.CTkLabel(self.sidebar, text="Current Output:", font=("Roboto", 14, "bold"))
        self.lbl_result_title.pack(pady=(20, 5))
        
        self.lbl_result = ctk.CTkLabel(self.sidebar, text="Waiting...", 
                                      font=("Roboto", 16), text_color="yellow", wraplength=220)
        self.lbl_result.pack(pady=5)

        # History Section
        ctk.CTkLabel(self.sidebar, text="History (Last 15):", font=("Roboto", 14, "bold")).pack(pady=(30, 5))
        self.history_frame = ctk.CTkScrollableFrame(self.sidebar, height=200)
        self.history_frame.pack(fill="x", padx=10)
        self.refresh_history()

        ctk.CTkButton(self.sidebar, text="Logout", command=self.logout, 
                      fg_color="gray", height=40).pack(side="bottom", pady=20, padx=20)

        # --- Video Frame (Right) ---
        self.video_frame = ctk.CTkLabel(self, text="")
        self.video_frame.pack(side="right", expand=True, fill="both", padx=10, pady=10)

        # Start Video Loop
        self.update_video()

    def update_video(self):
        if self.cap is None: return

        success, img = self.cap.read()
        if success:
            img = cv2.flip(img, 1)
            
            # 1. Find Hands
            self.tracker.find_hands(img)
            pos, index_up, middle_up = self.tracker.get_finger_position(img)

            if pos:
                x_raw, y_raw = pos
                
                # 2. Apply Smoothing (The Fix for "Disturbed" lines)
                # Exponential Moving Average formula
                self.smooth_x = self.smooth_x + (x_raw - self.smooth_x) * config.SMOOTHING_FACTOR
                self.smooth_y = self.smooth_y + (y_raw - self.smooth_y) * config.SMOOTHING_FACTOR
                
                # Use smoothed coordinates for drawing
                x, y = int(self.smooth_x), int(self.smooth_y)

                # Logic: Index UP + Middle UP = Pause/Hover
                if index_up and middle_up:
                    self.canvas_layer.reset_prev()
                    cv2.circle(img, (x, y), 10, config.POINTER_COLOR, cv2.FILLED)
                    cv2.putText(img, "Paused", (x, y-15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, config.POINTER_COLOR, 2)
                
                # Logic: Only Index UP = Draw
                elif index_up:
                    self.canvas_layer.draw_line((x, y), config.DRAW_COLOR, config.THICKNESS)
                    cv2.circle(img, (x, y), 10, config.DRAW_COLOR, cv2.FILLED)
            else:
                # Reset if hand leaves screen
                self.canvas_layer.reset_prev()

            # 3. Merge Canvas
            img = self.canvas_layer.merge_with_feed(img)

            # 4. Display in UI
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img)
            img_tk = ImageTk.PhotoImage(img_pil)

            self.video_frame.configure(image=img_tk)
            self.video_frame.image = img_tk

        self.after(10, self.update_video)

    def clear_canvas(self):
        self.canvas_layer.clear()
        self.lbl_result.configure(text="Canvas Cleared")

    def read_text(self):
        self.lbl_result.configure(text="Processing...")
        self.update()
        text = self.ocr.read_text(self.canvas_layer.canvas)
        
        # Update UI and DB
        self.lbl_result.configure(text=text)
        database.add_history(self.current_user, f"T: {text}")
        self.refresh_history()

    def solve_math(self):
        self.lbl_result.configure(text="Calculating...")
        self.update()
        text = self.ocr.read_text(self.canvas_layer.canvas)
        res = self.ocr.evaluate_math(text)
        
        # Update UI and DB
        self.lbl_result.configure(text=res)
        database.add_history(self.current_user, f"M: {res}")
        self.refresh_history()

    def refresh_history(self):
        # Clear old widgets in history frame
        for widget in self.history_frame.winfo_children():
            widget.destroy()
        
        # Load new history
        history_items = database.get_history(self.current_user)
        for item in history_items:
            lbl = ctk.CTkLabel(self.history_frame, text=item, anchor="w")
            lbl.pack(fill="x", pady=2)

    def logout(self):
        if self.cap:
            self.cap.release()
            self.cap = None
        self.show_login_screen()

if __name__ == "__main__":
    app = AirWritingApp()
    app.mainloop()