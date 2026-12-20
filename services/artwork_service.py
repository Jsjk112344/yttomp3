import io
import json
import urllib.request
import urllib.parse
from PIL import Image


def resize_for_ipod(image_data, size=320, quality=90):
    """Resize image to square JPEG suitable for iPod Classic."""
    img = Image.open(io.BytesIO(image_data))
    img = img.convert('RGB')
    img = img.resize((size, size), Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality)
    return buf.getvalue()


def search_itunes(query, limit=10):
    """Search iTunes API for album artwork."""
    encoded = urllib.parse.quote(query)
    url = f'https://itunes.apple.com/search?term={encoded}&entity=album&limit={limit}'

    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'iPodDashboard/1.0'})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())

        results = []
        for item in data.get('results', []):
            art_url = item.get('artworkUrl100', '')
            # Get higher resolution
            art_url_600 = art_url.replace('100x100bb', '600x600bb') if art_url else ''
            results.append({
                'artist': item.get('artistName', ''),
                'album': item.get('collectionName', ''),
                'thumbnail': art_url,
                'full_url': art_url_600,
                'year': str(item.get('releaseDate', ''))[:4],
            })
        return results
    except Exception:
        return []


def fetch_image_from_url(url):
    """Download an image from a URL and return bytes."""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'iPodDashboard/1.0'})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read()
    except Exception:
        return None


def fetch_youtube_thumbnail(video_url):
    """Fetch the thumbnail for a YouTube video using yt-dlp."""
    try:
        import yt_dlp
        opts = {
            'quiet': True,
            'skip_download': True,
            # See download_service.py: a JS runtime is now required for reliable
            # YouTube extraction; let yt-dlp pick player clients.
            'js_runtimes': {'deno': {}, 'node': {}},
            # Lets yt-dlp fetch its EJS challenge-solver script; without it the
            # n-signature goes unsolved and media requests return HTTP 403.
            'remote_components': ['ejs:github'],
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
            thumb_url = info.get('thumbnail')
            if thumb_url:
                return fetch_image_from_url(thumb_url)
    except Exception:
        pass
    return None
