"""Loopback process for one test member. No deployment interface."""
import json
import os
from pathlib import Path
import socket
import socketserver
import sqlite3

from cryptography.exceptions import InvalidSignature
from transition import Service, require, pack
from voter import LIMIT, Server
from decisions import UNAVAILABLE

FAILURES = (OSError, sqlite3.Error, ValueError, KeyError, TypeError, IndexError, InvalidSignature)


def handle(request):
    if 'vote' in request:
        return node.replica(request['group']).receive(request['vote'])
    require(request.get('control')==os.environ['CONTROL'])
    op = request['op']
    params = request.get('params',{})
    if op=='ping':
        return True
    if op=='links':
        node.links = set(params['peers']) | {node.name}
        return True
    if op=='inspect':
        journal = node.old if params['group']=='ABC' else node.new
        return journal.prefix()
    if op in ('seal','attest','approve','install','activate'):
        return getattr(node,op)(**params)
    if op=='business':
        try:
            service = node.replica(params['group'])
            return service.propose(params['request'])
        except FAILURES:
            return UNAVAILABLE if params['request']['op']=='use' else False
    if op=='held':
        return getattr(node.replica('ABC'),'held',False)
    if op=='resume':
        node.replica('ABC').held=False
        return True
    raise ValueError('unknown control')


class Endpoint(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(8)
        try:
            wire = self.rfile.readline(LIMIT)
            if not wire.endswith(b'\n'):
                return
            answer = handle(json.loads(wire))
        except FAILURES:
            answer = None
        self.wfile.write(pack(answer)+b'\n')


if __name__=='__main__':
    node = Service(Path.cwd(),**json.loads(os.environ['FIXTURE']))
    with Server(('127.0.0.1',0),Endpoint,bind_and_activate=False) as server:
        server.socket.close()
        server.socket = socket.socket(fileno=int(os.environ['LISTENER']))
        server.server_activate()
        server.serve_forever(poll_interval=.05)
