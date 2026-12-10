"""Minimal Chrome DevTools Protocol client over a hand-rolled WebSocket.

Deliberately dependency free: only the Python standard library is used, so the
skill works on a fresh machine with nothing but Python and a browser. If the
optional third-party ``websocket-client`` package happens to be installed it is
preferred, otherwise the RFC 6455 implementation below is used.
"""
from __future__ import annotations

import base64
import json
import os
import socket
import ssl
import struct
import time
import urllib.error
import urllib.request
from collections import deque
from urllib.parse import urlsplit

MAX_FRAME = 1 << 26


class CDPError(RuntimeError):
    """A DevTools command failed or the connection dropped."""


def _is_timeout(error):
    """Both the standard socket timeout and the websocket-client one mean idle."""
    if isinstance(error, (socket.timeout, TimeoutError)):
        return True
    return type(error).__name__ in {"WebSocketTimeoutException", "TimeoutError"}


# --------------------------------------------------------------- WebSocket


class _Socket:
    """Text-frame WebSocket client, enough for local CDP traffic."""

    def __init__(self, url, timeout=30):
        parsed = urlsplit(url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "wss" else 80)
        path = parsed.path + ("?" + parsed.query if parsed.query else "")
        raw = socket.create_connection((host, port), timeout=timeout)
        if parsed.scheme == "wss":
            context = ssl.create_default_context()
            raw = context.wrap_socket(raw, server_hostname=host)
        self.sock = raw
        self.buffer = b""
        key = base64.b64encode(os.urandom(16)).decode()
        request = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n"
        )
        raw.sendall(request.encode())
        head = self._read_until(b"\r\n\r\n")
        status = head.split(b"\r\n", 1)[0].decode("latin-1")
        if "101" not in status:
            raw.close()
            raise CDPError(f"WebSocket handshake failed: {status}")

    def _read_until(self, marker):
        while marker not in self.buffer:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise CDPError("Connection closed during handshake")
            self.buffer += chunk
        head, self.buffer = self.buffer.split(marker, 1)
        return head

    def _read_exact(self, count):
        while len(self.buffer) < count:
            chunk = self.sock.recv(max(65536, count - len(self.buffer)))
            if not chunk:
                raise CDPError("Connection closed")
            self.buffer += chunk
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def send(self, text):
        payload = text.encode("utf-8")
        header = bytearray([0x81])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 1 << 16:
            header.append(0x80 | 126)
            header += struct.pack("!H", length)
        else:
            header.append(0x80 | 127)
            header += struct.pack("!Q", length)
        mask = os.urandom(4)
        header += mask
        masked = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _frame(self):
        first, second = self._read_exact(2)
        opcode = first & 0x0F
        masked = second & 0x80
        length = second & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._read_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._read_exact(8))[0]
        if length > MAX_FRAME:
            raise CDPError(f"Frame too large: {length}")
        mask = self._read_exact(4) if masked else None
        data = self._read_exact(length)
        if mask:
            data = bytes(byte ^ mask[index % 4] for index, byte in enumerate(data))
        return opcode, data

    def recv(self):
        """Return the next text message, or None when the peer closed."""
        chunks = []
        while True:
            opcode, data = self._frame()
            if opcode == 0x8:
                return None
            if opcode == 0x9:
                self._control(0xA, data)
                continue
            if opcode == 0xA:
                continue
            chunks.append(data)
            if opcode & 0x80 or opcode in (0x1, 0x2):
                try:
                    return b"".join(chunks).decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise CDPError(f"Bad frame payload: {exc}") from exc

    def _control(self, opcode, data=b""):
        mask = os.urandom(4)
        masked = bytes(byte ^ mask[index % 4] for index, byte in enumerate(data))
        self.sock.sendall(bytes([0x80 | opcode, 0x80 | len(data)]) + mask + masked)

    def settimeout(self, seconds):
        self.sock.settimeout(seconds)

    def close(self):
        try:
            self._control(0x8, struct.pack("!H", 1000))
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


def _connect(url, timeout):
    try:
        from websocket import create_connection  # type: ignore
    except ImportError:
        return _Socket(url, timeout=timeout)
    return create_connection(url, timeout=timeout, suppress_origin=True)


# --------------------------------------------------------------- DevTools


class CDP:
    """Browser level DevTools session with flat target sessions."""

    def __init__(self, ws_url, timeout=30):
        self.ws = _connect(ws_url, timeout)
        self.timeout = timeout
        self.counter = 0
        self.events = deque()

    def send(self, method, params=None, session=None):
        self.counter += 1
        payload = {"id": self.counter, "method": method, "params": params or {}}
        if session:
            payload["sessionId"] = session
        self.ws.send(json.dumps(payload))
        return self.counter

    def call(self, method, params=None, session=None, timeout=None):
        message_id = self.send(method, params, session)
        deadline = time.time() + (timeout or self.timeout)
        while time.time() < deadline:
            self.ws.settimeout(max(0.5, deadline - time.time()))
            try:
                raw = self.ws.recv()
            except Exception as exc:  # noqa: BLE001 - normalise backend specific errors
                if _is_timeout(exc):
                    break
                raise CDPError(f"{method}: {exc}") from exc
            if not raw:
                break
            message = json.loads(raw)
            if message.get("id") != message_id:
                if message.get("method") in {"Network.requestWillBeSent", "Network.loadingFinished"}:
                    self.events.append(message)
                continue
            if "error" in message:
                raise CDPError(f"{method}: {message['error'].get('message')}")
            return message.get("result")
        raise CDPError(f"{method}: no response in time")

    def next_event(self, wait):
        """Return the next protocol event, or None on timeout."""
        if self.events:
            return self.events.popleft()
        self.ws.settimeout(max(0.2, wait))
        try:
            raw = self.ws.recv()
        except Exception as exc:  # noqa: BLE001 - idle timeouts arrive in several types
            if _is_timeout(exc):
                return None
            raise CDPError(f"event stream: {exc}") from exc
        if not raw:
            return None
        return json.loads(raw)

    def close(self):
        self.ws.close()


def devtools_ws(port, process, timeout=30):
    """Wait for the DevTools endpoint of a freshly started browser."""
    url = f"http://127.0.0.1:{port}/json/version"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and process.poll() is None:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                data = json.loads(response.read().decode("utf-8"))
            if data.get("webSocketDebuggerUrl"):
                return data["webSocketDebuggerUrl"]
        except (urllib.error.URLError, OSError, ValueError):
            pass
        time.sleep(0.5)
    raise CDPError(f"Chromium did not expose its local DevTools endpoint (exit={process.poll()})")
