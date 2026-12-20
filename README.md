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

Install a JavaScript runtime (also required since late 2026 — YouTube's
signature challenges must be solved in JS, otherwise downloads fail with
"Requested format is not available" or HTTP 403). Either one works; the app
enables both `deno` and `node` and uses whichever it finds:

| OS | Command |
|---|---|
| Windows | `winget install DenoLand.Deno` (or have Node.js installed) |
| macOS | `brew install deno` |
| Debian/Ubuntu | `curl -fsSL https://deno.land/install.sh \| sh` |

On first download yt-dlp fetches its challenge-solver script from GitHub
(`remote_components: ejs:github`), so the first run needs internet access to
github.com. Keep yt-dlp current — YouTube breaks old versions regularly:
`pip install --upgrade yt-dlp`.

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

## Troubleshooting

### I got `.m4a` / `.webm` files instead of MP3s

ffmpeg wasn't installed. yt-dlp downloads the raw audio first and converts it
afterwards, so without ffmpeg you get the raw download and no MP3.

The app now refuses to start a download when ffmpeg is missing, so this shouldn't
recur — but if you already have a folder of them, the audio is fine and there's no
need to download anything again:

```bash
python repair_audio.py --dry-run   # see what would be converted
python repair_audio.py             # convert, keeping originals
python repair_audio.py --delete    # convert and remove the originals
```

It skips any file that already has an MP3 of the same name, so it's safe to re-run.

### The app says ffmpeg is missing but I installed it

Most often this is a `PATH` problem on macOS: Homebrew installs to
`/opt/homebrew/bin`, which GUI- and IDE-launched processes often don't inherit.
The app checks the standard Homebrew, MacPorts, and Linux locations directly, so
this usually resolves itself — but you can always set the full path on the Settings
page or in `.env`. Find it with `which ffmpeg`.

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
