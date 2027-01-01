"""scoræ · partitura hecha de código original.
from scorae import Rack   # the instrument rack (numpy/scipy + Spotify Pedalboard)
SPDX-License-Identifier: GPL-3.0-only"""
from .rack import Rack, mtof

__all__ = ['Rack', 'mtof']
__version__ = '0.1.0'
