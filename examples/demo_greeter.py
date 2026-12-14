"""A demo plugin written the way the phBot docs describe, for the kit's docs.

It greets the party once when the character enters the world, answers "hi" in
party chat, and exposes one walk-script command. It is here to show the shape
of a plugin, not to automate anything.
"""

from phBot import *
import QtBind

pName = 'demoGreeter'
pVersion = '1.0.0'
pAuthor = 'phbot-plugin-kit'
pUrl = 'https://example.invalid/demoGreeter.py'

gui = QtBind.init(__name__, pName)
QtBind.createLabel(gui, 'Greets the party once per login.', 10, 10)
cbxGreet = QtBind.createCheckBox(gui, 'cbxGreet_clicked', 'Greet on login', 10, 40)
txtGreeting = QtBind.createLineEdit(gui, 'Welcome, %s!', 10, 70, 160, 20)
btnHello = QtBind.createButton(gui, 'btnHello_clicked', 'Say hello', 10, 100)

enabled = False
greeted = False
last_name = ''


def cbxGreet_clicked(checked):
    global enabled
    enabled = bool(checked)


def btnHello_clicked():
    phBotChat.Party('hello')


def joined_game():
    global greeted, last_name
    greeted = False
    last_name = ''
    log('%s: character selected' % pName)


def event_loop():
    # joined_game fires before character data exists, so the greeting waits
    # for the first tick that can read a name.
    global greeted, last_name
    if not enabled or greeted:
        return
    data = get_character_data() or {}
    name = data.get('name')
    if not name:
        return
    template = QtBind.text(gui, txtGreeting)
    phBotChat.Party(template % name)
    greeted = True
    last_name = name


def handle_chat(t, player, msg):
    if t == 4 and player and msg.strip().lower() == 'hi':
        phBotChat.Party('hello ' + player)


def handle_joymax(opcode, data):
    return True


def handle_silkroad(opcode, data):
    return True


def greet(args):
    # walk-script line: greet,party
    channel = args[1].lower() if len(args) > 1 else 'party'
    if channel == 'party':
        phBotChat.Party('greetings from the script')
    else:
        phBotChat.All('greetings from the script')
    return 0


log('Plugin: ' + pName + ' v' + pVersion + ' loaded')
