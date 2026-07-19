from flask import Blueprint, render_template, request, jsonify, current_app
from services.export_service import validate_album, prepare_album
from services.library_service import scan_albums
from services.paths import safe_folder

export_bp = Blueprint('export', __name__)


@export_bp.route('/export')
def export_page():
    downloads_dir = current_app.config['DOWNLOADS_DIR']
    albums = scan_albums(downloads_dir)
    return render_template('export.html', albums=albums)


@export_bp.route('/api/export/validate', methods=['POST'])
def api_validate():
    data = request.get_json()
    folders = data.get('folders', [])

    all_results = {}
    for folder in folders:
        folder_path = safe_folder(folder)
        if not folder_path:
            all_results[folder] = []
            continue
        all_results[folder] = validate_album(folder_path)

    return jsonify({'results': all_results})


@export_bp.route('/api/export/prepare', methods=['POST'])
def api_prepare():
    data = request.get_json()
    folders = data.get('folders', [])

    all_results = {}
    for folder in folders:
        folder_path = safe_folder(folder)
        if not folder_path:
            all_results[folder] = []
            continue
        all_results[folder] = prepare_album(folder_path)

    return jsonify({'results': all_results})
