"""pytest fixtures for phBot plugins.

Registered through the ``pytest11`` entry point, so an installed package gives
you the fixtures without a conftest line. From a source checkout, add
``pytest_plugins = ["phbot_kit.pytest_plugin"]`` to conftest.py.
"""

from __future__ import annotations

from typing import Any, Callable, Dict

import pytest

from .fakebot import FakeBot
from .fakeqt import FakeQtBind
from .harness import PluginHarness
from .lint import lint_source
from .loader import PluginModule
from .simulate import HookSimulator


@pytest.fixture
def fake_phbot() -> FakeBot:
    """A fresh fake phBot, not yet installed as a module."""
    return FakeBot()


@pytest.fixture
def fake_qtbind() -> FakeQtBind:
    """A fresh fake QtBind, not yet installed as a module."""
    return FakeQtBind()


@pytest.fixture
def phbot_harness(fake_phbot: FakeBot, fake_qtbind: FakeQtBind):
    """An open harness with the fake modules installed."""
    with PluginHarness(bot=fake_phbot, qt=fake_qtbind) as harness:
        yield harness


@pytest.fixture
def load_plugin(phbot_harness: PluginHarness) -> Callable[..., PluginModule]:
    """Factory: ``load_plugin(path)`` or ``load_plugin(source, filename=...)``."""

    def _load(path_or_source: Any = None, **kwargs: Any) -> PluginModule:
        if path_or_source is None:
            raise TypeError("load_plugin needs a path or source text")
        text = str(path_or_source)
        if "\n" in text or text.lstrip().startswith(("from ", "import ", "#")):
            return phbot_harness.load_source(text, **kwargs)
        return phbot_harness.load(path_or_source, **kwargs)

    return _load


@pytest.fixture
def simulator(phbot_harness: PluginHarness) -> HookSimulator:
    """A hook simulator bound to the open harness."""
    return HookSimulator(phbot_harness)


@pytest.fixture
def plugin_lint() -> Callable[..., list]:
    """Factory: ``plugin_lint(source)`` returns lint findings."""

    def _lint(source: str, filename: str = "<plugin>") -> list:
        return lint_source(source, filename=filename)

    return _lint


@pytest.fixture
def plugin_source(tmp_path) -> Callable[..., str]:
    """Factory: write plugin source to a temp file and return its path."""

    def _write(source: str, name: str = "plugin.py") -> str:
        path = tmp_path / name
        path.write_text(source, encoding="utf-8")
        return str(path)

    return _write


def pytest_configure(config: Any) -> None:
    config.addinivalue_line("markers", "phbot_plugin: marks tests that load a phBot plugin")
