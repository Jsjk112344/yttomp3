import os
from flask import Blueprint, render_template, current_app, send_file, request, jsonify
from services.library_service import scan_albums, list_songs, format_duration
from services.paths import safe_path

library_bp = Blueprint('library', __name__)


@library_bp.route('/library')
def library_page():
    downloads_dir = current_app.config['DOWNLOADS_DIR']
    albums = scan_albums(downloads_dir)
    return render_template('library.html', albums=albums)


@library_bp.route('/api/library/albums')
def api_albums():
    downloads_dir = current_app.config['DOWNLOADS_DIR']
    albums = scan_albums(downloads_dir)
    return jsonify(albums)


@library_bp.route('/api/library/stream')
def stream_file():
    """Serve an MP3 file for in-browser playback."""
    real_path = safe_path(request.args.get('path', ''))
    if not real_path:
        return 'File not found', 404
    return send_file(real_path, mimetype='audio/mpeg')


@library_bp.route('/api/library/delete', methods=['POST'])
def delete_song():
    data = request.get_json()
    file_path = safe_path(data.get('path', ''))
    if not file_path:
        return jsonify({'error': 'File not found'}), 404
    os.remove(file_path)
    return jsonify({'success': True})
