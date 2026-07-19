import os
from flask import Blueprint, request, jsonify, Response, current_app
from services.metadata_service import get_artwork, embed_artwork
from services.artwork_service import resize_for_ipod, search_itunes, fetch_image_from_url, fetch_youtube_thumbnail
from services.paths import safe_path

artwork_bp = Blueprint('artwork', __name__)


@artwork_bp.route('/api/artwork/get')
def api_get_artwork():
    """Extract and serve embedded album art from an MP3."""
    file_path = safe_path(request.args.get('path', ''))
    if not file_path:
        return 'Not found', 404

    result = get_artwork(file_path)
    if result is None:
        return 'No artwork', 404

    data, mime = result
    return Response(data, mimetype=mime)


@artwork_bp.route('/api/artwork/search', methods=['POST'])
def api_search_artwork():
    """Search iTunes for album artwork."""
    data = request.get_json()
    query = data.get('query', '')
    if not query:
        return jsonify({'results': []})

    results = search_itunes(query)
    return jsonify({'results': results})


@artwork_bp.route('/api/artwork/fetch-youtube', methods=['POST'])
def api_fetch_youtube():
    """Fetch YouTube video thumbnail."""
    data = request.get_json()
    url = data.get('url', '')
    if not url:
        return jsonify({'error': 'No URL'}), 400

    image_data = fetch_youtube_thumbnail(url)
    if not image_data:
        return jsonify({'error': 'Could not fetch thumbnail'}), 500

    resized = resize_for_ipod(image_data)
    # Return as base64 for preview
    import base64
    b64 = base64.b64encode(resized).decode()
    return jsonify({'image': b64, 'mime': 'image/jpeg'})


@artwork_bp.route('/api/artwork/apply', methods=['POST'])
def api_apply_artwork():
    """Apply artwork to selected MP3 files."""
    # Handle both JSON and multipart form data
    if request.content_type and 'multipart' in request.content_type:
        # File upload
        file = request.files.get('image')
        paths = request.form.getlist('paths')
        if not file:
            return jsonify({'error': 'No image file'}), 400
        image_data = file.read()
    else:
        data = request.get_json()
        paths = data.get('paths', [])
        source = data.get('source', '')  # 'url' or 'base64'

        if source == 'url':
            image_url = data.get('url', '')
            image_data = fetch_image_from_url(image_url)
            if not image_data:
                return jsonify({'error': 'Could not fetch image'}), 500
        elif source == 'base64':
            import base64
            image_data = base64.b64decode(data.get('image', ''))
        else:
            return jsonify({'error': 'Invalid source'}), 400

    # Resize for iPod
    resized = resize_for_ipod(image_data)

    # Embed in all selected files
    results = {}
    for path in paths:
        resolved = safe_path(path)
        if resolved:
            r = embed_artwork(resolved, resized)
            results[path] = 'ok' if r is True else str(r)
        else:
            results[path] = 'File not found'

    return jsonify({'results': results})
