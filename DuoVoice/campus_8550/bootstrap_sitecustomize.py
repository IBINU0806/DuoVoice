"""Private PortAudio fallback for the team venv; no system library replacement."""
import ctypes.util
import os
from pathlib import Path
import sys

candidate = os.environ.get('DUOVOICE_PORTAUDIO_LIBRARY')
if sys.platform.startswith('linux') and candidate and Path(candidate).is_file():
    original_find_library = ctypes.util.find_library

    def find_library(name):
        if name == 'portaudio':
            return candidate
        return original_find_library(name)

    ctypes.util.find_library = find_library
