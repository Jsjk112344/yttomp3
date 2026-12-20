# Moving the music library + iPod to a Mac

Two separate things move, by two separate routes:

| What | Size | How it travels |
|---|---|---|
| This app (code) | < 1 MB | **git** (`git clone`) |
| The music library | ~10 GB | **the zip** — external drive / cloud drive. *Not* git: GitHub rejects files > 100 MB and repos this size. |

---

## 1. Get the zip onto the Mac

The zip is `iTunes-Export-2026-12-20.zip` (~10 GB). Pick one:

- **External drive / USB stick** — must be formatted **exFAT** (works on both Windows
  and Mac). FAT32 drives cannot hold a file over 4 GB and the copy will fail.
- **Cloud drive** (OneDrive / Google Drive / iCloud for Windows) — upload on the PC,
  download on the Mac.

Check it arrived intact: on the Mac, its size in Finder (Get Info) should match the
size shown on Windows.

## 2. Unzip into the Mac's Music folder

Double-click the zip. Move the resulting **`iTunes`** folder into your home
**Music** folder, so you end up with:

```
~/Music/iTunes/iTunes Media/Music/<Artist>/<Album>/<song>.mp3
~/Music/iTunes/iTunes Library.itl
~/Music/iTunes/_export/library.csv
~/Music/iTunes/_export/Playlists/*.m3u8
```

## 3. Load it into the Music app

Song titles, artists, albums, track numbers/sequence, genres, years and album art
are **stored inside each MP3**, so they come across whichever method you use.
(1,912 of 1,923 tracks have embedded art; 11 never had any. A browsable copy of every cover, one per album, is in `_export/Artwork/` — see its README.txt.)

### Method A — open the old library (try first; keeps play counts & date added)

1. Quit Music if it is open.
2. Hold **Option (⌥)** and click Music in the Dock. Keep holding until a dialog appears.
3. Click **Choose Library…** and select `~/Music/iTunes/iTunes Library.itl`.
4. Music converts it. Spot-check: play a few songs from different artists.
   - **All play** → done, skip to step 4.
   - **Songs show a "!" / "could not be found"** → the library still points at the
     Windows `C:\` paths. Quit Music and use Method B.

### Method B — import the files (always works)

1. Hold **Option** while launching Music → **Create Library…** → name it e.g.
   `Music Library` (or just open Music normally if it has never been used).
2. **Music → Settings → Files**: tick *Keep Music Media folder organized* and
   *Copy files to Music Media folder when adding to library*.
3. **File → Import…** → select `~/Music/iTunes/iTunes Media/Music` → Open.
   Wait for all **1,923** songs (Songs view shows the count bottom-centre).
4. Playlists: **File → Library → Import Playlist…** → pick files from
   `~/Music/iTunes/_export/Playlists/`. (Your only playlists are the iPod-made
   On-The-Go ones, holding 2 songs total — safe to skip.)
5. Once you have confirmed everything plays, you can delete `~/Music/iTunes`
   to free the duplicate ~10 GB (Music copied the files into its own media folder).

Lost with Method B: play counts, last-played and date-added. They are preserved in
`_export/library.csv` (open in Numbers/Excel) for reference.

## 4. Move the iPod over (this wipes it)

An iPod belongs to one library. Pointing it at the Mac's library replaces
everything on it, so make sure step 3 is complete and verified **first**.

1. Plug the iPod into the Mac. It appears in the **Finder** sidebar under Locations.
2. Click it → **Restore iPod…**. This erases it and formats it for Mac.
   (Afterwards it will no longer work with the Windows laptop.)
3. When it reappears, in the Finder pane's **General** tab tick
   **Manually manage music, movies, and TV shows** → Apply.
4. Now it shows in the **Music app sidebar** under *Devices*. Your old workflow
   carries over: drag songs/albums/playlists onto it, open the iPod's own playlists
   to drag songs into order, and edit info/artwork with **Get Info** (⌘I) in Music.
5. Always **eject** the iPod (eject icon in the sidebar) before unplugging.

## 5. Set up this app on the Mac

```bash
# one-time tools (install Homebrew from https://brew.sh if you don't have it)
brew install python ffmpeg deno git

git clone https://github.com/Jsjk112344/yttomp3.git
cd yttomp3
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open <http://localhost:5000>. The startup log prints which ffmpeg it found.
In **Settings**, set the downloads folder to somewhere convenient, e.g.
`~/Music/yttomp3`. After downloading/tagging, drag the MP3s into the Music app
(or File → Import), then onto the iPod.

For **age-restricted videos**: in Settings → *YouTube sign-in*, choose the browser you're
logged into YouTube with (Safari or Chrome). On a Mac this reads the login directly, with no
cookies file needed. Chrome asks for your Keychain password once. For Safari, give
Terminal *Full Disk Access* in System Settings → Privacy & Security. The app only uses
your login when YouTube asks for it.

Next time you run it: `cd yttomp3 && source .venv/bin/activate && python app.py`.
To pull later code changes: `git pull`.

## Checklist

- [ ] Zip copied to Mac; size matches Windows
- [ ] `~/Music/iTunes/...` folder in place
- [ ] Music app shows 1,923 songs; random spot-checks play with artwork
- [ ] iPod restored, "Manually manage music" ticked, songs dragged on, plays on iPod
- [ ] App runs on Mac, one test YouTube download converts to MP3
- [ ] Only then: wipe/retire the Windows copies
