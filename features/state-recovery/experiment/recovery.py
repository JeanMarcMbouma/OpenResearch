"""Phase 24. Only private synthetic authorisation history crosses this boundary."""
import json
from pathlib import Path
import secrets
import sqlite3
import sys

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.hpke import AEAD, KDF, KEM, Suite

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "view-recovery" / "experiment"))
from protocol import Refused, digest, initial, require, signed, vector, verify, wire
from marker24 import validate

BOX = Suite(KEM.X25519, KDF.HKDF_SHA256, AEAD.AES_256_GCM)
MAX_BYTES = 1_000_000  # Deliberately finite lab profile, no partial imports.


def transfer_context(root, request):
    return wire(["CCS/24/transfer", root, request])


def answer(pins, seat, key, saved, event):
    """Worker reads its own learned chain. Neither head polling nor encryption authorises use."""
    mode, request = vector(event, 2)
    state = verify(pins, saved)
    command = validate(pins, state, request)
    require(not state["waiting"] and seat in set(state["roster"]))
    if mode == "poll":
        body = [state["root"], digest(request), state["height"], state["head"]]
        return [seat, body, signed(key, "24/learned", body)]
    require(mode == "export")
    for n, (proof, _) in enumerate(saved, 1):
        if len(proof) == 3 and proof[1] == request:
            # A later entry must not change which prefix this request identifies.
            recipient = X25519PublicKey.from_public_bytes(bytes.fromhex(command[-1]))
            try:
                packet = BOX.encrypt(wire(saved[:n]), recipient,
                                     transfer_context(state["root"], request))
            except ValueError as error:
                raise Refused() from error
            require(len(packet) <= MAX_BYTES)
            return packet.hex()
    raise Refused()


def decode(packet, private, info):
    require(type(packet) is bytes and 0 < len(packet) <= MAX_BYTES)
    try:
        raw = BOX.decrypt(packet, private, info)
        chain = json.loads(raw)
        require(wire(chain) == raw)
        return chain
    except (InvalidTag, ValueError, RecursionError) as error:
        raise Refused() from error


class Observer:
    """Single local recovery owner. Trusted provisioning is separate from the wiped file."""
    def __init__(self, path, pins, reader, storage_key):
        require(type(pins) is dict and "R" in pins)
        require(isinstance(reader, Ed25519PrivateKey) and isinstance(storage_key, X25519PrivateKey))
        self.pins = dict(pins)
        self.root = initial(self.pins)["root"]
        require(reader.public_key().public_bytes_raw().hex() == pins["R"])
        self.reader = reader
        self.storage = storage_key
        self.disk_info = wire(["CCS/24/local", self.root])
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS snapshot (id INTEGER PRIMARY KEY, payload BLOB)")
        self.pending = self.position = self.private = None

    def begin(self):
        # Starting or restarting an attempt invalidates the last in-memory challenge.
        self.position = None
        self.private = X25519PrivateKey.generate()
        recipient = self.private.public_key().public_bytes_raw().hex()
        command = ["recover", "case-status-lab", "R", secrets.token_hex(32), recipient]
        self.pending = [command, signed(self.reader, "24/request", [self.root, command])]
        return json.loads(wire(self.pending))

    def progress(self):
        if self.position is None:
            return {"state": "pending"}
        return {"state": "verified through", "position": self.position}

    def _archive(self):
        row = self.db.execute("SELECT payload FROM snapshot WHERE id=1").fetchone()
        if not row:
            return []
        chain = decode(row[0], self.storage, self.disk_info)
        state = verify(self.pins, chain)
        require(chain and not state["waiting"] and len(chain[-1][0]) == 3)
        validate(self.pins, state, chain[-1][0][1])
        return chain

    def install(self, packet, interrupt=False):
        """Serial lab API. A valid old archive supplies a continuity check only."""
        require(self.pending is not None)
        chain = decode(packet, self.private, transfer_context(self.root, self.pending))
        state = verify(self.pins, chain)
        require(chain and not state["waiting"] and len(chain[-1][0]) == 3)
        require(chain[-1][0][1] == self.pending)
        sealed = BOX.encrypt(wire(chain), self.storage.public_key(), self.disk_info)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            prior = self._archive()
            require(len(chain) > len(prior))
            require(verify(self.pins, chain[:len(prior)]) == verify(self.pins, prior))
            self.db.execute("INSERT OR REPLACE INTO snapshot VALUES (1,?)", (sealed,))
            if interrupt:
                # Test-only failure after staging, before transaction commit.
                raise InterruptedError()
        self.position = state["height"]
        self.pending = self.private = None
        return self.progress()

    def retrieve(self, sources):
        """Try authorised local transport adapters in turn. A source has no vote here."""
        require(self.pending is not None)
        for fetch in sources:
            try:
                packet = fetch(json.loads(wire(self.pending)))
                if packet is not None:
                    return self.install(packet)
            except (Refused, TimeoutError):
                continue
        return self.progress()

    def close(self):
        self.pending = self.private = self.position = None
        self.db.close()
