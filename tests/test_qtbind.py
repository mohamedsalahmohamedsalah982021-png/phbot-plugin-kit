"""The fake QtBind: widgets, callbacks and the rules from the GUI API page."""

import pytest

from phbot_kit import QtBindContractError


@pytest.fixture
def plugin(phbot_harness):
    return phbot_harness.load("tests/plugins/good_plugin.py")


def test_init_returns_a_gui_named_after_the_module(phbot_harness, plugin):
    gui = plugin.module.gui
    assert gui.module_name == plugin.name
    assert gui.tab_name == "kitDemo"


def test_widgets_are_created_in_order(phbot_harness, plugin):
    kinds = [w.kind for w in phbot_harness.qt.widgets]
    assert kinds == ["label", "checkbox", "lineedit", "button"]


def test_text_reads_a_line_edit(phbot_harness, plugin):
    assert phbot_harness.qt.text(plugin.module.gui, plugin.module.txtReply) == "pong"
    phbot_harness.qt.type_text(plugin.module.txtReply, "hello")
    assert phbot_harness.qt.text(plugin.module.gui, plugin.module.txtReply) == "hello"


def test_clicking_a_checkbox_calls_the_named_callback(phbot_harness, plugin):
    box = plugin.module.cbxEnabled
    phbot_harness.qt.check(box, True)
    phbot_harness.qt.click(box, plugin.module)
    assert plugin.module.enabled is True
    phbot_harness.qt.check(box, False)
    phbot_harness.qt.click(box, plugin.module)
    assert plugin.module.enabled is False


def test_clicking_a_button_calls_the_named_callback(phbot_harness, plugin):
    phbot_harness.qt.click(plugin.module.btnSend, plugin.module)
    phbot_harness.assert_chat("hello from kitDemo", "all")


def test_click_without_a_module_returns_the_callback_name(phbot_harness, plugin):
    assert phbot_harness.qt.click(plugin.module.btnSend) == "btnSend_clicked"


def test_is_checked_refuses_a_label(phbot_harness, plugin):
    label = phbot_harness.qt.find("label")[0]
    with pytest.raises(QtBindContractError):
        phbot_harness.qt.isChecked(plugin.module.gui, label)


def test_list_helpers(phbot_harness, plugin):
    qt, gui = phbot_harness.qt, plugin.module.gui
    widget = qt.createList(gui, 0, 0, 100, 100)
    qt.append(gui, widget, "a")
    qt.append(gui, widget, "b")
    assert qt.getItems(gui, widget) == ["a", "b"]
    qt.removeAt(gui, widget, 0)
    assert qt.getItems(gui, widget) == ["b"]
    qt.clear(gui, widget)
    assert qt.getItems(gui, widget) == []


def test_init_with_a_hardcoded_module_name_is_refused(phbot_harness):
    with pytest.raises(QtBindContractError) as info:
        phbot_harness.load_source(
            "from phBot import *\nimport QtBind\npName='x'\npVersion='1.0'\ngui = QtBind.init('x', 'Tab')\n",
            filename="hardcoded.py",
        )
    assert "__name__" in str(info.value)
