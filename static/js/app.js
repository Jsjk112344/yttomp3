// Global Audio Player
const audioElement = document.getElementById('audio-element');
const playerBar = document.getElementById('audio-player');

function playSong(path, title) {
    if (!audioElement || !playerBar) return;

    audioElement.src = '/api/library/stream?path=' + encodeURIComponent(path);
    audioElement.play();

    playerBar.classList.remove('d-none');
    document.getElementById('player-title').textContent = title;

    const playBtn = document.getElementById('player-play-btn');
    playBtn.innerHTML = '<i class="bi bi-pause-fill"></i>';
}

function togglePlay() {
    if (!audioElement) return;
    const playBtn = document.getElementById('player-play-btn');

    if (audioElement.paused) {
        audioElement.play();
        playBtn.innerHTML = '<i class="bi bi-pause-fill"></i>';
    } else {
        audioElement.pause();
        playBtn.innerHTML = '<i class="bi bi-play-fill"></i>';
    }
}

function closePlayer() {
    if (!audioElement || !playerBar) return;
    audioElement.pause();
    audioElement.src = '';
    playerBar.classList.add('d-none');
}

// Update progress bar
if (audioElement) {
    audioElement.addEventListener('timeupdate', function () {
        const progress = document.getElementById('player-progress');
        const timeDisplay = document.getElementById('player-time');
        if (!progress || !timeDisplay) return;

        if (audioElement.duration) {
            const pct = (audioElement.currentTime / audioElement.duration) * 100;
            progress.style.width = pct + '%';

            const m = Math.floor(audioElement.currentTime / 60);
            const s = Math.floor(audioElement.currentTime % 60);
            timeDisplay.textContent = `${m}:${s.toString().padStart(2, '0')}`;
        }
    });

    audioElement.addEventListener('ended', function () {
        const playBtn = document.getElementById('player-play-btn');
        if (playBtn) playBtn.innerHTML = '<i class="bi bi-play-fill"></i>';
    });
}
