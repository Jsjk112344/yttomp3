import os
from flask import Blueprint, render_template, request, jsonify, Response, current_app
from services.download_service import DownloadManager, FFMPEG_MISSING_MESSAGE

downloads_bp = Blueprint('downloads', __name__)

# Global download manager instance (initialized on first request)
_manager = None


def get_manager():
    global _manager
    if _manager is None:
        # Bind to the app object rather than `current_app`: the download worker
        # runs on a background thread where the request context does not exist.
        app = current_app._get_current_object()
        _manager = DownloadManager(config_provider=lambda: app.config)
    return _manager


@downloads_bp.route('/')
def index():
    downloads_dir = current_app.config['DOWNLOADS_DIR']
    # Get existing folder names for the dropdown
    folders = []
    if os.path.isdir(downloads_dir):
        folders = sorted([
            d for d in os.listdir(downloads_dir)
            if os.path.isdir(os.path.join(downloads_dir, d))
        ])
    return render_template(
        'index.html',
        folders=folders,
        ffmpeg_path=current_app.config['FFMPEG_PATH'],
    )


@downloads_bp.route('/api/download', methods=['POST'])
def start_download():
    data = request.get_json()
    url = data.get('url', '').strip()
    folder_name = data.get('folder_name', '').strip()

    if not url:
        return jsonify({'error': 'No URL provided'}), 400

    if not current_app.config['FFMPEG_PATH']:
        return jsonify({'error': FFMPEG_MISSING_MESSAGE}), 503

    manager = get_manager()
    job_id = manager.submit(url, folder_name)
    return jsonify({'job_id': job_id})


@downloads_bp.route('/api/download/stream/<job_id>')
def download_stream(job_id):
    manager = get_manager()
    return Response(
        manager.get_stream(job_id),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
        }
    )


@downloads_bp.route('/api/download/jobs')
def list_jobs():
    manager = get_manager()
    return jsonify({'jobs': manager.get_jobs()})
