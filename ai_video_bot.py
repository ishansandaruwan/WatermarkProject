import customtkinter as ctk
from tkinter import filedialog, Canvas, messagebox
from PIL import Image, ImageTk
import cv2
import numpy as np
import threading
import time
import os
import shutil
import tempfile
from moviepy.video.io.VideoFileClip import VideoFileClip

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class FacebookStyleVideoStudio(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pro HD Video Watermark Remover & Trimmer (Crystal Clear Audio)")
        self.geometry("1320x900")

        self.file_path = None
        self.cap = None
        self.total_frames = 0
        self.fps = 30.0
        self.current_frame_idx = 0
        self.is_playing = False
        self.current_frame_bgr = None

        # Trimming Points
        self.strip_w = 700
        self.strip_h = 55
        self.trim_start_x = 0
        self.trim_end_x = self.strip_w
        self.active_trim_handle = None

        # Boxes Data
        self.boxes = []
        self.selected_box_idx = None
        self.active_handle = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.handle_size = 7

        self.mode = ctk.StringVar(value="watermark")

        # Sidebar Controls
        self.panel = ctk.CTkFrame(self, width=250)
        self.panel.pack(side="left", fill="y", padx=10, pady=10)

        self.lbl_title = ctk.CTkLabel(self.panel, text="Video Studio Tools", font=("Arial", 16, "bold"))
        self.lbl_title.pack(pady=10)

        self.btn_open = ctk.CTkButton(self.panel, text="📁 1. Open Video (O)", command=self.open_video)
        self.btn_open.pack(pady=5, padx=10)

        self.lbl_mode = ctk.CTkLabel(self.panel, text="Action Mode:", font=("Arial", 13, "bold"))
        self.lbl_mode.pack(pady=(10, 3))

        self.rdo_watermark = ctk.CTkRadioButton(self.panel, text="Remove Watermark (W)", variable=self.mode, value="watermark", command=self.update_mode_info)
        self.rdo_watermark.pack(pady=3, anchor="w", padx=20)

        self.rdo_crop = ctk.CTkRadioButton(self.panel, text="Crop Video Area (C)", variable=self.mode, value="crop", command=self.update_mode_info)
        self.rdo_crop.pack(pady=3, anchor="w", padx=20)

        self.lbl_trim_info = ctk.CTkLabel(self.panel, text="✂️ Trim: Full Video (0s - 0s)", font=("Arial", 12, "bold"), text_color="#f0ad4e")
        self.lbl_trim_info.pack(pady=(15, 5))

        self.btn_undo = ctk.CTkButton(self.panel, text="Undo Box (Ctrl+Z)", command=self.undo_selection, fg_color="#d9534f", hover_color="#c9302c")
        self.btn_undo.pack(pady=6, padx=10)

        self.btn_process = ctk.CTkButton(self.panel, text="⚡ 2. Fast Export HD (Ctrl+S)", command=self.start_export, fg_color="#28a745", hover_color="#218838")
        self.btn_process.pack(pady=10, padx=10)

        self.progress_bar = ctk.CTkProgressBar(self.panel)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=10, padx=10)

        self.lbl_status = ctk.CTkLabel(self.panel, text="Status: Ready")
        self.lbl_status.pack(pady=3)

        # Right Main Workspace
        self.right_frame = ctk.CTkFrame(self)
        self.right_frame.pack(side="right", expand=True, fill="both", padx=10, pady=10)

        self.header_frame = ctk.CTkFrame(self.right_frame, height=30)
        self.header_frame.pack(side="top", fill="x", padx=5, pady=(5, 0))

        self.lbl_before = ctk.CTkLabel(self.header_frame, text="◀ ORIGINAL (BEFORE) - Move / Resize Box", font=("Arial", 13, "bold"), text_color="#17a2b8")
        self.lbl_before.pack(side="left", expand=True)

        self.lbl_after = ctk.CTkLabel(self.header_frame, text="▶ CLEAN RESULT (AFTER)", font=("Arial", 13, "bold"), text_color="#28a745")
        self.lbl_after.pack(side="right", expand=True)

        # Dual Canvas
        self.display_container = ctk.CTkFrame(self.right_frame)
        self.display_container.pack(side="top", expand=True, fill="both", padx=5, pady=5)

        self.canvas_before = Canvas(self.display_container, bg="#111111", cursor="cross")
        self.canvas_before.pack(side="left", expand=True, fill="both", padx=5, pady=5)

        self.canvas_after = Canvas(self.display_container, bg="#111111")
        self.canvas_after.pack(side="right", expand=True, fill="both", padx=5, pady=5)

        # Bottom Timeline Container
        self.bottom_container = ctk.CTkFrame(self.right_frame)
        self.bottom_container.pack(side="bottom", fill="x", padx=5, pady=5)

        self.canvas_trim = Canvas(self.bottom_container, bg="#181818", height=self.strip_h, cursor="sb_h_double_arrow")
        self.canvas_trim.pack(side="top", fill="x", padx=5, pady=4)
        
        self.canvas_trim.bind("<ButtonPress-1>", self.on_trim_down)
        self.canvas_trim.bind("<B1-Motion>", self.on_trim_drag)
        self.canvas_trim.bind("<ButtonRelease-1>", self.on_trim_up)

        # Player Controls
        self.player_panel = ctk.CTkFrame(self.bottom_container, height=40)
        self.player_panel.pack(side="bottom", fill="x", padx=5, pady=2)

        self.btn_play = ctk.CTkButton(self.player_panel, text="▶ Play", width=80, command=self.toggle_play)
        self.btn_play.pack(side="left", padx=10, pady=5)

        self.timeline_slider = ctk.CTkSlider(self.player_panel, from_=0, to=100, command=self.on_timeline_slide)
        self.timeline_slider.set(0)
        self.timeline_slider.pack(side="left", expand=True, fill="x", padx=10, pady=5)

        self.lbl_time = ctk.CTkLabel(self.player_panel, text="0 / 0 Frames", font=("Arial", 11))
        self.lbl_time.pack(side="right", padx=10, pady=5)

        # Bindings
        self.canvas_before.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas_before.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas_before.bind("<ButtonRelease-1>", self.on_mouse_up)

        self.bind_all("<Control-z>", lambda event: self.undo_selection())
        self.bind_all("<Control-s>", lambda event: self.start_export())
        self.bind_all("<space>", lambda event: self.toggle_play())
        self.bind_all("<r>", lambda event: self.clear_all_boxes())
        self.bind_all("<o>", lambda event: self.open_video())

    def update_mode_info(self):
        self.clear_all_boxes()
        self.refresh_display()

    def open_video(self):
        self.file_path = filedialog.askopenfilename(filetypes=[("Video Files", "*.mp4;*.mov;*.avi;*.mkv")])
        if not self.file_path:
            return

        if self.cap:
            self.cap.release()

        self.cap = cv2.VideoCapture(self.file_path)
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.original_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.original_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        self.current_frame_idx = 0
        self.timeline_slider.configure(to=self.total_frames - 1)
        self.clear_all_boxes()
        self.load_frame_at(0)

        threading.Thread(target=self.generate_filmstrip, daemon=True).start()

    def generate_filmstrip(self):
        cap_thumb = cv2.VideoCapture(self.file_path)
        num_thumbs = 15
        step = max(1, self.total_frames // num_thumbs)
        
        strip_images = []
        for i in range(num_thumbs):
            cap_thumb.set(cv2.CAP_PROP_POS_FRAMES, i * step)
            ret, frame = cap_thumb.read()
            if ret:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb).resize((50, self.strip_h))
                strip_images.append(img)
        cap_thumb.release()

        if strip_images:
            self.strip_w = sum(im.width for im in strip_images)
            combined = Image.new('RGB', (self.strip_w, self.strip_h))
            x_offset = 0
            for im in strip_images:
                combined.paste(im, (x_offset, 0))
                x_offset += im.width

            self.tk_strip = ImageTk.PhotoImage(combined)
            self.trim_start_x = 0
            self.trim_end_x = self.strip_w
            self.draw_trim_ui()
            self.lbl_status.configure(text="Video Loaded! Drag Yellow Handles to Trim.")

    def draw_trim_ui(self):
        self.canvas_trim.config(width=self.strip_w)
        self.canvas_trim.delete("all")
        if hasattr(self, 'tk_strip'):
            self.canvas_trim.create_image(0, 0, anchor="nw", image=self.tk_strip)

        self.canvas_trim.create_rectangle(0, 0, self.trim_start_x, self.strip_h, fill="#000000", stipple="gray50", width=0)
        self.canvas_trim.create_rectangle(self.trim_end_x, 0, self.strip_w, self.strip_h, fill="#000000", stipple="gray50", width=0)

        self.canvas_trim.create_rectangle(self.trim_start_x, 0, self.trim_end_x, self.strip_h, outline="#ffcc00", width=3)
        self.canvas_trim.create_rectangle(self.trim_start_x, 0, self.trim_start_x + 10, self.strip_h, fill="#ffcc00", outline="")
        self.canvas_trim.create_line(self.trim_start_x + 5, 15, self.trim_start_x + 5, 40, fill="black", width=2)
        self.canvas_trim.create_rectangle(self.trim_end_x - 10, 0, self.trim_end_x, self.strip_h, fill="#ffcc00", outline="")
        self.canvas_trim.create_line(self.trim_end_x - 5, 15, self.trim_end_x - 5, 40, fill="black", width=2)

        f_start = int((self.trim_start_x / self.strip_w) * self.total_frames)
        f_end = int((self.trim_end_x / self.strip_w) * self.total_frames)
        f_start = max(0, min(self.total_frames - 1, f_start))
        f_end = max(0, min(self.total_frames - 1, f_end))
        dur = max(0, (f_end - f_start) / self.fps)
        self.lbl_trim_info.configure(text=f"✂️ Trim Duration: {dur:.1f}s ({f_start}-{f_end} Frames)")

    def on_trim_down(self, event):
        x = event.x
        if abs(x - self.trim_start_x) <= 15:
            self.active_trim_handle = 'start'
        elif abs(x - self.trim_end_x) <= 15:
            self.active_trim_handle = 'end'
        else:
            self.active_trim_handle = 'scrub'
            ratio = max(0, min(1, x / self.strip_w))
            self.load_frame_at(int(ratio * self.total_frames))

    def on_trim_drag(self, event):
        x = max(0, min(self.strip_w, event.x))
        if self.active_trim_handle == 'start':
            if x < self.trim_end_x - 20:
                self.trim_start_x = x
                ratio = self.trim_start_x / self.strip_w
                self.load_frame_at(int(ratio * self.total_frames))
        elif self.active_trim_handle == 'end':
            if x > self.trim_start_x + 20:
                self.trim_end_x = x
                ratio = self.trim_end_x / self.strip_w
                self.load_frame_at(int(ratio * self.total_frames))
        elif self.active_trim_handle == 'scrub':
            ratio = max(0, min(1, x / self.strip_w))
            self.load_frame_at(int(ratio * self.total_frames))
        self.draw_trim_ui()

    def on_trim_up(self, event):
        self.active_trim_handle = None

    def load_frame_at(self, frame_num):
        if not self.cap:
            return
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = self.cap.read()
        if ret:
            self.current_frame_idx = frame_num
            self.current_frame_bgr = frame
            self.timeline_slider.set(frame_num)
            self.lbl_time.configure(text=f"{frame_num} / {self.total_frames} Frames")
            self.refresh_display()

    def clean_frame_fast(self, frame_bgr, transformed_boxes):
        cleaned = frame_bgr.copy()
        for (x1, y1, x2, y2) in transformed_boxes:
            roi = cleaned[y1:y2, x1:x2]
            if roi.size == 0:
                continue

            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
            sat = hsv[:, :, 1]

            _, mask_bright = cv2.threshold(gray, 140, 255, cv2.THRESH_BINARY)
            _, mask_sat = cv2.threshold(sat, 75, 255, cv2.THRESH_BINARY)
            combined_mask = cv2.bitwise_or(mask_bright, mask_sat)

            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            dilated_mask = cv2.dilate(combined_mask, kernel, iterations=2)

            if np.sum(dilated_mask) > 0:
                cleaned[y1:y2, x1:x2] = cv2.inpaint(roi, dilated_mask, inpaintRadius=3, flags=cv2.INPAINT_TELEA)

        gaussian = cv2.GaussianBlur(cleaned, (0, 0), 1.5)
        enhanced = cv2.addWeighted(cleaned, 1.2, gaussian, -0.2, 0)
        return enhanced

    def refresh_display(self):
        if self.current_frame_bgr is None:
            return

        frame_before_rgb = cv2.cvtColor(self.current_frame_bgr, cv2.COLOR_BGR2RGB)
        pil_before = Image.fromarray(frame_before_rgb)
        pil_before.thumbnail((450, 480))

        self.scale_x = self.original_w / pil_before.width
        self.scale_y = self.original_h / pil_before.height

        self.tk_before = ImageTk.PhotoImage(pil_before)
        self.canvas_before.config(width=pil_before.width, height=pil_before.height)
        self.canvas_before.delete("all")
        self.canvas_before.create_image(0, 0, anchor="nw", image=self.tk_before)

        outline_color = "#00ff00" if self.mode.get() == "crop" else "red"
        s = self.handle_size
        for box in self.boxes:
            x1, y1, x2, y2 = box['coords']
            min_x, max_x = min(x1, x2), max(x1, x2)
            min_y, max_y = min(y1, y2), max(y1, y2)
            self.canvas_before.create_rectangle(min_x, min_y, max_x, max_y, outline=outline_color, width=2)
            pts = [(min_x, min_y), (max_x, min_y), (max_x, max_y), (min_x, max_y)]
            for px, py in pts:
                self.canvas_before.create_rectangle(px - s, py - s, px + s, py + s, fill="white", outline="black")

        frame_after_bgr = self.current_frame_bgr.copy()
        if self.boxes:
            action_mode = self.mode.get()
            transformed_boxes = []
            for b in self.boxes:
                bx1, by1, bx2, by2 = b['coords']
                x1 = max(0, int(min(bx1, bx2) * self.scale_x))
                y1 = max(0, int(min(by1, by2) * self.scale_y))
                x2 = min(self.original_w, int(max(bx1, bx2) * self.scale_x))
                y2 = min(self.original_h, int(max(by1, by2) * self.scale_y))
                transformed_boxes.append((x1, y1, x2, y2))

            if action_mode == "crop" and len(transformed_boxes) > 0:
                x1, y1, x2, y2 = transformed_boxes[0]
                if x2 > x1 and y2 > y1:
                    frame_after_bgr = frame_after_bgr[y1:y2, x1:x2]
            else:
                frame_after_bgr = self.clean_frame_fast(frame_after_bgr, transformed_boxes)

        if frame_after_bgr.size > 0:
            frame_after_rgb = cv2.cvtColor(frame_after_bgr, cv2.COLOR_BGR2RGB)
            pil_after = Image.fromarray(frame_after_rgb)
            pil_after.thumbnail((450, 480))

            self.tk_after = ImageTk.PhotoImage(pil_after)
            self.canvas_after.config(width=pil_after.width, height=pil_after.height)
            self.canvas_after.delete("all")
            self.canvas_after.create_image(0, 0, anchor="nw", image=self.tk_after)

    def toggle_play(self):
        if not self.cap:
            return
        self.is_playing = not self.is_playing
        self.btn_play.configure(text="⏸ Pause" if self.is_playing else "▶ Play")
        if self.is_playing:
            threading.Thread(target=self.play_loop, daemon=True).start()

    def play_loop(self):
        f_end = int((self.trim_end_x / self.strip_w) * self.total_frames)
        while self.is_playing and self.current_frame_idx < f_end:
            self.current_frame_idx += 1
            self.load_frame_at(self.current_frame_idx)
            time.sleep(1 / self.fps)
        self.is_playing = False
        self.btn_play.configure(text="▶ Play")

    def on_timeline_slide(self, value):
        if self.is_playing:
            self.toggle_play()
        self.load_frame_at(int(value))

    def on_mouse_down(self, event):
        self.drag_start_x, self.drag_start_y = event.x, event.y
        self.selected_box_idx = None
        self.active_handle = None
        s = self.handle_size + 4

        for i, box in enumerate(self.boxes):
            x1, y1, x2, y2 = box['coords']
            min_x, max_x = min(x1, x2), max(x1, x2)
            min_y, max_y = min(y1, y2), max(y1, y2)
            pts = {'tl': (min_x, min_y), 'tr': (max_x, min_y), 'br': (max_x, max_y), 'bl': (min_x, max_y)}

            for handle_name, (hx, hy) in pts.items():
                if abs(event.x - hx) <= s and abs(event.y - hy) <= s:
                    self.selected_box_idx = i
                    self.active_handle = handle_name
                    box['coords'] = [min_x, min_y, max_x, max_y]
                    return

            if min_x <= event.x <= max_x and min_y <= event.y <= max_y:
                self.selected_box_idx = i
                self.active_handle = 'move'
                box['coords'] = [min_x, min_y, max_x, max_y]
                return

        if self.mode.get() == "crop" and len(self.boxes) >= 1:
            self.clear_all_boxes()

        self.boxes.append({'coords': [event.x, event.y, event.x, event.y]})
        self.selected_box_idx = len(self.boxes) - 1
        self.active_handle = 'draw'

    def on_mouse_drag(self, event):
        if self.selected_box_idx is None:
            return
        box = self.boxes[self.selected_box_idx]
        x1, y1, x2, y2 = box['coords']

        if self.active_handle == 'move':
            dx = event.x - self.drag_start_x
            dy = event.y - self.drag_start_y
            box['coords'] = [x1 + dx, y1 + dy, x2 + dx, y2 + dy]
            self.drag_start_x, self.drag_start_y = event.x, event.y
        elif self.active_handle == 'draw':
            box['coords'][2], box['coords'][3] = event.x, event.y
        elif self.active_handle == 'tl':
            box['coords'][0], box['coords'][1] = event.x, event.y
        elif self.active_handle == 'tr':
            box['coords'][2], box['coords'][1] = event.x, event.y
        elif self.active_handle == 'br':
            box['coords'][2], box['coords'][3] = event.x, event.y
        elif self.active_handle == 'bl':
            box['coords'][0], box['coords'][3] = event.x, event.y

        self.refresh_display()

    def on_mouse_up(self, event):
        if self.selected_box_idx is not None and self.selected_box_idx < len(self.boxes):
            box = self.boxes[self.selected_box_idx]
            x1, y1, x2, y2 = box['coords']
            box['coords'] = [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]
        self.active_handle = None
        self.selected_box_idx = None
        self.refresh_display()

    def undo_selection(self):
        if self.boxes:
            self.boxes.pop()
            self.refresh_display()

    def clear_all_boxes(self):
        self.boxes.clear()
        self.refresh_display()

    def start_export(self):
        if not self.file_path or not self.boxes:
            messagebox.showwarning("Warning", "කරුණාකර Box එකක් තෝරන්න.")
            return

        save_path = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4 Video", "*.mp4")])
        if not save_path:
            return

        threading.Thread(target=self.export_thread, args=(save_path,), daemon=True).start()

    def export_thread(self, save_path):
        self.btn_process.configure(state="disabled")
        self.btn_open.configure(state="disabled")
        self.lbl_status.configure(text="⚡ Processing Video Frames...")

        temp_dir = tempfile.gettempdir()
        temp_video = os.path.join(temp_dir, f"temp_clean_{int(time.time())}.mp4")

        try:
            transformed_boxes = []
            for b in self.boxes:
                bx1, by1, bx2, by2 = b['coords']
                x1 = max(0, int(min(bx1, bx2) * self.scale_x))
                y1 = max(0, int(min(by1, by2) * self.scale_y))
                x2 = min(self.original_w, int(max(bx1, bx2) * self.scale_x))
                y2 = min(self.original_h, int(max(by1, by2) * self.scale_y))
                transformed_boxes.append((x1, y1, x2, y2))

            f_start = int((self.trim_start_x / self.strip_w) * self.total_frames)
            f_end = int((self.trim_end_x / self.strip_w) * self.total_frames)
            f_start = max(0, min(self.total_frames - 1, f_start))
            f_end = max(0, min(self.total_frames - 1, f_end))

            cap_export = cv2.VideoCapture(self.file_path)
            cap_export.set(cv2.CAP_PROP_POS_FRAMES, f_start)
            
            total_export_frames = max(1, f_end - f_start + 1)
            action_mode = self.mode.get()
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')

            if action_mode == "crop":
                x1, y1, x2, y2 = transformed_boxes[0]
                out = cv2.VideoWriter(temp_video, fourcc, self.fps, (x2 - x1, y2 - y1))
            else:
                out = cv2.VideoWriter(temp_video, fourcc, self.fps, (self.original_w, self.original_h))

            frame_count = 0
            current_f = f_start
            while cap_export.isOpened() and current_f <= f_end:
                ret, frame = cap_export.read()
                if not ret:
                    break

                if action_mode == "crop":
                    cropped = frame[y1:y2, x1:x2]
                    gaussian = cv2.GaussianBlur(cropped, (0, 0), 1.5)
                    processed = cv2.addWeighted(cropped, 1.2, gaussian, -0.2, 0)
                else:
                    processed = self.clean_frame_fast(frame, transformed_boxes)

                out.write(processed)
                frame_count += 1
                current_f += 1
                if frame_count % 10 == 0:
                    self.progress_bar.set((frame_count / total_export_frames) * 0.8)

            cap_export.release()
            out.release()

            # Audio Sync Phase
            self.lbl_status.configure(text="🔊 Processing Crystal Clear Audio...")
            start_sec = f_start / self.fps
            end_sec = f_end / self.fps

            saved_with_audio = False
            try:
                original_clip = VideoFileClip(self.file_path)
                if original_clip.audio is not None:
                    audio_sub = original_clip.audio.subclipped(start_sec, end_sec)
                    processed_clip = VideoFileClip(temp_video)
                    final_clip = processed_clip.with_audio(audio_sub)
                    final_clip.write_videofile(
                        save_path, 
                        codec="libx264", 
                        audio_codec="aac", 
                        audio_bitrate="320k", 
                        audio_fps=44100, 
                        preset="fast",
                        logger=None
                    )
                    original_clip.close()
                    processed_clip.close()
                    final_clip.close()
                    saved_with_audio = True
            except Exception:
                saved_with_audio = False

            # Audio Fail-Safe Fallback
            if not saved_with_audio:
                if os.path.exists(save_path):
                    os.remove(save_path)
                shutil.copy2(temp_video, save_path)

            if os.path.exists(temp_video):
                try:
                    os.remove(temp_video)
                except Exception:
                    pass

            self.progress_bar.set(1.0)
            self.lbl_status.configure(text="Video Saved Successfully!")
            self.btn_process.configure(state="normal")
            self.btn_open.configure(state="normal")
            messagebox.showinfo("Success", "HD Video එක සාර්ථකව Save විය!")

        except Exception as main_err:
            self.lbl_status.configure(text="Export Failed!")
            self.btn_process.configure(state="normal")
            self.btn_open.configure(state="normal")
            messagebox.showerror("Export Error", f"Save කිරීමේදී දෝෂයක් ඇති විය:\n{str(main_err)}")

if __name__ == "__main__":
    app = FacebookStyleVideoStudio()
    app.mainloop()