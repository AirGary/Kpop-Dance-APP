"""Machine-local data locations for the multimodel experiments.

Source videos, frozen detection runs and rendered films never enter Git. Each
location can be overridden with an environment variable; the defaults resolve
to the original macOS layout under the current user's home directory, so
existing commands on that Mac behave exactly as before.

| Variable                       | Default (under ~)                                                  |
|--------------------------------|--------------------------------------------------------------------|
| STAGE_LAB_EXP_ROOT             | .codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb |
| STAGE_LAB_RENDER_R15           | .codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15 |
| STAGE_LAB_FACE_GAP_DIR         | .codex/visualizations/2026/11/19/01a1f23d-14da-75d2-a7e1-37161e571518/face-gap-53-55 |
| STAGE_LAB_FIVE_MEMBER_SOURCE   | Downloads/videoplayback.mp4                                        |
"""
import os
from pathlib import Path
import unittest

_HOME = Path.home()


def _path(variable, default):
    value = os.environ.get(variable)
    return Path(value).expanduser() if value else _HOME / default


EXP_ROOT = _path('STAGE_LAB_EXP_ROOT', '.codex/visualizations/2026/10/28/01a18119-0908-70c1-a306-30d618d92ffb')
RENDER_R15 = _path('STAGE_LAB_RENDER_R15', '.codex/visualizations/2026/11/19/01a1f23d-4542-76f1-89e4-eb1b8fdf03ed/render-r15')
FACE_GAP_DIR = _path('STAGE_LAB_FACE_GAP_DIR', '.codex/visualizations/2026/11/19/01a1f23d-14da-75d2-a7e1-37161e571518/face-gap-53-55')
FIVE_MEMBER_SOURCE = _path('STAGE_LAB_FIVE_MEMBER_SOURCE', 'Downloads/videoplayback.mp4')


def requires(*paths):
    """Skip a test when any machine-local input is absent, naming what is missing."""
    missing = [str(p) for p in paths if not Path(p).exists()]
    return unittest.skipIf(missing, 'local experiment data not present: ' + ', '.join(missing))
