"""Local role provisioning. Only public pins and routes enter the shared manifest."""
from ipaddress import IPv4Address, IPv4Network
import json
import os
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from cryptography import x509

import transport
from voting import SEATS, Voter, c, digest, fixed, integer, need, provision, wire

SCHEMA = "ccs26/1"
NETWORKS = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")))


def save(path, blob):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
        f.write(blob)


def key(folder, name):
    return Key.from_private_bytes((folder / (name + ".key")).read_bytes())


def actors(name):
    need(name in set("ABCDT"))
    return "pqRSXYZ" if name == "T" else name


def init(folder, name):
    folder.mkdir(mode=0o700)
    pem = transport.create(folder, name)
    pins = {}
    for actor in actors(name):
        k = Key.generate()
        save(folder / (actor + ".key"), k.private_bytes_raw())
        pins[actor] = k.public_key().public_bytes_raw().hex()
    save(folder / (name + ".json"), wire([SCHEMA, name, pem, pins]))


def validate(manifest):
    schema, pins, certs, routes = fixed(manifest, 4)
    need(schema == SCHEMA and set(routes) == set(SEATS) and set(certs) == set("ABCDT"))
    c.anchor(pins)
    keys = set(pins.values())
    for pem in certs.values():
        public = x509.load_pem_x509_certificate(pem.encode()).public_key().public_bytes_raw().hex()
        need(public not in keys)
        keys.add(public)
    for route in routes.values():
        addr, port = fixed(route, 2)
        need(type(addr) is str and any(IPv4Address(addr) in net for net in NETWORKS))
        integer(port, 1024, 65535)
    need(len(set(map(wire, routes.values()))) == 4)
    return pins, certs, routes


def assemble(exchange):
    pins, certs = {}, {}
    for who in SEATS + "T":
        raw = (exchange / (who + ".json")).read_bytes()
        schema, role, cert, part = fixed(json.loads(raw), 4)
        need(schema == SCHEMA and who == role and set(part) == set(actors(who)))
        need(raw == wire([schema, role, cert, part]))
        pins.update(part)
        certs[who] = cert
    manifest = [SCHEMA, pins, certs, json.loads((exchange / "routes.json").read_bytes())]
    validate(manifest)
    return manifest


def bind(folder, name, exchange, expected):
    manifest = assemble(exchange)
    need(digest(manifest) == expected)
    pins, certs, _ = validate(manifest)
    for actor in actors(name):
        need(key(folder, actor).public_key().public_bytes_raw().hex() == pins[actor])
    transport._context(folder, certs, name, "A" if name == "T" else "T")
    save(folder / "enrolled.json", wire([name, expected, manifest]))
    if name != "T":
        provision(folder, name, pins)
    else:
        import delivery
        delivery.seed(folder)
        for file in ("resource.db", "guard.db"):
            save(folder / (file + ".initial"), (folder / file).read_bytes())


def load(folder):
    name, expected, manifest = fixed(json.loads((folder / "enrolled.json").read_bytes()), 3)
    need(digest(manifest) == expected)
    return name, *validate(manifest)


def serve(folder, ready):
    name, pins, certs, routes = load(folder)
    voter = Voter(folder, name, key(folder, name), pins)
    transport.server(folder, name, certs, *routes[name], voter.handle, ready)
