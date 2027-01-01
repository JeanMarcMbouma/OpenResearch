"""One offline inbox per attempt. Local decisions and elapsed time are test inputs."""
import hashlib
import json
import secrets

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def encode(*fields):
    return json.dumps(fields, separators=(",", ":")).encode("ascii")


class Buyer:
    def __init__(self):
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes_raw().hex()
        self.ref = secrets.token_hex(16)
        self.route = "local/" + secrets.token_hex(16)
        self.state = "waiting"
        self.age = 0
        self.price = None
        self.record = None
        self.terms = None

    def proposal(self, seller):
        return ["fc-lab-1", "buyer", self.public, "seller", seller, self.ref,
                self.route, "blue-mug", "quote-GBP", "1", "60"]

    def choose(self, terms, seen_seller, approval, allow):
        # seen_seller is a separate observation at this device, never a peer claim.
        if self.state != "waiting":
            return None
        key, self.key = self.key, None
        self.state = "stopped"
        if (allow is not True or not seen_seller or terms != self.proposal(seen_seller)
                or self.age >= 300):
            return None
        try:
            verifier = Ed25519PublicKey.from_public_bytes(bytes.fromhex(seen_seller))
            verifier.verify(bytes.fromhex(approval), encode("ready", terms))
        except (InvalidSignature, TypeError, ValueError):
            return None
        self.seller = verifier
        self.terms = list(terms)
        self.state = "open"
        self.age = 0
        return key.sign(encode("open", self.terms)).hex()

    def release(self):
        self.key = self.seller = self.terms = None

    def advance(self, seconds):
        if type(seconds) is not int or seconds < 0:
            raise ValueError("elapsed seconds must be nonnegative integers")
        self.age += seconds
        if ((self.state == "open" and self.age >= 60)
                or (self.state == "waiting" and self.age >= 300)):
            self.release()
            self.state = "expired"
        if self.state == "used" and self.age >= 120:
            self.record = None
            self.state = "forgotten"

    def stop(self):
        if self.state in ("waiting", "open"):
            self.release()
            self.state = "closed"
        return self.state

    def receive(self, packet):
        if not isinstance(packet, list) or len(packet) != 2:
            return "unavailable"
        digest = hashlib.sha256(encode(*packet)).digest()
        if self.state == "used" and digest == self.record:
            return "already recorded"
        if self.state != "open":
            return "unavailable"
        value, signature = packet
        if type(value) is not int or not 1 <= value <= 999999:
            return "unavailable"
        try:
            self.seller.verify(bytes.fromhex(signature), encode("price", self.terms, str(value)))
        except (InvalidSignature, TypeError, ValueError):
            return "unavailable"
        self.price = value
        self.record = digest
        self.release()
        self.state = "used"
        self.age = 0
        return "recorded"
