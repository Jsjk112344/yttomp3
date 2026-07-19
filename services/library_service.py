import os
from mutagen.mp3 import MP3
from mutagen.id3 import ID3


def get_downloads_dir(app):
    return app.config['DOWNLOADS_DIR']


def scan_albums(downloads_dir):
    """Scan downloads directory and return list of album dicts."""
    albums = []
    if not os.path.isdir(downloads_dir):
        return albums

    # Get top-level items
    entries = []
    for name in os.listdir(downloads_dir):
        full = os.path.join(downloads_dir, name)
        if os.path.isdir(full):
            entries.append(name)

    # Also check for loose MP3s at root level
    root_mp3s = [f for f in os.listdir(downloads_dir)
                 if f.lower().endswith('.mp3') and os.path.isfile(os.path.join(downloads_dir, f))]
    if root_mp3s:
        entries.insert(0, '')  # empty string = root level songs

    for folder_name in sorted(entries):
        folder_path = os.path.join(downloads_dir, folder_name) if folder_name else downloads_dir
        songs = list_songs(folder_path, root_only=(folder_name == ''))
        if not songs:
            continue

        # Check if any song has artwork
        has_artwork = any(s.get('has_artwork') for s in songs)

        # Get first song's artwork for the album card
        cover_song = next((s for s in songs if s.get('has_artwork')), None)

        albums.append({
            'folder_name': folder_name or '(Root)',
            'path': folder_path,
            'song_count': len(songs),
            'has_artwork': has_artwork,
            'cover_song_path': cover_song['rel_path'] if cover_song else None,
        })

    return albums


def list_songs(folder_path, root_only=False):
    """List all MP3 files in a folder with basic metadata."""
    songs = []
    if not os.path.isdir(folder_path):
        return songs

    for fname in sorted(os.listdir(folder_path)):
        if not fname.lower().endswith('.mp3'):
            continue
        full_path = os.path.join(folder_path, fname)
        if not os.path.isfile(full_path):
            continue

        song = _read_song_basic(full_path, fname)
        songs.append(song)

        if root_only:
            # Only scan top-level files, not subdirectories
            pass

    return songs


def _read_song_basic(full_path, fname):
    """Read basic info from an MP3 file."""
    song = {
        'filename': fname,
        'full_path': full_path,
        'rel_path': full_path,
        'title': os.path.splitext(fname)[0],
        'artist': '',
        'album': '',
        'track_number': 0,
        'duration': 0,
        'has_artwork': False,
    }

    try:
        audio = MP3(full_path)
        song['duration'] = audio.info.length if audio.info else 0

        if audio.tags:
            tags = audio.tags
            song['title'] = str(tags.get('TIT2', song['title']))
            song['artist'] = str(tags.get('TPE1', ''))
            song['album'] = str(tags.get('TALB', ''))

            trck = tags.get('TRCK')
            if trck:
                try:
                    song['track_number'] = int(str(trck).split('/')[0])
                except (ValueError, IndexError):
                    pass

            # Check for artwork
            for key in tags:
                if key.startswith('APIC'):
                    song['has_artwork'] = True
                    break
    except Exception:
        pass

    return song


def format_duration(seconds):
    """Format seconds into mm:ss string."""
    if not seconds:
        return '0:00'
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f'{m}:{s:02d}'
