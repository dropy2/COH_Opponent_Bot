"Small helpers for writing files safely."

import logging
import os
import tempfile


def write_text(path, text):
    """Write text so a reader never sees a half-written file.

    The text goes to a temporary file that then replaces the target. Windows
    refuses the replacement while another program has the target open, in
    which case the target is written in place instead.
    """
    path = os.path.abspath(path)
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as outfile:
            outfile.write(text)
        os.replace(temporary, path)
    except PermissionError:
        logging.info("%s is in use, writing it in place", path)
        with open(path, "w", encoding="utf-8") as outfile:
            outfile.write(text)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
