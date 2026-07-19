"""Convert already-downloaded audio to MP3.

If the app ran without ffmpeg, yt-dlp left the raw downloads in place as
.m4a/.webm/.opus files. The audio is fine -- only the conversion step was
skipped -- so there is no need to download anything again.

    python repair_audio.py --dry-run     # list what would be converted
    python repair_audio.py               # convert, keeping the originals
    python repair_audio.py --delete      # convert and remove the originals
"""

import argparse
import os
import subprocess
import sys

import config

# Formats yt-dlp leaves behind when it cannot post-process.
SOURCE_EXTS = ('.m4a', '.webm', '.opus', '.ogg', '.aac', '.mp4', '.mkv')


def find_unconverted(root):
    """Find audio files that have no MP3 sibling of the same name."""
    found = []
    for dirpath, _dirnames, filenames in os.walk(root):
        names = set(filenames)
        for name in filenames:
            stem, ext = os.path.splitext(name)
            if ext.lower() not in SOURCE_EXTS:
                continue
            if f'{stem}.mp3' in names:
                continue  # already converted
            found.append(os.path.join(dirpath, name))
    return sorted(found)


def convert(ffmpeg, source, quality='192k'):
    """Transcode one file to MP3 next to the original."""
    target = f'{os.path.splitext(source)[0]}.mp3'
    result = subprocess.run(
        [ffmpeg, '-nostdin', '-loglevel', 'error', '-y',
         '-i', source, '-vn', '-c:a', 'libmp3lame', '-b:a', quality, target],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        # Don't leave a half-written file behind.
        if os.path.exists(target):
            os.remove(target)
        return None, (result.stderr or '').strip().splitlines()[-1:] or ['unknown ffmpeg error']
    return target, None


def main():
    parser = argparse.ArgumentParser(description='Convert leftover non-MP3 downloads to MP3.')
    parser.add_argument('--dir', default='', help='Folder to scan (default: your music folder)')
    parser.add_argument('--quality', default='192k', help='MP3 bitrate (default: 192k)')
    parser.add_argument('--delete', action='store_true', help='Delete originals after a successful convert')
    parser.add_argument('--dry-run', action='store_true', help='List files without converting')
    args = parser.parse_args()

    paths = config.resolve_paths()
    root = os.path.abspath(os.path.expanduser(args.dir)) if args.dir else paths['DOWNLOADS_DIR']

    if not os.path.isdir(root):
        sys.exit(f'Not a folder: {root}')

    print(f'Scanning {root}')
    targets = find_unconverted(root)

    if not targets:
        print('Nothing to convert -- no leftover audio files found.')
        return

    print(f'Found {len(targets)} file(s) to convert.\n')

    if args.dry_run:
        for path in targets:
            print(f'  would convert: {os.path.relpath(path, root)}')
        print('\nRe-run without --dry-run to convert.')
        return

    ffmpeg = paths['FFMPEG_PATH']
    if not ffmpeg:
        sys.exit(
            'ffmpeg not found -- install it first:\n'
            '  macOS:   brew install ffmpeg\n'
            '  Windows: winget install Gyan.FFmpeg\n'
            '  Linux:   sudo apt install ffmpeg'
        )
    print(f'Using {ffmpeg}\n')

    converted, failed = 0, []
    for idx, source in enumerate(targets, start=1):
        rel = os.path.relpath(source, root)
        print(f'[{idx}/{len(targets)}] {rel}')
        target, error = convert(ffmpeg, source, args.quality)
        if error:
            print(f'    failed: {error[0]}')
            failed.append(rel)
            continue
        converted += 1
        if args.delete:
            os.remove(source)

    print(f'\nConverted {converted} of {len(targets)}.')
    if not args.delete and converted:
        print('Originals kept. Re-run with --delete to remove them once you have checked the MP3s.')
    if failed:
        print(f'{len(failed)} failed:')
        for rel in failed:
            print(f'  - {rel}')


if __name__ == '__main__':
    main()
