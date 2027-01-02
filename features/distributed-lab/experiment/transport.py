"""One framed call per TLS connection. Private network, synthetic data only.

Driver outcomes:
  None means the service supplied no usable answer, including handler refusal.
  OSError covers TCP, TLS (including failed pins), timeout and premature EOF.
  ValueError covers invalid role configuration or an invalid JSON frame.
Unexpected local configuration or programming errors may propagate. No error
or timeout establishes whether a command committed. Never retry it blindly.
"""
from datetime import datetime, timedelta, timezone
import json
import os
import socket
import ssl
from time import monotonic

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
from cryptography.x509.oid import ExtendedKeyUsageOID as Usage, NameOID


VOTERS = frozenset("ABCD")
ROLES = VOTERS | {"T"}
LIMIT = 1 << 20


def _identity(name):
    if name not in ROLES:
        raise ValueError("unknown role")
    return f"{name.lower()}.ccs26.invalid"


def _save(path, data):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(data)


def create(folder, name):
    """Use a new private directory per operator. Exchange only the returned PEM."""
    identity = _identity(name)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, identity)])
    key = Key.generate()
    now = datetime.now(timezone.utc)
    usage = Usage.CLIENT_AUTH if name == "T" else Usage.SERVER_AUTH
    cert = (x509.CertificateBuilder()
            .subject_name(subject).issuer_name(subject).public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=7))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(identity)]), critical=False)
            .add_extension(x509.ExtendedKeyUsage([usage]), critical=True)
            .sign(key, None))
    pem = cert.public_bytes(Encoding.PEM)
    _save(folder / "tls.key", key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    _save(folder / "tls.pem", pem)
    return pem.decode("ascii")


def _context(folder, certs, local, peer):
    if set(certs) != ROLES or {local, peer} - ROLES or (local == "T") == (peer == "T"):
        raise ValueError("invalid transport roles")
    keys = set()
    for role, pem in certs.items():
        cert = x509.load_pem_x509_certificate(pem.encode("ascii"))
        names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        if (names.get_values_for_type(x509.DNSName) != [_identity(role)] or
                cert.public_bytes(Encoding.PEM).decode("ascii") != pem):
            raise ValueError("role certificate mismatch")
        keys.add(cert.public_key().public_bytes_raw())
    if len(keys) != len(ROLES) or (folder / "tls.pem").read_bytes() != certs[local].encode():
        raise ValueError("duplicate key or wrong local certificate")
    proto = ssl.PROTOCOL_TLS_CLIENT if local == "T" else ssl.PROTOCOL_TLS_SERVER
    ctx = ssl.SSLContext(proto)
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_cert_chain(folder / "tls.pem", folder / "tls.key")
    ctx.load_verify_locations(cadata=certs[peer])
    if local != "T":
        ctx.num_tickets = 0
    return ctx, ssl.PEM_cert_to_DER_cert(certs[peer])


def _pin(conn, expected):
    if conn.getpeercert(binary_form=True) != expected:
        raise ssl.SSLError("unexpected peer")


def _budget(conn, deadline):
    left = deadline - monotonic()
    if left <= 0:
        raise TimeoutError("RPC timeout")
    conn.settimeout(left)


def _read(conn, size, deadline):
    data = bytearray()
    while len(data) < size:
        _budget(conn, deadline)
        chunk = conn.recv(size - len(data))
        if not chunk:
            raise ConnectionError("truncated frame")
        data.extend(chunk)
    return bytes(data)


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _receive(conn, deadline):
    size = int.from_bytes(_read(conn, 4, deadline), "big")
    if not 0 < size <= LIMIT:
        raise ValueError("frame length")
    data = _read(conn, size, deadline)
    try:
        value = json.loads(data)
    except RecursionError as exc:
        raise ValueError("frame nesting") from exc
    if _encode(value) != data:
        raise ValueError("noncanonical frame")
    return value


def _send(conn, value, deadline):
    data = _encode(value)
    if len(data) > LIMIT:
        raise ValueError("oversize frame")
    _budget(conn, deadline)
    conn.sendall(len(data).to_bytes(4, "big") + data)


def server(folder, name, certs, host, port, handle, ready):
    """A single serial voter. Neither host names nor RPC data select trusted pins."""
    ctx, expected = _context(folder, certs, name, "T")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((host, port))
        listener.listen(16)
        ready(listener.getsockname()[1])
        while True:
            raw, _ = listener.accept()
            deadline = monotonic() + 5
            try:
                with raw:
                    _budget(raw, deadline)
                    with ctx.wrap_socket(raw, server_side=True) as conn:
                        _pin(conn, expected)
                        try:
                            request = _receive(conn, deadline)
                            result = handle(request) if type(request) is list else None
                        except Exception:
                            # Never send internal details to the driver.
                            result = None
                        _send(conn, result, deadline)
            except (OSError, ValueError, TypeError, RecursionError):
                continue


def call(folder, certs, name, host, port, request, timeout=3):
    """The T driver checks the expected voter identity independent of routing."""
    if type(request) is not list:
        raise ValueError("expected array")
    ctx, expected = _context(folder, certs, "T", name)
    deadline = monotonic() + timeout
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
        raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        _budget(raw, deadline)
        raw.connect((host, port))
        _budget(raw, deadline)
        with ctx.wrap_socket(raw, server_hostname=_identity(name)) as conn:
            _pin(conn, expected)
            _send(conn, request, deadline)
            return _receive(conn, deadline)
