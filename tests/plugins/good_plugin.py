"""A small plugin in the shape the phBot docs and plugin write-ups describe.

It is the test suite's stand-in for a real plugin: module-level names, a tab
with widgets, chat and packet hooks, an event_loop tick, and one walk-script
command. It does nothing but log, count and reply.
"""

from phBot import *
import QtBind

pName = 'kitDemo'
pVersion = '1.2.0'
pAuthor = 'phbot-plugin-kit'
pUrl = 'https://example.invalid/kitDemo.py'

gui = QtBind.init(__name__, pName)
QtBind.createLabel(gui, 'Demo plugin used by the test suite.', 10, 10)
cbxEnabled = QtBind.createCheckBox(gui, 'cbxEnabled_clicked', 'Enabled', 10, 40)
txtReply = QtBind.createLineEdit(gui, 'pong', 10, 70, 120, 20)
btnSend = QtBind.createButton(gui, 'btnSend_clicked', 'Say hi', 10, 100)

enabled = False
ticks = 0
sent = []


def cbxEnabled_clicked(checked):
    global enabled
    enabled = bool(checked)


def btnSend_clicked():
    phBotChat.All('hello from ' + pName)


def handle_chat(t, player, msg):
    if not enabled or player is None:
        return
    if msg in sent:
        sent.remove(msg)
        return
    if t == 4 and msg.strip().lower() == 'ping':
        reply = QtBind.text(gui, txtReply)
        phBotChat.Party(reply)
        sent.append(reply)


def handle_joymax(opcode, data):
    if opcode == 0x0BAD:
        return False
    return True


def handle_silkroad(opcode, data):
    return True


def event_loop():
    global ticks
    ticks += 1
    if ticks % 4 == 0:
        data = get_character_data() or {}
        log('tick %d hp %s' % (ticks, data.get('hp')))


def joined_game():
    data = get_character_data() or {}
    log('joined %s' % data.get('name', 'nobody'))


def pksay(args):
    # walk-script line: pksay,party,hello
    if len(args) < 3:
        log('pksay usage: pksay,<channel>,<text>')
        return 0
    channel = args[1].lower()
    text = ','.join(args[2:])
    if channel == 'party':
        phBotChat.Party(text)
    else:
        phBotChat.All(text)
    return 0


log('Plugin: ' + pName + ' v' + pVersion + ' loaded')
