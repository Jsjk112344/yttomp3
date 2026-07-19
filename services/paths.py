"""Path safety helpers.

Every route that accepts a filesystem path from the browser must run it
through `safe_path` first. Without this, `?path=/etc/passwd` reads arbitrary
files and the metadata write endpoints clobber arbitrary files.
"""

import os

from flask import current_app


def is_within(path, root):
    """True if `path` resolves to something inside `root`.

    Uses os.path.commonpath rather than str.startswith -- startswith treats
    "/data/downloads-secret" as being inside "/data/downloads", which it is not.
    """
    try:
        real_path = os.path.realpath(path)
        real_root = os.path.realpath(root)
        return os.path.commonpath([real_path, real_root]) == real_root
    except (ValueError, OSError):
        # ValueError: paths on different drives (Windows) have no common path.
        return False


def safe_path(user_path, must_exist=True, root=None):
    """Resolve a client-supplied path, or return None if it escapes the root.

    `root` defaults to the configured downloads directory.
    """
    if not user_path:
        return None

    root = root or current_app.config['DOWNLOADS_DIR']
    candidate = os.path.realpath(os.path.join(root, user_path))

    if not is_within(candidate, root):
        return None
    if must_exist and not os.path.isfile(candidate):
        return None
    return candidate


def safe_folder(folder_name):
    """Resolve an album folder name to an absolute path inside downloads."""
    root = current_app.config['DOWNLOADS_DIR']
    if not folder_name or folder_name == '(Root)':
        return root

    candidate = os.path.realpath(os.path.join(root, folder_name))
    if not is_within(candidate, root) or not os.path.isdir(candidate):
        return None
    return candidate
