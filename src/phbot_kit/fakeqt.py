"""A fake ``QtBind`` module.

Widgets are plain Python objects, so a test can create them, read their text,
tick a checkbox and fire its callback without Qt. The call names and argument
order follow the GUI API page (https://plugins.phbot.org/gui-api).
"""

from __future__ import annotations

import types
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .errors import QtBindContractError


@dataclass
class Widget:
    """One fake widget."""

    kind: str
    gui: "Gui"
    text: str = ""
    checked: bool = False
    callback: Optional[str] = None
    items: List[str] = field(default_factory=list)
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "<%s %r>" % (self.kind, self.text)


@dataclass
class Gui:
    """The handle ``QtBind.init`` returns; every UI call takes it first."""

    module_name: str
    tab_name: str
    widgets: List[Widget] = field(default_factory=list)


@dataclass(frozen=True)
class QtCall:
    name: str
    args: tuple
    kwargs: Dict[str, Any]


class FakeQtBind:
    """Records every QtBind call and keeps the widgets it creates."""

    def __init__(self, strict: bool = True) -> None:
        self.strict = strict
        self.guis: List[Gui] = []
        self.widgets: List[Widget] = []
        self.calls: List[QtCall] = []
        self.warnings: List[str] = []
        #: Set by the harness to the loaded module's real __name__ so a plugin
        #: that passes a hardcoded string instead of __name__ is caught.
        self.expected_module_name: Optional[str] = None

    # -- helpers -----------------------------------------------------------
    def _record(self, name: str, *args: Any, **kwargs: Any) -> None:
        self.calls.append(QtCall(name, args, kwargs))

    def _add(self, widget: Widget) -> Widget:
        self.widgets.append(widget)
        widget.gui.widgets.append(widget)
        return widget

    def _widget(self, candidate: Any) -> Widget:
        if isinstance(candidate, Widget):
            return candidate
        raise QtBindContractError("expected a widget from this QtBind, got %r" % (candidate,))

    def gui_for(self, module_name: str) -> Optional[Gui]:
        for gui in self.guis:
            if gui.module_name == module_name:
                return gui
        return None

    def find(self, kind: Optional[str] = None, text: Optional[str] = None) -> List[Widget]:
        """Widgets matching ``kind`` and/or ``text``."""
        out = []
        for w in self.widgets:
            if kind is not None and w.kind != kind:
                continue
            if text is not None and w.text != text:
                continue
            out.append(w)
        return out

    # -- documented API ----------------------------------------------------
    def init(self, module_name: str, tab_name: str) -> Gui:
        self._record("init", module_name, tab_name)
        if self.expected_module_name is not None and module_name != self.expected_module_name:
            message = (
                "QtBind.init was called with %r but the module is %r; the GUI API "
                "requires __name__ so events reach the right module"
                % (module_name, self.expected_module_name)
            )
            self.warnings.append(message)
            if self.strict:
                raise QtBindContractError(message)
        gui = Gui(module_name=module_name, tab_name=tab_name)
        self.guis.append(gui)
        return gui

    def createButton(self, gui: Gui, callback: str, text: str, x: int, y: int) -> Widget:
        self._record("createButton", gui, callback, text, x, y)
        return self._add(Widget("button", gui, text=text, callback=callback, x=x, y=y))

    def createCheckBox(self, gui: Gui, callback: str, text: str, x: int, y: int) -> Widget:
        self._record("createCheckBox", gui, callback, text, x, y)
        return self._add(Widget("checkbox", gui, text=text, callback=callback, x=x, y=y))

    def createLabel(self, gui: Gui, text: str, x: int, y: int) -> Widget:
        self._record("createLabel", gui, text, x, y)
        return self._add(Widget("label", gui, text=text, x=x, y=y))

    def createLineEdit(self, gui: Gui, text: str, x: int, y: int, width: int, height: int) -> Widget:
        self._record("createLineEdit", gui, text, x, y, width, height)
        return self._add(Widget("lineedit", gui, text=text, x=x, y=y, width=width, height=height))

    def createList(self, gui: Gui, x: int, y: int, width: int, height: int) -> Widget:
        self._record("createList", gui, x, y, width, height)
        return self._add(Widget("list", gui, x=x, y=y, width=width, height=height))

    def createCombobox(self, gui: Gui, x: int, y: int, width: int, height: int) -> Widget:
        self._record("createCombobox", gui, x, y, width, height)
        return self._add(Widget("combobox", gui, x=x, y=y, width=width, height=height))

    def setText(self, gui: Gui, widget: Widget, text: str) -> None:
        self._record("setText", gui, widget, text)
        self._widget(widget).text = text

    def setChecked(self, gui: Gui, widget: Widget, state: bool) -> None:
        self._record("setChecked", gui, widget, state)
        self._widget(widget).checked = bool(state)

    def text(self, gui: Any, widget: Any = None) -> str:
        # The docs pass (QtBind, Widget); accepting a lone widget keeps plugin
        # code that passes one argument working.
        self._record("text", gui, widget)
        target = gui if widget is None else widget
        return self._widget(target).text

    def destroy(self, gui: Gui, widget: Widget) -> None:
        self._record("destroy", gui, widget)
        target = self._widget(widget)
        if target in self.widgets:
            self.widgets.remove(target)
        if target in target.gui.widgets:
            target.gui.widgets.remove(target)

    def move(self, gui: Gui, widget: Widget, x: int, y: int) -> None:
        self._record("move", gui, widget, x, y)
        target = self._widget(widget)
        target.x, target.y = x, y

    def isChecked(self, gui: Gui, widget: Widget) -> bool:
        self._record("isChecked", gui, widget)
        target = self._widget(widget)
        if target.kind != "checkbox":
            raise QtBindContractError("isChecked was called on a %s; the GUI API says check boxes only" % target.kind)
        return target.checked

    def clear(self, gui: Gui, widget: Widget) -> None:
        self._record("clear", gui, widget)
        target = self._widget(widget)
        if target.kind == "list":
            target.items = []
        else:
            target.text = ""

    def append(self, gui: Gui, widget: Widget, text: str) -> None:
        self._record("append", gui, widget, text)
        target = self._widget(widget)
        target.items.append(text)
        target.text = text

    def currentIndex(self, gui: Gui, widget: Widget) -> int:
        self._record("currentIndex", gui, widget)
        target = self._widget(widget)
        try:
            return target.items.index(target.text)
        except ValueError:
            return -1

    def remove(self, gui: Gui, widget: Widget, text: str) -> None:
        self._record("remove", gui, widget, text)
        target = self._widget(widget)
        target.items = [item for item in target.items if item != text]

    def removeAt(self, gui: Gui, widget: Widget, index: int) -> None:
        self._record("removeAt", gui, widget, index)
        target = self._widget(widget)
        if 0 <= index < len(target.items):
            del target.items[index]

    def getItems(self, gui: Gui, widget: Widget) -> List[str]:
        self._record("getItems", gui, widget)
        return list(self._widget(widget).items)

    # -- test helpers ------------------------------------------------------
    def check(self, widget: Widget, checked: bool = True) -> None:
        """Tick a check box the way a user would."""
        widget.checked = checked

    def type_text(self, widget: Widget, text: str) -> None:
        """Put text in a line edit the way a user would."""
        widget.text = text

    def click(self, widget: Widget, module: Any = None) -> Any:
        """Fire a button's or check box's callback.

        ``module`` is the loaded plugin module (``PluginModule.module`` or the
        module itself). When it is omitted the callback name is returned
        instead of called, which is useful in a lint-style assertion.
        """
        if widget.callback is None:
            raise QtBindContractError("%r has no callback" % (widget,))
        if module is None:
            return widget.callback
        target = getattr(module, widget.callback, None)
        if target is None or not callable(target):
            raise QtBindContractError("callback %r is not defined in the plugin" % widget.callback)
        if widget.kind == "checkbox":
            return target(widget.checked)
        return target()


def build_qtbind_module(qt: FakeQtBind, name: str = "QtBind") -> types.ModuleType:
    """Build a module object exposing the documented QtBind surface."""
    module = types.ModuleType(name)
    module.__doc__ = "Fake QtBind module provided by phbot-plugin-kit."
    for func_name in (
        "init", "createButton", "createCheckBox", "createLabel", "createLineEdit",
        "createList", "createCombobox", "setText", "setChecked", "text", "destroy",
        "move", "isChecked", "clear", "append", "currentIndex", "remove", "removeAt",
        "getItems",
    ):
        setattr(module, func_name, getattr(qt, func_name))
    module.__all__ = [
        "init", "createButton", "createCheckBox", "createLabel", "createLineEdit",
        "createList", "createCombobox", "setText", "setChecked", "text", "destroy",
        "move", "isChecked", "clear", "append", "currentIndex", "remove", "removeAt",
        "getItems",
    ]
    return module
