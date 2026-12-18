<<<<<<< HEAD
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
=======
import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk
import yt_dlp
import imageio_ffmpeg


def get_ffmpeg_path():
    """වෙනත් පරිගණකයක වුවද error රහිතව ධාවනය වීමට ffmpeg binary එක සොයාගැනීම"""
    try:
        if getattr(sys, "frozen", False):
            base_path = sys._MEIPASS
            bundled_ffmpeg = os.path.join(base_path, "ffmpeg.exe")
            if os.path.exists(bundled_ffmpeg):
                return bundled_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def get_cookie_file():
    """Project folder එකේ තිබෙන cookie file එක සොයාගැනීම"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for name in ("cookies.txt", "www.tiktok.com_cookies.txt"):
        candidate = os.path.join(base_dir, name)
        if os.path.exists(candidate):
            return candidate
    return None


def open_downloads_folder():
    """Downloads ෆෝල්ඩරය විවෘත කිරීම"""
    downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
    if os.path.exists(downloads_path):
        os.startfile(downloads_path)
    else:
        messagebox.showinfo("Info", "Downloads ෆෝල්ඩරය සොයාගත නොහැක.")


def download_video(event=None):
    if str(btn_download["state"]) == "disabled":
        return

    url = url_entry.get().strip()
    if not url:
        messagebox.showerror("Error", "කරුණාකර වීඩියෝ Link එක ඇතුළත් කරන්න!")
        return

    btn_download.config(state="disabled")
    progress_bar.start(10)

    file_type = format_var.get()
    lbl_status.config(text=f"Status: සුපිරි වේගයකින් {file_type.upper()} බාගත වෙමින් පවතී...")

    def run():
        try:
            ffmpeg_path = get_ffmpeg_path()
            save_path = os.path.join(os.path.expanduser("~"), "Downloads", "%(title)s.%(ext)s")

            ydl_opts = {
                "outtmpl": save_path,
                "ffmpeg_location": ffmpeg_path,
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
                "concurrent_fragment_downloads": 5,
            }

            cookie_file = get_cookie_file()
            if cookie_file:
                ydl_opts["cookiefile"] = cookie_file

            if file_type == "mp4":
                ydl_opts["format"] = (
                    "bestvideo[vcodec^=avc1]+bestaudio[ext=m4a]/"
                    "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
                )
                ydl_opts["merge_output_format"] = "mp4"
                ydl_opts["postprocessor_args"] = ["-movflags", "faststart"]
            else:
                ydl_opts["format"] = "bestaudio/best"
                ydl_opts["postprocessors"] = [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ]

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            progress_bar.stop()
            lbl_status.config(text="Status: බාගත වීම සාර්ථකයි! (No Lag / High Quality)")
            messagebox.showinfo(
                "Success",
                f"ඔබගේ {file_type.upper()} ගොනුව සාර්ථකව Downloads Folder එකට Save විය!",
            )
            url_entry.delete(0, tk.END)

        except Exception as e:
            progress_bar.stop()
            error_msg = str(e)
            if "Private video" in error_msg:
                error_msg = "මෙය Private වීඩියෝවකි. බාගත කළ නොහැක."
            messagebox.showerror("Error", f"බාගත කිරීම අසාර්ථක විය:\n{error_msg}")
            lbl_status.config(text="Status: Failed")
        finally:
            btn_download.config(state="normal")

    threading.Thread(target=run, daemon=True).start()


# --- UI Setup ---
root = tk.Tk()
root.title("All-in-One Social Video Downloader Pro")
root.geometry("650x380")
root.configure(bg="#0b0f19")
root.resizable(False, False)

tk.Label(
    root,
    text="⚡ All-in-One Video & Audio Downloader",
    font=("Segoe UI", 15, "bold"),
    fg="#38bdf8",
    bg="#0b0f19",
).pack(pady=12)

tk.Label(
    root,
    text="Supports: TikTok • YouTube • Instagram • Facebook • X (Twitter)",
    font=("Segoe UI", 9),
    fg="#94a3b8",
    bg="#0b0f19",
).pack(pady=2)

url_frame = tk.Frame(root, bg="#0b0f19")
url_frame.pack(pady=10, padx=20, fill="x")

url_entry = tk.Entry(
    url_frame,
    width=50,
    bg="#1e293b",
    fg="white",
    font=("Segoe UI", 11),
    insertbackground="white",
    relief="flat",
    highlightthickness=1,
    highlightbackground="#38bdf8",
)
url_entry.pack(ipady=6, fill="x")
url_entry.bind("<Return>", download_video)

format_var = tk.StringVar(value="mp4")
radio_frame = tk.Frame(root, bg="#0b0f19")
radio_frame.pack(pady=5)

style = ttk.Style(root)
style.configure("TRadiobutton", background="#0b0f19", foreground="#e2e8f0", font=("Segoe UI", 10, "bold"))

ttk.Radiobutton(radio_frame, text="🎬 MP4 (Video - HD/4K)", variable=format_var, value="mp4", style="TRadiobutton").pack(
    side="left", padx=10
)
ttk.Radiobutton(radio_frame, text="🎵 MP3 (Audio Only)", variable=format_var, value="mp3", style="TRadiobutton").pack(
    side="left", padx=10
)

progress_bar = ttk.Progressbar(root, orient="horizontal", mode="indeterminate", length=540)
progress_bar.pack(pady=10)

lbl_status = tk.Label(
    root,
    text="Status: Link එක Paste කර Download Button එක ඔබන්න.",
    fg="#a1a1aa",
    bg="#0b0f19",
    font=("Segoe UI", 9),
)
lbl_status.pack(pady=2)

btn_frame = tk.Frame(root, bg="#0b0f19")
btn_frame.pack(pady=15)

btn_download = tk.Button(
    btn_frame,
    text="⬇ FAST DOWNLOAD",
    bg="#0284c7",
    fg="white",
    activebackground="#0369a1",
    activeforeground="white",
    font=("Segoe UI", 11, "bold"),
    relief="flat",
    padx=20,
    pady=8,
    cursor="hand2",
    command=download_video,
)
btn_download.pack(side="left", padx=10)

btn_folder = tk.Button(
    btn_frame,
    text="📁 OPEN FOLDER",
    bg="#334155",
    fg="white",
    activebackground="#475569",
    activeforeground="white",
    font=("Segoe UI", 11, "bold"),
    relief="flat",
    padx=15,
    pady=8,
    cursor="hand2",
    command=open_downloads_folder,
)
btn_folder.pack(side="left", padx=10)

root.mainloop()