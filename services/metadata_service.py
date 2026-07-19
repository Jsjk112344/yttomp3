import os
from mutagen.mp3 import MP3
from mutagen.id3 import ID3, ID3NoHeaderError, TIT2, TPE1, TALB, TRCK, TCON, TDRC, APIC


def read_tags(file_path):
    """Read all ID3 tags from an MP3 file."""
    result = {
        'path': file_path,
        'filename': os.path.basename(file_path),
        'title': os.path.splitext(os.path.basename(file_path))[0],
        'artist': '',
        'album': '',
        'track_number': '',
        'genre': '',
        'year': '',
        'has_artwork': False,
        'duration': 0,
        'bitrate': 0,
        'id3_version': '',
    }

    try:
        audio = MP3(file_path)
        result['duration'] = audio.info.length if audio.info else 0
        result['bitrate'] = audio.info.bitrate // 1000 if audio.info else 0

        if audio.tags:
            tags = audio.tags
            result['id3_version'] = f'ID3v2.{tags.version[1]}'
            result['title'] = str(tags.get('TIT2', result['title']))
            result['artist'] = str(tags.get('TPE1', ''))
            result['album'] = str(tags.get('TALB', ''))
            result['genre'] = str(tags.get('TCON', ''))
            result['year'] = str(tags.get('TDRC', ''))

            trck = tags.get('TRCK')
            if trck:
                result['track_number'] = str(trck).split('/')[0]

            for key in tags:
                if key.startswith('APIC'):
                    result['has_artwork'] = True
                    break
    except Exception:
        pass

    return result


def write_tags(file_path, fields):
    """Write ID3 tags to an MP3 file. Always saves as ID3v2.3."""
    try:
        try:
            tags = ID3(file_path)
        except ID3NoHeaderError:
            tags = ID3()

        if 'title' in fields and fields['title']:
            tags.add(TIT2(encoding=3, text=[fields['title']]))
        if 'artist' in fields and fields['artist']:
            tags.add(TPE1(encoding=3, text=[fields['artist']]))
        if 'album' in fields and fields['album']:
            tags.add(TALB(encoding=3, text=[fields['album']]))
        if 'track_number' in fields and fields['track_number']:
            tags.add(TRCK(encoding=3, text=[str(fields['track_number'])]))
        if 'genre' in fields and fields['genre']:
            tags.add(TCON(encoding=3, text=[fields['genre']]))
        if 'year' in fields and fields['year']:
            tags.add(TDRC(encoding=3, text=[fields['year']]))

        tags.save(file_path, v2_version=3)
        return True
    except Exception as e:
        return str(e)


def batch_write_tags(file_paths, fields):
    """Write the same tag fields to multiple files."""
    results = {}
    for path in file_paths:
        results[path] = write_tags(path, fields)
    return results


def set_track_numbers(file_paths):
    """Set track numbers based on list order (1, 2, 3...)."""
    results = {}
    for i, path in enumerate(file_paths, start=1):
        results[path] = write_tags(path, {'track_number': str(i)})
    return results


def get_artwork(file_path):
    """Extract embedded artwork from an MP3 file. Returns (data, mime) or None."""
    try:
        tags = ID3(file_path)
        for key in tags:
            if key.startswith('APIC'):
                apic = tags[key]
                return apic.data, apic.mime
    except Exception:
        pass
    return None


def embed_artwork(file_path, image_data, mime='image/jpeg'):
    """Embed album art into an MP3 file."""
    try:
        try:
            tags = ID3(file_path)
        except ID3NoHeaderError:
            tags = ID3()

        # Remove existing artwork
        tags.delall('APIC')
        tags.add(APIC(
            encoding=3,
            mime=mime,
            type=3,  # Cover (front)
            desc='Cover',
            data=image_data,
        ))
        tags.save(file_path, v2_version=3)
        return True
    except Exception as e:
        return str(e)
