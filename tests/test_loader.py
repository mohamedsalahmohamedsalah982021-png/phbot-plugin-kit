"""Loading a plugin the way phBot does."""

import sys

import pytest

from phbot_kit import PluginHarness, PluginLoadError, load_plugin


def test_loads_plugin_file_and_reads_module_level_names():
    with PluginHarness() as harness:
        plugin = harness.load("tests/plugins/good_plugin.py")
    assert plugin.pName == "kitDemo"
    assert plugin.pVersion == "1.2.0"
    assert plugin.pAuthor == "phbot-plugin-kit"


def test_module_level_code_runs_against_the_fake():
    with PluginHarness() as harness:
        plugin = harness.load("tests/plugins/good_plugin.py")
        harness.assert_logged("Plugin: kitDemo v1.2.0 loaded")
        assert plugin.module.gui.tab_name == "kitDemo"


def test_plugin_module_gets_a_unique_name_per_load():
    with PluginHarness() as harness:
        first = harness.load("tests/plugins/good_plugin.py")
        second = harness.load("tests/plugins/good_plugin.py")
        assert first.name != second.name


def test_fake_modules_are_gone_after_the_harness_closes():
    with PluginHarness() as harness:
        harness.load("tests/plugins/good_plugin.py")
        assert "phBot" in sys.modules
    assert "phBot" not in sys.modules


def test_a_previous_phBot_module_is_restored():
    sentinel = object()
    sys.modules["phBot"] = sentinel
    try:
        with PluginHarness() as harness:
            harness.load("tests/plugins/good_plugin.py")
            assert sys.modules["phBot"] is not sentinel
        assert sys.modules["phBot"] is sentinel
    finally:
        del sys.modules["phBot"]


def test_broken_plugin_raises_plugin_load_error(tmp_path):
    path = tmp_path / "broken.py"
    path.write_text("from phBot import *\ndef broken(:\n", encoding="utf-8")
    with PluginHarness() as harness:
        with pytest.raises(PluginLoadError):
            harness.load(str(path))


def test_plugin_that_raises_on_import_reports_the_traceback(tmp_path):
    path = tmp_path / "raises.py"
    path.write_text("from phBot import *\nraise RuntimeError('boom')\n", encoding="utf-8")
    with PluginHarness() as harness:
        with pytest.raises(PluginLoadError) as info:
            harness.load(str(path))
        assert "RuntimeError" in str(info.value)


def test_two_plugins_share_one_bot():
    with PluginHarness() as harness:
        first = harness.load("tests/plugins/good_plugin.py")
        second = harness.load_source("from phBot import *\npName='second'\npVersion='0.1'\ndef joined_game():\n    log('second joined')\n", filename="second.py")
        harness.joined_game()
        assert first.has("joined_game") and second.has("joined_game")
        harness.assert_logged("second joined")
