"""Load a plugin file the way phBot does, but against the fakes.

phBot imports every ``.py`` file in its ``Plugins`` folder, so a plugin is a
plain module whose name is its file name. The loader does the same: it reads
the file, executes it under a unique module name, and leaves the module's
globals untouched. Nothing is written to disk and nothing outside the module
namespace is patched permanently.
"""

from __future__ import annotations

import itertools
import re
import sys
import tokenize
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

from .errors import PhBotKitError, PluginLoadError

_counter = itertools.count(1)


def read_plugin_source(path: Any) -> str:
    """Read a plugin file, honouring a coding cookie, then UTF-8, then cp1252."""
    path = Path(path)
    try:
        with tokenize.open(str(path)) as handle:
            return handle.read()
    except (SyntaxError, UnicodeDecodeError):
        raw = path.read_bytes()
        for encoding in ("utf-8", "cp1252", "latin-1"):
            try:
                return raw.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise PluginLoadError("could not decode %s with utf-8 or cp1252" % path)


def module_name_for(path: Any) -> str:
    """A safe, unique module name derived from the file name."""
    stem = Path(path).stem if path else "plugin"
    stem = re.sub(r"[^0-9A-Za-z_]", "_", stem)
    if not stem or stem[0].isdigit():
        stem = "plugin_" + stem
    return "phbot_plugin_%s_%d" % (stem, next(_counter))


class PluginModule:
    """A loaded plugin: the module object plus what the loader knows about it."""

    def __init__(self, module: Any, path: Optional[Path], source: str) -> None:
        self.module = module
        self.path = path
        self.source = source
        self.name = module.__name__

    # -- module-level plugin names ----------------------------------------
    @property
    def pName(self) -> Optional[str]:
        return getattr(self.module, "pName", None)

    @property
    def pVersion(self) -> Optional[str]:
        return getattr(self.module, "pVersion", None)

    @property
    def pAuthor(self) -> Optional[str]:
        return getattr(self.module, "pAuthor", None)

    @property
    def pUrl(self) -> Optional[str]:
        return getattr(self.module, "pUrl", None)

    # -- hooks -------------------------------------------------------------
    def has(self, hook: str) -> bool:
        return callable(getattr(self.module, hook, None))

    def call(self, hook: str, *args: Any) -> Any:
        return getattr(self.module, hook)(*args)

    def hook_names(self) -> List[str]:
        from .hooks import HOOKS

        return [name for name in HOOKS if self.has(name)]

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "<PluginModule %s %s>" % (self.pName or self.name, self.pVersion or "?")


def load_source(source: str, filename: str = "<plugin>", name: Optional[str] = None) -> PluginModule:
    """Execute plugin source and return the loaded module."""
    module_name = name or module_name_for(filename)
    module = type(sys)(module_name)
    module.__file__ = filename
    module.__loader__ = None
    module.__package__ = ""
    previous = sys.modules.get(module_name)
    sys.modules[module_name] = module
    try:
        code = compile(source, filename, "exec")
        exec(code, module.__dict__)  # noqa: S102 - executing a plugin is the point
    except PhBotKitError:
        if previous is not None:
            sys.modules[module_name] = previous
        else:
            sys.modules.pop(module_name, None)
        raise
    except Exception as exc:
        if previous is not None:
            sys.modules[module_name] = previous
        else:
            sys.modules.pop(module_name, None)
        detail = traceback.format_exc(limit=8)
        raise PluginLoadError(
            "plugin %s failed to import:\n%s" % (filename, detail)
        ) from exc
    path = None if filename.startswith("<") else Path(filename)
    return PluginModule(module, path, source)


def load_plugin(path: Any, name: Optional[str] = None) -> PluginModule:
    """Read and execute a plugin file."""
    path = Path(path)
    if not path.is_file():
        raise PluginLoadError("no plugin file at %s" % path)
    source = read_plugin_source(path)
    return load_source(source, filename=str(path), name=name)


class InstalledFakes:
    """Temporarily put the fake modules in ``sys.modules``.

    Restores whatever was there before, so a test suite can load many plugins
    one after another without leaking a fake into unrelated imports.
    """

    def __init__(self, modules: Dict[str, Any]) -> None:
        self.modules = modules
        self._saved: Dict[str, Any] = {}
        self._missing: List[str] = []

    def __enter__(self) -> "InstalledFakes":
        for name, module in self.modules.items():
            if name in sys.modules:
                self._saved[name] = sys.modules[name]
            else:
                self._missing.append(name)
            sys.modules[name] = module
        return self

    def __exit__(self, *exc_info: Any) -> None:
        for name in self.modules:
            if name in self._saved:
                sys.modules[name] = self._saved[name]
            else:
                sys.modules.pop(name, None)
        return None
