"""Test-suite setup: use the package from src/ without installing it.

The fixtures are imported by name rather than declared through
``pytest_plugins``: once the package is installed its ``pytest11`` entry point
registers the same plugin, and declaring it twice makes pytest refuse to start.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "src"))

from phbot_kit.pytest_plugin import (  # noqa: E402,F401
    fake_phbot,
    fake_qtbind,
    load_plugin,
    phbot_harness,
    plugin_lint,
    plugin_source,
    simulator,
)
