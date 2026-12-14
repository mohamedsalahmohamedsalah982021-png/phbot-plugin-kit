"""Broken on purpose: hook names, arity and packet return values."""

from phBot import *
import QtBind

pName = 'badHooks'
pVersion = '2.0'

gui = QtBind.init(__name__, pName)


def handel_chat(t, player, msg):
    log('typo hook')


def event_loop(self):
    log('takes an argument phBot never passes')


def handle_joymax(opcode):
    log('one parameter, and no return')


def handle_silkroad(opcode, data):
    if opcode == 1:
        return
    if opcode == 2:
        return None
    log('falls off the end')
