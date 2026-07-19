import os
from flask import Blueprint, render_template, request, jsonify, current_app
from services.metadata_service import read_tags, write_tags, batch_write_tags, set_track_numbers
from services.library_service import list_songs, format_duration
from services.paths import safe_folder, safe_path

metadata_bp = Blueprint('metadata', __name__)


def _resolve_all(paths):
    """Resolve client paths, dropping any that fall outside the music folder.

    Order is preserved -- the reorder endpoint assigns track numbers by position.
    """
    return [p for p in (safe_path(raw) for raw in paths) if p]


@metadata_bp.route('/editor/<path:folder_name>')
def editor_page(folder_name):
    folder_path = safe_folder(folder_name)
    if not folder_path:
        return 'Album not found', 404

    songs = []
    for fname in sorted(os.listdir(folder_path)):
        if not fname.lower().endswith('.mp3'):
            continue
        full_path = os.path.join(folder_path, fname)
        if os.path.isfile(full_path):
            tags = read_tags(full_path)
            tags['duration_str'] = format_duration(tags['duration'])
            songs.append(tags)

    # Sort by track number if available, else by filename
    songs.sort(key=lambda s: (s['track_number'] or '999', s['filename']))

    return render_template('editor.html', folder_name=folder_name, songs=songs)


@metadata_bp.route('/api/metadata/read')
def api_read_tags():
    file_path = safe_path(request.args.get('path', ''))
    if not file_path:
        return jsonify({'error': 'File not found'}), 404
    return jsonify(read_tags(file_path))


@metadata_bp.route('/api/metadata/write', methods=['POST'])
def api_write_tags():
    data = request.get_json()
    file_path = safe_path(data.get('path', ''))
    fields = data.get('fields', {})
    if not file_path:
        return jsonify({'error': 'File not found'}), 404

    result = write_tags(file_path, fields)
    if result is True:
        return jsonify({'success': True})
    return jsonify({'error': result}), 500


@metadata_bp.route('/api/metadata/batch', methods=['POST'])
def api_batch_write():
    data = request.get_json()
    paths = _resolve_all(data.get('paths', []))
    fields = data.get('fields', {})
    results = batch_write_tags(paths, fields)
    return jsonify({'results': {p: (r if r is not True else 'ok') for p, r in results.items()}})


@metadata_bp.route('/api/metadata/reorder', methods=['POST'])
def api_reorder():
    data = request.get_json()
    # Order matters here -- track numbers follow list position.
    paths = _resolve_all(data.get('paths', []))
    results = set_track_numbers(paths)
    return jsonify({'results': {p: (r if r is not True else 'ok') for p, r in results.items()}})
