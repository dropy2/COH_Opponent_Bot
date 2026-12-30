"Looks up in-game text."

import functools
import logging
import os


@functools.lru_cache(maxsize=16)
def _find_text(path, _modified, key) -> str | None:
    """Finds the line that starts with key. The file is large, so the few
    results that are used are kept until the file is modified."""
    with open(path, 'r', encoding='utf16') as ucs_file:
        for line in ucs_file:
            number, tab, text = line.partition('\t')
            if tab and number.strip() == key:
                return " ".join(text.split())
    return None


class UCS:
    "Processes language UCS file strings and the in game symbolic aliases."

    def __init__(self, ucsPath=None, settings=None) -> None:
        self.ucsPath = ucsPath
        if not ucsPath and settings:
            self.ucsPath = settings.data.get('cohUCSPath')

    def compare_UCS(self, compareString) -> str | None:
        """Returns the text for an alias such as $12345. Anything that has no
        entry, such as the name of a custom map, is returned as it is."""
        if not compareString or not compareString.startswith("$"):
            return compareString
        try:
            if self.ucsPath and os.path.isfile(self.ucsPath):
                text = _find_text(
                    self.ucsPath,
                    os.path.getmtime(self.ucsPath),
                    compareString[1:].strip())
                if text:
                    return text
        except (OSError, UnicodeError):
            logging.exception("Could not read %s", self.ucsPath)
        return compareString
