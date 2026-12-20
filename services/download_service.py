import os
import uuid
import json
import queue
import threading
import yt_dlp

# Characters that are illegal in Windows filenames, plus path separators --
# a folder name typed in the UI must never escape the downloads directory.
_ILLEGAL = '<>:"/\\|?*'

FFMPEG_MISSING_MESSAGE = (
    'ffmpeg was not found, so audio cannot be converted to MP3. '
    'Install it (macOS: brew install ffmpeg | Windows: winget install Gyan.FFmpeg | '
    'Linux: sudo apt install ffmpeg), then restart the app. '
    'If it is already installed, set its full path on the Settings page.'
)


def _sanitize_folder(name):
    """Reduce a user-typed album name to a single safe directory component."""
    if not name:
        return ''
    name = ''.join(c for c in name if c not in _ILLEGAL and ord(c) >= 32)
    name = name.strip(' .')  # trailing dots/spaces are invalid on Windows
    if name in ('', '.', '..'):
        return ''
    return name


SIGN_IN_REQUIRED_MESSAGE = (
    'YouTube requires a signed-in account for this video (age-restricted or '
    '"confirm you\'re not a bot"). Open Settings > YouTube sign-in and either pick '
    'the browser you are logged into YouTube with (works on Mac: Safari/Chrome/Firefox) '
    'or point it at an exported cookies.txt file (needed on Windows Chrome/Edge).'
)

# Phrases yt-dlp uses when YouTube refuses to serve a video without a login.
_SIGN_IN_MARKERS = (
    'sign in to confirm',        # age gate and "not a bot" check
    'age-restricted',
    'inappropriate for some users',
    'use --cookies',
)


def _needs_sign_in(exc):
    msg = str(exc).lower()
    return any(m in msg for m in _SIGN_IN_MARKERS)


def cookie_opts(cfg):
    """yt-dlp options that attach the user's YouTube login, or {} if none set."""
    if cfg.get('COOKIES_FILE'):
        return {'cookiefile': cfg['COOKIES_FILE']}
    if cfg.get('COOKIES_FROM_BROWSER'):
        return {'cookiesfrombrowser': (cfg['COOKIES_FROM_BROWSER'],)}
    return {}


class DownloadManager:
    def __init__(self, config_provider):
        # A callable returning the live config, so changing the download
        # directory or ffmpeg path in Settings takes effect on the next job
        # rather than requiring a restart.
        self._config_provider = config_provider
        self.jobs = {}  # job_id -> job dict
        self.job_queues = {}  # job_id -> queue.Queue for SSE
        self._worker_thread = None
        self._work_queue = queue.Queue()
        self._start_worker()

    @property
    def ffmpeg_path(self):
        return self._config_provider()['FFMPEG_PATH']

    @property
    def downloads_dir(self):
        return self._config_provider()['DOWNLOADS_DIR']

    def _start_worker(self):
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()

    def _worker(self):
        while True:
            job_id = self._work_queue.get()
            job = self.jobs.get(job_id)
            if not job:
                continue

            job['status'] = 'downloading'
            self._send_event(job_id, {'status': 'downloading', 'message': 'Starting download...'})

            try:
                # Without ffmpeg, yt-dlp still downloads the raw audio and only
                # then fails to convert it, leaving a folder of .m4a/.webm files.
                # Refuse up front so that never happens silently.
                if not self.ffmpeg_path:
                    raise RuntimeError(FFMPEG_MISSING_MESSAGE)

                url = job['url']
                folder = _sanitize_folder(job['folder_name'])
                output_folder = os.path.join(self.downloads_dir, folder) if folder else self.downloads_dir
                os.makedirs(output_folder, exist_ok=True)

                # Check if playlist
                if 'playlist' in url or 'list=' in url:
                    self._download_playlist(job_id, url, output_folder)
                else:
                    self._download_single(job_id, url, output_folder)

                job['status'] = 'complete'
                self._send_event(job_id, {'status': 'complete', 'message': 'Download complete!'})
            except Exception as e:
                job['status'] = 'failed'
                self._send_event(job_id, {'status': 'failed', 'message': str(e)})

    def _download_single(self, job_id, url, output_folder):
        def progress_hook(d):
            if d['status'] == 'downloading':
                total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
                downloaded = d.get('downloaded_bytes', 0)
                pct = (downloaded / total * 100) if total else 0
                self._send_event(job_id, {
                    'status': 'downloading',
                    'percent': round(pct, 1),
                    'speed': d.get('_speed_str', ''),
                    'eta': d.get('_eta_str', ''),
                    'message': f"Downloading... {pct:.1f}%",
                })
            elif d['status'] == 'finished':
                self._send_event(job_id, {
                    'status': 'processing',
                    'message': 'Converting to MP3...',
                    'percent': 100,
                })

        opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(output_folder, '%(title)s.%(ext)s'),
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'quiet': True,
            'noplaylist': True,
            'progress_hooks': [progress_hook],
            # YouTube now requires a JavaScript runtime (deno or node) to solve
            # the signature / n challenges. Without one, most audio formats come
            # back with no URL -- YouTube's "SABR-only" experiment -- and the
            # download fails with "Requested format is not available". Enable
            # both runtimes and let yt-dlp choose player clients: pinning
            # 'android' was the old workaround and is now exactly what SABR
            # breaks ("Some android client ... formats have been skipped").
            'js_runtimes': {'deno': {}, 'node': {}},
            # Lets yt-dlp fetch its EJS challenge-solver script; without it the
            # n-signature goes unsolved and media requests return HTTP 403.
            'remote_components': ['ejs:github'],
            'nocheckcertificate': True,
        }

        # Only pin a location when we found one; otherwise let yt-dlp search PATH.
        ffmpeg_path = self.ffmpeg_path
        if ffmpeg_path:
            opts['ffmpeg_location'] = ffmpeg_path

        # Anonymous first: the login is only attached when YouTube insists,
        # which keeps the account out of ordinary downloads.
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            return
        except yt_dlp.utils.DownloadError as exc:
            if not _needs_sign_in(exc):
                raise
            # Re-read live (not the startup snapshot) so a login added after
            # the app started is picked up without a restart.
            import config
            auth = cookie_opts(config.resolve_cookies())
            if not auth:
                raise RuntimeError(SIGN_IN_REQUIRED_MESSAGE) from exc

        self._send_event(job_id, {'status': 'downloading',
                                  'message': 'Video needs sign-in - retrying with your YouTube login...'})
        try:
            with yt_dlp.YoutubeDL({**opts, **auth}) as ydl:
                ydl.download([url])
        except yt_dlp.utils.DownloadError as exc:
            if _needs_sign_in(exc):
                raise RuntimeError(
                    'Still blocked after signing in. Your saved login may have expired '
                    '(re-export cookies.txt), or the account is not age-verified. '
                    f'Details: {exc}') from exc
            raise

    def _download_playlist(self, job_id, url, output_folder):
        # First extract playlist info
        self._send_event(job_id, {'status': 'downloading', 'message': 'Fetching playlist info...'})

        extract_opts = {
            'extract_flat': 'in_playlist',
            'dump_single_json': True,
            'quiet': True,
            'js_runtimes': {'deno': {}, 'node': {}},
            # Lets yt-dlp fetch its EJS challenge-solver script; without it the
            # n-signature goes unsolved and media requests return HTTP 403.
            'remote_components': ['ejs:github'],
        }

        with yt_dlp.YoutubeDL(extract_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            entries = info.get('entries', [])

        total = len(entries)
        self._send_event(job_id, {
            'status': 'downloading',
            'message': f'Found {total} songs. Starting download...',
            'total_songs': total,
        })

        failed = []
        last_error = ''
        for idx, entry in enumerate(entries, start=1):
            video_url = f"https://www.youtube.com/watch?v={entry['id']}"
            title = entry.get('title', f'Song {idx}')
            self._send_event(job_id, {
                'status': 'downloading',
                'message': f'Downloading {idx}/{total}: {title}',
                'current_song': idx,
                'total_songs': total,
                'percent': round((idx - 1) / total * 100, 1),
            })

            try:
                self._download_single(job_id, video_url, output_folder)
            except Exception as e:
                failed.append(title)
                last_error = str(e)
                self._send_event(job_id, {
                    'status': 'downloading',
                    'message': f'Error with {title}: {e}. Skipping...',
                })

        # Report what actually happened. Previously every track could fail and
        # the job still ended with "Download complete!".
        if failed and len(failed) == total:
            raise RuntimeError(f'All {total} tracks failed. Last error: {last_error}')
        if failed:
            self._send_event(job_id, {
                'status': 'downloading',
                'message': f'{len(failed)} of {total} tracks failed: {", ".join(failed[:5])}'
                           + (' ...' if len(failed) > 5 else ''),
            })
        return failed

    def _send_event(self, job_id, data):
        q = self.job_queues.get(job_id)
        if q:
            q.put(data)

    def submit(self, url, folder_name):
        job_id = str(uuid.uuid4())[:8]
        self.jobs[job_id] = {
            'id': job_id,
            'url': url,
            'folder_name': folder_name,
            'status': 'queued',
        }
        self.job_queues[job_id] = queue.Queue()
        self._work_queue.put(job_id)
        return job_id

    def get_stream(self, job_id):
        q = self.job_queues.get(job_id)
        if not q:
            return

        while True:
            try:
                data = q.get(timeout=30)
                yield f"data: {json.dumps(data)}\n\n"
                if data.get('status') in ('complete', 'failed'):
                    break
            except queue.Empty:
                yield f"data: {json.dumps({'status': 'heartbeat'})}\n\n"

    def get_jobs(self):
        return list(self.jobs.values())
