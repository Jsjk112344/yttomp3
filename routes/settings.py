import os

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

import config

settings_bp = Blueprint('settings', __name__)


@settings_bp.route('/settings')
def settings_page():
    return render_template(
        'settings.html',
        downloads_dir=current_app.config['DOWNLOADS_DIR'],
        images_dir=current_app.config['IMAGES_DIR'],
        ffmpeg_path=current_app.config['FFMPEG_PATH'],
        cookies_file=current_app.config.get('COOKIES_FILE'),
        cookie_browsers=config.COOKIE_BROWSERS,
        saved=config.load_settings(),
        env_locked={key: bool(os.environ.get(key)) for key in config.OVERRIDABLE},
    )


@settings_bp.route('/settings', methods=['POST'])
def save_settings():
    downloads_dir = request.form.get('downloads_dir', '').strip()

    if downloads_dir:
        expanded = os.path.abspath(os.path.expanduser(os.path.expandvars(downloads_dir)))
        parent = os.path.dirname(expanded)
        if not os.path.isdir(expanded) and not os.path.isdir(parent):
            flash(f'Cannot use "{downloads_dir}" - neither it nor its parent folder exists.', 'danger')
            return redirect(url_for('settings.settings_page'))
        try:
            os.makedirs(expanded, exist_ok=True)
        except OSError as exc:
            flash(f'Could not create "{expanded}": {exc}', 'danger')
            return redirect(url_for('settings.settings_page'))

    cookies_file = request.form.get('cookies_file', '').strip()
    if cookies_file:
        expanded = os.path.abspath(os.path.expanduser(os.path.expandvars(cookies_file.strip('"'))))
        if not os.path.isfile(expanded):
            flash(f'Cookies file "{cookies_file}" does not exist.', 'danger')
            return redirect(url_for('settings.settings_page'))
        cookies_file = expanded

    browser = request.form.get('cookies_from_browser', '').strip().lower()
    if browser and browser not in config.COOKIE_BROWSERS:
        browser = ''

    config.save_settings({
        'COOKIES_FILE': cookies_file,
        'COOKIES_FROM_BROWSER': browser,
        'DOWNLOADS_DIR': downloads_dir,
        'IMAGES_DIR': request.form.get('images_dir', '').strip(),
        'FFMPEG_PATH': request.form.get('ffmpeg_path', '').strip(),
    })

    from app import apply_paths
    paths = apply_paths(current_app._get_current_object())

    if any(os.environ.get(key) for key in config.OVERRIDABLE):
        flash('Saved. Note: an environment variable is overriding one or more of these.', 'warning')
    else:
        flash(f"Saved. Music now goes to {paths['DOWNLOADS_DIR']}", 'success')

    return redirect(url_for('settings.settings_page'))
