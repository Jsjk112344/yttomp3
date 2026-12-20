"""Command-line downloader, for when you don't want to start the web UI.

    python convert.py "<youtube url>"
    python convert.py "<youtube url>" --folder "Album Name"

Paths come from config.py, so this honours .env and the Settings page
just like the web app does.
"""

import argparse
import os
import sys

import yt_dlp

import config


def _base_opts(output_folder, ffmpeg_path, quiet):
    opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(output_folder, '%(title)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': quiet,
        'noplaylist': True,
        # YouTube now requires a JS runtime (deno or node) to solve the
        # signature / n challenges; without one, formats come back URL-less
        # ("SABR-only") and fail. Enable both and let yt-dlp pick clients --
        # pinning 'android' is now the thing SABR breaks.
        'js_runtimes': {'deno': {}, 'node': {}},
        # Lets yt-dlp fetch its EJS challenge-solver script; without it the
        # n-signature goes unsolved and media requests return HTTP 403.
        'remote_components': ['ejs:github'],
        'nocheckcertificate': True,
    }
    if ffmpeg_path:
        opts['ffmpeg_location'] = ffmpeg_path
    return opts


def download_audio(video_url, output_folder, ffmpeg_path=None, quiet=False):
    """Anonymous first; retry with the Settings-page YouTube login only if
    YouTube demands sign-in (age-restricted / bot check)."""
    from services.download_service import SIGN_IN_REQUIRED_MESSAGE, _needs_sign_in, cookie_opts

    os.makedirs(output_folder, exist_ok=True)
    opts = _base_opts(output_folder, ffmpeg_path, quiet)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([video_url])
        return
    except yt_dlp.utils.DownloadError as exc:
        if not _needs_sign_in(exc):
            raise
        auth = cookie_opts(config.resolve_cookies())
        if not auth:
            raise RuntimeError(SIGN_IN_REQUIRED_MESSAGE) from exc
    print('  needs sign-in, retrying with your YouTube login...')
    with yt_dlp.YoutubeDL({**opts, **auth}) as ydl:
        ydl.download([video_url])


def download_playlist(playlist_url, output_folder, ffmpeg_path=None):
    """Download a playlist one video at a time so a single failure isn't fatal."""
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
        info = ydl.extract_info(playlist_url, download=False)
        entries = info.get('entries', [])

    print(f'Found {len(entries)} videos. Starting download...\n')
    failed = []
    for idx, entry in enumerate(entries, start=1):
        title = entry.get('title', f'video {idx}')
        print(f'[{idx}/{len(entries)}] {title}')
        try:
            download_audio(
                f"https://www.youtube.com/watch?v={entry['id']}",
                output_folder,
                ffmpeg_path,
                quiet=True,
            )
        except Exception as exc:
            print(f'  failed: {exc}')
            failed.append(title)

    if failed:
        print(f'\n{len(failed)} of {len(entries)} failed:')
        for title in failed:
            print(f'  - {title}')
    else:
        print(f'\nAll {len(entries)} downloaded to {output_folder}')


def smart_download(url, output_folder, ffmpeg_path=None):
    """Dispatch to the playlist or single-video path based on the URL."""
    if 'playlist' in url or 'list=' in url:
        download_playlist(url, output_folder, ffmpeg_path)
    else:
        download_audio(url, output_folder, ffmpeg_path)
        print(f'\nDownloaded to {output_folder}')


def main():
    parser = argparse.ArgumentParser(description='Download YouTube audio as MP3.')
    parser.add_argument('url', help='YouTube video or playlist URL')
    parser.add_argument('--folder', default='', help='Subfolder name under the music folder')
    parser.add_argument('--output', default='', help='Full output path (overrides --folder)')
    args = parser.parse_args()

    paths = config.resolve_paths()

    if args.output:
        output_folder = os.path.abspath(os.path.expanduser(args.output))
    elif args.folder:
        output_folder = os.path.join(paths['DOWNLOADS_DIR'], args.folder)
    else:
        output_folder = paths['DOWNLOADS_DIR']

    if not paths['FFMPEG_PATH']:
        print(
            'ffmpeg not found - conversion to MP3 will fail.\n'
            'Install it or set FFMPEG_PATH in .env.',
            file=sys.stderr,
        )

    smart_download(args.url, output_folder, paths['FFMPEG_PATH'])


if __name__ == '__main__':
    main()
