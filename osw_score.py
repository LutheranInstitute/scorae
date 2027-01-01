# Compatibility shim: old cues do `from osw_score import Rack`. The rack now lives in scorae/rack.py.
# SPDX-License-Identifier: GPL-3.0-only
from scorae.rack import *          # noqa: F401,F403
from scorae.rack import Rack, mtof  # noqa: F401
