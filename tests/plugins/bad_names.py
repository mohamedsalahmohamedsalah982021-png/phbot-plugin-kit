"""Broken on purpose: missing and non-literal module-level names."""

from phBot import *
import QtBind

pVersion = 1.0
pAuthor = 42
pUrl = 'not-a-url'

gui = QtBind.init('bad_names', 'Bad')


def handle_chat(t, player, msg):
    log('chat')
