"""``python -m phbot_kit`` runs the linter."""

import sys

from .lint import main

if __name__ == "__main__":
    sys.exit(main())
