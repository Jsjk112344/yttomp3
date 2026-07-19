import os
import sys

from flask import Flask

import config


def create_app():
    app = Flask(__name__)
    # Stable secret across restarts so flash messages survive a reload.
    app.secret_key = os.environ.get('SECRET_KEY') or 'dev-secret-change-me'

    apply_paths(app)

    from routes.library import library_bp
    from routes.metadata import metadata_bp
    from routes.artwork import artwork_bp
    from routes.downloads import downloads_bp
    from routes.export import export_bp
    from routes.guide import guide_bp
    from routes.settings import settings_bp

    app.register_blueprint(library_bp)
    app.register_blueprint(metadata_bp)
    app.register_blueprint(artwork_bp)
    app.register_blueprint(downloads_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(guide_bp)
    app.register_blueprint(settings_bp)

    return app


def apply_paths(app):
    """(Re)load path config onto the app. Called at startup and after saving settings."""
    paths = config.resolve_paths()
    app.config.update(paths)
    os.makedirs(paths['DOWNLOADS_DIR'], exist_ok=True)
    os.makedirs(paths['IMAGES_DIR'], exist_ok=True)
    return paths


if __name__ == '__main__':
    app = create_app()

    print(f"  Downloads : {app.config['DOWNLOADS_DIR']}")
    print(f"  Images    : {app.config['IMAGES_DIR']}")
    print(f"  ffmpeg    : {app.config['FFMPEG_PATH'] or 'NOT FOUND'}")

    if not app.config['FFMPEG_PATH']:
        print(
            '\n  ffmpeg was not found. MP3 conversion will fail.\n'
            '  Install it (Windows: winget install Gyan.FFmpeg | macOS: brew install ffmpeg\n'
            '  | Linux: apt install ffmpeg) or set FFMPEG_PATH in .env.\n',
            file=sys.stderr,
        )

    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(debug=debug, port=port)
