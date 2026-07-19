# iPod Music Dashboard

A local web app for downloading YouTube audio as MP3, tagging it, adding album art,
and prepping it for an iPod Classic.

Runs on your own machine. It reads and writes files in a folder you choose, so it is
not something you deploy to a host — see [Why not Vercel?](#why-not-vercel) below.

## Setup on a new machine

```bash
git clone <your-repo-url>
cd yttomp3

python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
```

Install ffmpeg (required — it does the MP3 conversion):

| OS | Command |
|---|---|
| Windows | `winget install Gyan.FFmpeg` |
| macOS | `brew install ffmpeg` |
| Debian/Ubuntu | `sudo apt install ffmpeg` |

Then run it:

```bash
python app.py
```

Open <http://localhost:5000>. On startup it prints which folders and which ffmpeg
it resolved, so you can confirm it found everything.

## Choosing your music folder

Three ways, in priority order:

1. **Environment variable** — `DOWNLOADS_DIR=D:/Music python app.py`
2. **`.env` file** — copy `.env.example` to `.env` and edit. Good for a permanent
   per-machine setting.
3. **Settings page** — the gear icon in the nav. Writes `instance/settings.json`.

`.env` and `instance/` are both gitignored, so every laptop keeps its own paths and
you never commit one machine's layout to the repo.

If nothing is set, it defaults to `downloads/` inside the project folder.

## Command line

For downloads without the web UI:

```bash
python convert.py "https://youtube.com/watch?v=..."
python convert.py "https://youtube.com/playlist?list=..." --folder "Album Name"
python convert.py "<url>" --output "D:/Music/Something"
```

Playlists download one track at a time, so one failure doesn't abort the rest.

## What's not in the repo

`downloads/`, `images/`, and `ffmpeg/` are gitignored. The first two are your data;
`ffmpeg/` is ~261 MB of Windows-only binaries, and individual files in it exceed
GitHub's 100 MB per-file limit. Install ffmpeg through your package manager instead —
the app finds it on your PATH automatically.

## Why not Vercel?

This app's core job is writing MP3 files into a folder on your disk. A hosted app runs
on someone else's server and cannot write to your laptop — browsers don't permit it.
Beyond that, Vercel's filesystem is read-only apart from an ephemeral `/tmp`, functions
time out well before a playlist finishes, and YouTube blocks datacenter IPs, which
breaks yt-dlp.

If you want it reachable from other devices, run it on a machine you control and reach
it over your LAN or Tailscale — the files stay on that machine's disk, which is what
the app needs.
