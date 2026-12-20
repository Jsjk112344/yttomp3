"""Runtime configuration.

Paths are resolved in this order (first hit wins):
  1. Environment variables (or a .env file next to this module)
  2. instance/settings.json  -- written by the in-app Settings page
  3. Sensible per-platform defaults

This is what makes the project portable: nothing below assumes Windows,
and nothing assumes the repo lives at any particular path.
"""

import json
import os
import shutil
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')
SETTINGS_FILE = os.path.join(INSTANCE_DIR, 'settings.json')

# Keys the Settings page is allowed to persist.
OVERRIDABLE = ('DOWNLOADS_DIR', 'IMAGES_DIR', 'FFMPEG_PATH',
               'COOKIES_FILE', 'COOKIES_FROM_BROWSER')

# Browsers yt-dlp can read YouTube sign-in cookies from.
COOKIE_BROWSERS = ('safari', 'chrome', 'firefox', 'edge', 'brave', 'chromium', 'opera', 'vivaldi', 'whale')


def _load_dotenv():
    """Minimal .env reader. Avoids a python-dotenv dependency.

    Existing environment variables always win, so `DOWNLOADS_DIR=... flask run`
    still overrides the file.
    """
    path = os.path.join(BASE_DIR, '.env')
    if not os.path.isfile(path):
        return
    with open(path, 'r', encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def load_settings():
    """Read persisted settings written by the Settings page."""
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(values):
    """Persist a subset of settings. Returns the full saved dict."""
    os.makedirs(INSTANCE_DIR, exist_ok=True)
    current = load_settings()
    for key in OVERRIDABLE:
        if key in values:
            value = (values[key] or '').strip()
            if value:
                current[key] = value
            else:
                current.pop(key, None)  # blank = fall back to the default
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as fh:
        json.dump(current, fh, indent=2)
    return current


def find_ffmpeg():
    """Locate an ffmpeg binary on this machine.

    Preference order: explicit env var, ffmpeg on PATH, then the copy bundled
    in the repo. Returns None when nothing is found -- callers surface that as
    a setup warning rather than crashing at import time.
    """
    explicit = os.environ.get('FFMPEG_PATH') or load_settings().get('FFMPEG_PATH')
    if explicit and os.path.isfile(explicit):
        return explicit

    on_path = shutil.which('ffmpeg')
    if on_path:
        return on_path

    exe = 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg'
    candidates = [
        os.path.join(BASE_DIR, 'ffmpeg', 'bin', exe),
        os.path.join(BASE_DIR, 'ffmpeg', exe),
    ]

    # Homebrew and friends are frequently absent from PATH when the app is
    # launched from an IDE or Finder rather than a login shell, so check the
    # standard install locations directly.
    if sys.platform == 'darwin':
        candidates += [
            '/opt/homebrew/bin/ffmpeg',   # Apple Silicon
            '/usr/local/bin/ffmpeg',      # Intel
            '/opt/local/bin/ffmpeg',      # MacPorts
        ]
    elif sys.platform.startswith('linux'):
        candidates += [
            '/usr/bin/ffmpeg',
            '/usr/local/bin/ffmpeg',
            '/snap/bin/ffmpeg',
            '/var/lib/flatpak/exports/bin/ffmpeg',
        ]

    for candidate in candidates:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate

    return None


def _resolve(key, default):
    """Env var > persisted setting > default, expanded to an absolute path."""
    value = os.environ.get(key) or load_settings().get(key) or default
    return os.path.abspath(os.path.expanduser(os.path.expandvars(value)))


def resolve_paths():
    """Return the current DOWNLOADS_DIR / IMAGES_DIR / FFMPEG_PATH."""
    _load_dotenv()
    downloads = _resolve('DOWNLOADS_DIR', os.path.join(BASE_DIR, 'downloads'))
    images = _resolve('IMAGES_DIR', os.path.join(BASE_DIR, 'images'))
    return {
        'DOWNLOADS_DIR': downloads,
        'IMAGES_DIR': images,
        'FFMPEG_PATH': find_ffmpeg(),
        **resolve_cookies(),
    }


def resolve_cookies():
    """YouTube sign-in for age-restricted / sign-in-required videos.

    Returns COOKIES_FILE (absolute path to a Netscape cookies.txt, or None if
    unset or missing) and COOKIES_FROM_BROWSER (a browser name, or None).
    """
    settings = load_settings()
    cookie_file = os.environ.get('COOKIES_FILE') or settings.get('COOKIES_FILE')
    if cookie_file:
        cookie_file = os.path.abspath(os.path.expanduser(os.path.expandvars(cookie_file)))
        if not os.path.isfile(cookie_file):
            cookie_file = None
    browser = (os.environ.get('COOKIES_FROM_BROWSER') or settings.get('COOKIES_FROM_BROWSER') or '').strip().lower()
    return {
        'COOKIES_FILE': cookie_file or None,
        'COOKIES_FROM_BROWSER': browser if browser in COOKIE_BROWSERS else None,
    }
