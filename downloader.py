import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import threading
import os
import sys

class YouTubeDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube to MP3 Downloader")
        self.root.geometry("500x350")
        self.root.resizable(False, False)

        # Get the directory where this script is located
        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.downloads_dir = os.path.join(self.script_dir, "downloads")
        self.ffmpeg_path = os.path.join(self.script_dir, "ffmpeg", "bin")

        # Create downloads folder if it doesn't exist
        os.makedirs(self.downloads_dir, exist_ok=True)

        self.setup_ui()

    def setup_ui(self):
        # Main frame with padding
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="YouTube to MP3 Downloader", font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 20))

        # URL input
        url_frame = ttk.Frame(main_frame)
        url_frame.pack(fill=tk.X, pady=(0, 15))

        ttk.Label(url_frame, text="YouTube URL (video or playlist):", font=("Segoe UI", 10)).pack(anchor=tk.W)
        self.url_entry = ttk.Entry(url_frame, width=60, font=("Segoe UI", 10))
        self.url_entry.pack(fill=tk.X, pady=(5, 0))

        # Folder name input
        folder_frame = ttk.Frame(main_frame)
        folder_frame.pack(fill=tk.X, pady=(0, 15))

        ttk.Label(folder_frame, text="Folder name (album/artist name):", font=("Segoe UI", 10)).pack(anchor=tk.W)
        self.folder_entry = ttk.Entry(folder_frame, width=60, font=("Segoe UI", 10))
        self.folder_entry.pack(fill=tk.X, pady=(5, 0))

        # Download button
        self.download_btn = ttk.Button(main_frame, text="Download", command=self.start_download)
        self.download_btn.pack(pady=(10, 15))

        # Progress/Status area
        status_frame = ttk.LabelFrame(main_frame, text="Status", padding="10")
        status_frame.pack(fill=tk.BOTH, expand=True)

        self.status_text = tk.Text(status_frame, height=8, width=50, font=("Consolas", 9), state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(status_frame, orient=tk.VERTICAL, command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=scrollbar.set)

        self.status_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def log_status(self, message):
        self.status_text.configure(state=tk.NORMAL)
        self.status_text.insert(tk.END, message + "\n")
        self.status_text.see(tk.END)
        self.status_text.configure(state=tk.DISABLED)
        self.root.update_idletasks()

    def start_download(self):
        url = self.url_entry.get().strip()
        folder_name = self.folder_entry.get().strip()

        if not url:
            messagebox.showerror("Error", "Please enter a YouTube URL")
            return

        if not folder_name:
            messagebox.showerror("Error", "Please enter a folder name")
            return

        # Sanitize folder name (remove invalid characters)
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            folder_name = folder_name.replace(char, '_')

        # Disable button during download
        self.download_btn.configure(state=tk.DISABLED)

        # Clear status
        self.status_text.configure(state=tk.NORMAL)
        self.status_text.delete(1.0, tk.END)
        self.status_text.configure(state=tk.DISABLED)

        # Run download in separate thread
        thread = threading.Thread(target=self.download, args=(url, folder_name))
        thread.daemon = True
        thread.start()

    def download(self, url, folder_name):
        output_path = os.path.join(self.downloads_dir, folder_name)
        os.makedirs(output_path, exist_ok=True)

        self.log_status(f"Downloading to: {output_path}")
        self.log_status("Starting download...")

        # Build yt-dlp command
        output_template = os.path.join(output_path, "%(title)s.%(ext)s")

        cmd = [
            sys.executable, "-m", "yt_dlp",
            "-x",  # Extract audio
            "--audio-format", "mp3",
            "--audio-quality", "0",  # Best quality
            "--ffmpeg-location", self.ffmpeg_path,
            "-o", output_template,
            "--no-playlist" if "list=" not in url else "--yes-playlist",
            url
        ]

        # If it's a playlist, use yes-playlist
        if "list=" in url:
            cmd = [
                sys.executable, "-m", "yt_dlp",
                "-x",
                "--audio-format", "mp3",
                "--audio-quality", "0",
                "--ffmpeg-location", self.ffmpeg_path,
                "-o", output_template,
                "--yes-playlist",
                url
            ]

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            )

            for line in process.stdout:
                line = line.strip()
                if line:
                    # Filter to show relevant info
                    if any(x in line.lower() for x in ['download', 'extract', 'deleting', '[youtube]', 'destination', 'error', 'warning']):
                        self.log_status(line[:80])  # Truncate long lines

            process.wait()

            if process.returncode == 0:
                self.log_status("\nDownload completed successfully!")
                messagebox.showinfo("Success", f"Download completed!\nSaved to: {output_path}")
            else:
                self.log_status("\nDownload failed!")
                messagebox.showerror("Error", "Download failed. Check the status log for details.")

        except FileNotFoundError:
            self.log_status("Error: yt-dlp not found!")
            self.log_status("Please install it with: pip install yt-dlp")
            messagebox.showerror("Error", "yt-dlp not found!\n\nPlease install it by running:\npip install yt-dlp")

        except Exception as e:
            self.log_status(f"Error: {str(e)}")
            messagebox.showerror("Error", f"An error occurred: {str(e)}")

        finally:
            # Re-enable button
            self.root.after(0, lambda: self.download_btn.configure(state=tk.NORMAL))


def main():
    root = tk.Tk()
    app = YouTubeDownloader(root)
    root.mainloop()


if __name__ == "__main__":
    main()
