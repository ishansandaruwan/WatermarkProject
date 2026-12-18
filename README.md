# All-in-One Social Video & Audio Downloader

A desktop GUI downloader built with **Python**, **Tkinter**, **yt-dlp**, and **imageio-ffmpeg** for downloading MP4 videos and MP3 audio from supported platforms, using a file-based cookie fallback (`cookiefile`) to avoid browser DPAPI decryption errors.

## Features

- **GUI (Tkinter):** Simple desktop interface with MP4 and MP3 selection, progress indicator, and a quick **Downloads** folder shortcut.
- **FFmpeg Auto-Detection:** Resolves bundled FFmpeg in frozen builds or falls back to `imageio-ffmpeg` / system `ffmpeg`.
- **Cookie File Fallback:** Checks for `cookies.txt` or `www.tiktok.com_cookies.txt` in the project directory instead of decrypting Chrome/Edge databases directly.
- **Audio Extraction:** Converts audio-only downloads to 192 kbps MP3 via FFmpeg.

## Project Structure

```text
WatermarkProject/
├── desktop_app.py              # All-in-One Downloader GUI
├── ai_video_bot.py             # Separate CustomTkinter video editor/remover script
├── app.py                      # Additional project script
├── requirements.txt
├── .gitignore
└── README.md
