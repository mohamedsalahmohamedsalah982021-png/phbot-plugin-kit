"""Errors raised by phbot-plugin-kit."""


class PhBotKitError(Exception):
    """Base class for every error this package raises."""


class PluginLoadError(PhBotKitError):
    """The plugin file could not be imported."""


class HookContractError(PhBotKitError):
    """A hook returned something phBot's own documentation does not describe."""


class QtBindContractError(PhBotKitError):
    """A QtBind call broke a rule stated in the GUI API documentation."""
