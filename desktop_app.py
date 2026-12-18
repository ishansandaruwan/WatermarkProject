import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk
import yt_dlp
import imageio_ffmpeg


def get_ffmpeg_path():
    """Locate the FFmpeg binary so it runs without errors on any PC."""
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
    """Locate the cookie file in the project directory."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for name in ("cookies.txt", "www.tiktok.com_cookies.txt"):
        candidate = os.path.join(base_dir, name)
        if os.path.exists(candidate):
            return candidate
    return None


def open_downloads_folder():
    """Open the Downloads folder."""
    downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
    if os.path.exists(downloads_path):
        os.startfile(downloads_path)
    else:
        messagebox.showinfo("Information", "The Downloads folder could not be found.")


def download_video(event=None):
    # Prevent duplicate downloads while a download is already in progress.
    if str(btn_download["state"]) == "disabled":
        return

    url = url_entry.get().strip()
    if not url:
        messagebox.showerror("Error", "Please enter a video URL!")
        return

    btn_download.config(state="disabled")
    progress_bar.start(10)

    file_type = format_var.get()
    lbl_status.config(text=f"Status: Downloading {file_type.upper()} at high speed...")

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
            lbl_status.config(text="Status: Download completed successfully! (No Lag / High Quality)")
            messagebox.showinfo(
                "Success",
                f"Your {file_type.upper()} file has been successfully saved to the Downloads folder!",
            )
            url_entry.delete(0, tk.END)

        except Exception as e:
            progress_bar.stop()
            error_msg = str(e)
            if "Private video" in error_msg:
                error_msg = "This is a private video and cannot be downloaded."
            messagebox.showerror("Error", f"Download failed:\n{error_msg}")
            lbl_status.config(text="Status: Failed")
        finally:
            btn_download.config(state="normal")

    threading.Thread(target=run, daemon=True).start()


# --- User Interface Setup ---
root = tk.Tk()
root.title("All-in-One Social Video Downloader Pro | Ishan_Dew")
root.geometry("650x410")
root.configure(bg="#0b0f19")
root.resizable(False, False)

tk.Label(
    root,
    text="⚡ All-in-One Video & Audio Downloader — Ishan_Dew",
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
    text="Status: Paste a video URL and click the Download button.",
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

tk.Label(
    root,
    text="Created by Ishan_Dew",
    fg="#38bdf8",
    bg="#0b0f19",
    font=("Segoe UI", 10, "bold"),
).pack(side="bottom", pady=8)

root.mainloop()