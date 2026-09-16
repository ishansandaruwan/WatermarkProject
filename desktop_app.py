import customtkinter as ctk
from tkinter import filedialog, Canvas, messagebox
from PIL import Image, ImageTk, ImageDraw
import cv2
import numpy as np
import threading

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class WatermarkRemoverApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Media Watermark Remover & Quality Enhancer")
        self.geometry("950x750")

        self.file_path = None
        self.is_video = False
        self.display_image = None
        self.mask_image = None
        self.mask_draw = None

        # Side Panel
        self.btn_frame = ctk.CTkFrame(self, width=220)
        self.btn_frame.pack(side="left", fill="y", padx=10, pady=10)

        self.lbl_info = ctk.CTkLabel(self.btn_frame, text="Select Media Type:", font=("Arial", 14, "bold"))
        self.lbl_info.pack(pady=(10, 5))

        self.btn_open = ctk.CTkButton(self.btn_frame, text="1. Open Photo / Video", command=self.open_file)
        self.btn_open.pack(pady=10, padx=10)

        self.btn_process = ctk.CTkButton(self.btn_frame, text="2. Remove Watermark", command=self.start_processing)
        self.btn_process.pack(pady=10, padx=10)

        self.progress_bar = ctk.CTkProgressBar(self.btn_frame)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=15, padx=10)

        self.status_label = ctk.CTkLabel(self.btn_frame, text="Status: Ready")
        self.status_label.pack(pady=5)

        # Drawing Canvas
        self.canvas = Canvas(self, bg="#1e1e1e", cursor="cross")
        self.canvas.pack(side="right", expand=True, fill="both", padx=10, pady=10)
        self.canvas.bind("<B1-Motion>", self.paint)

    def open_file(self):
        self.file_path = filedialog.askopenfilename(
            filetypes=[("Media Files", "*.png;*.jpg;*.jpeg;*.mp4;*.avi;*.mov;*.mkv")]
        )
        if not self.file_path:
            return

        self.is_video = self.file_path.lower().endswith(('.mp4', '.avi', '.mov', '.mkv'))

        if self.is_video:
            cap = cv2.VideoCapture(self.file_path)
            ret, frame = cap.read()
            cap.release()
            if not ret:
                messagebox.showerror("Error", "Video එක load කරගත නොහැක!")
                return
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            self.first_frame = Image.fromarray(frame_rgb)
            self.display_image = self.first_frame.copy()
            self.status_label.configure(text="Video Loaded. Mark watermark!")
        else:
            self.original_image = Image.open(self.file_path).convert("RGB")
            self.display_image = self.original_image.copy()
            self.status_label.configure(text="Photo Loaded. Mark watermark!")

        self.display_image.thumbnail((700, 650))
        self.tk_image = ImageTk.PhotoImage(self.display_image)
        self.canvas.config(width=self.display_image.width, height=self.display_image.height)
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_image)

        # Create blank mask
        self.mask_image = Image.new("L", (self.display_image.width, self.display_image.height), 0)
        self.mask_draw = ImageDraw.Draw(self.mask_image)

    def paint(self, event):
        if self.mask_draw:
            r = 10
            self.canvas.create_oval(event.x - r, event.y - r, event.x + r, event.y + r, fill="white", outline="white")
            self.mask_draw.ellipse([event.x - r, event.y - r, event.x + r, event.y + r], fill=255)

    def start_processing(self):
        if not self.file_path or not self.mask_image:
            messagebox.showwarning("Warning", "කරුණාකර File එකක් තෝරා Watermark එක ලකුණු කරන්න.")
            return

        if self.is_video:
            threading.Thread(target=self.process_video).start()
        else:
            self.process_photo()

    def process_photo(self):
        self.status_label.configure(text="Processing Image...")
        img_np = np.array(self.display_image)
        mask_np = np.array(self.mask_image)

        # Inpaint + Sharpen Filter
        img_bgr = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
        restored = cv2.inpaint(img_bgr, mask_np, 3, cv2.INPAINT_TELEA)
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
        enhanced = cv2.filter2D(restored, -1, kernel)

        restored_rgb = cv2.cvtColor(enhanced, cv2.COLOR_BGR2RGB)
        final_img = Image.fromarray(restored_rgb)

        save_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if save_path:
            final_img.save(save_path)
            self.status_label.configure(text="Image Saved Successfully!")
            messagebox.showinfo("Success", "Photo එක සාර්ථකව Save විය!")

    def process_video(self):
        save_path = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4 Video", "*.mp4")])
        if not save_path:
            return

        self.status_label.configure(text="Processing Video frames...")
        cap = cv2.VideoCapture(self.file_path)
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # Original Video Size එකට Mask එක Resize කරගැනීම
        full_mask = self.mask_image.resize((width, height))
        mask_np = np.array(full_mask)

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(save_path, fourcc, fps, (width, height))

        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])

        frame_count = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # 1. Remove Watermark
            restored = cv2.inpaint(frame, mask_np, 3, cv2.INPAINT_TELEA)
            # 2. Enhance Quality
            enhanced = cv2.filter2D(restored, -1, kernel)
            
            out.write(enhanced)
            frame_count += 1
            
            # Update Progress Bar
            progress = frame_count / total_frames
            self.progress_bar.set(progress)

        cap.release()
        out.release()
        self.status_label.configure(text="Video Processing Done!")
        messagebox.showinfo("Success", "Video එක සාර්ථකව Process වී Save විය!")

if __name__ == "__main__":
    app = WatermarkRemoverApp()
    app.mainloop()