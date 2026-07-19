import os
from services.metadata_service import read_tags, write_tags, get_artwork, embed_artwork
from services.artwork_service import resize_for_ipod


def validate_album(folder_path):
    """Validate all MP3s in a folder for iPod compatibility."""
    results = []
    if not os.path.isdir(folder_path):
        return results

    for fname in sorted(os.listdir(folder_path)):
        if not fname.lower().endswith('.mp3'):
            continue
        full_path = os.path.join(folder_path, fname)
        tags = read_tags(full_path)

        issues = []
        if not tags['title']:
            issues.append({'field': 'title', 'level': 'warning', 'msg': 'Missing title'})
        if not tags['artist']:
            issues.append({'field': 'artist', 'level': 'warning', 'msg': 'Missing artist'})
        if not tags['album']:
            issues.append({'field': 'album', 'level': 'warning', 'msg': 'Missing album name'})
        if not tags['track_number']:
            issues.append({'field': 'track', 'level': 'warning', 'msg': 'Missing track number'})
        if not tags['has_artwork']:
            issues.append({'field': 'artwork', 'level': 'error', 'msg': 'No album art embedded'})
        if tags['id3_version'] and tags['id3_version'] != 'ID3v2.3':
            issues.append({'field': 'id3', 'level': 'info', 'msg': f"ID3 version is {tags['id3_version']}, will convert to v2.3"})

        status = 'ok'
        if any(i['level'] == 'error' for i in issues):
            status = 'error'
        elif any(i['level'] == 'warning' for i in issues):
            status = 'warning'

        results.append({
            'filename': fname,
            'path': full_path,
            'status': status,
            'issues': issues,
            'tags': tags,
        })

    return results


def prepare_album(folder_path):
    """Fix all auto-fixable issues for iPod compatibility."""
    results = []
    if not os.path.isdir(folder_path):
        return results

    for fname in sorted(os.listdir(folder_path)):
        if not fname.lower().endswith('.mp3'):
            continue
        full_path = os.path.join(folder_path, fname)
        fixes = []

        # Re-save tags as ID3v2.3
        tags = read_tags(full_path)
        fields = {
            'title': tags['title'],
            'artist': tags['artist'],
            'album': tags['album'],
            'track_number': tags['track_number'],
            'genre': tags['genre'],
            'year': tags['year'],
        }
        # Filter out empty fields
        fields = {k: v for k, v in fields.items() if v}
        if fields:
            write_tags(full_path, fields)
            fixes.append('Saved as ID3v2.3')

        # Resize artwork if present
        art_data = get_artwork(full_path)
        if art_data:
            data, mime = art_data
            try:
                resized = resize_for_ipod(data)
                embed_artwork(full_path, resized)
                fixes.append('Resized artwork to 320x320')
            except Exception:
                fixes.append('Could not resize artwork')

        results.append({
            'filename': fname,
            'path': full_path,
            'fixes': fixes,
        })

    return results
