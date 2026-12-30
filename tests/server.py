"""A loopback stand-in for Polymarket that misbehaves on request. Standard library only."""
import base64, hashlib, json, socket, struct, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "71321045679252212594626385532706912750332728571942532289631379312455583992563"
OTHER = "52114319501245915516055106046884209969926127482827954674443846427813813222426"


def snapshot(seq, token=TOKEN, epoch="e1", bid="0.40"):
    return json.dumps([{
        "event_type": "book", "market": "0x1", "asset_id": token, "timestamp": "1700000000000", "hash": "",
        "epoch": epoch, "seq": seq, "tick_size": "0.01",
        "bids": [{"price": bid, "size": "100"}], "asks": [{"price": "0.60", "size": "50"}]}])


def change(seq, price, size, token=TOKEN, epoch="e1", side="BUY"):
    return json.dumps({"event_type": "price_change", "market": "0x1", "timestamp": "1700000000001", "price_changes": [
        {"asset_id": token, "price": price, "size": size, "side": side, "epoch": epoch, "seq": seq}]})


class Socket:
    """The server side of one WebSocket connection."""

    def __init__(self, raw):
        self.raw, self.texts, self.closed, self.answer_pings = raw, [], False, True
        threading.Thread(target=self._read, daemon=True).start()

    def _take(self, n):
        out = b""
        while len(out) < n:
            part = self.raw.recv(n - len(out))
            if not part:
                raise EOFError
            out += part
        return out

    def _read(self):
        try:
            while True:
                head = self._take(2)
                size = head[1] & 127
                if size == 126:
                    size = struct.unpack(">H", self._take(2))[0]
                elif size == 127:
                    size = struct.unpack(">Q", self._take(8))[0]
                mask = self._take(4)
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(self._take(size)))
                op = head[0] & 15
                if op == 8:
                    self.closed = True
                    return
                if op == 1:
                    text = data.decode()
                    self.texts.append(text)
                    if text == "PING" and self.answer_pings:
                        self.send("PONG")
        except (OSError, EOFError):
            self.closed = True

    def send(self, text, op=1):
        data = text.encode()
        head = bytes([128 | op])
        if len(data) < 126:
            head += bytes([len(data)])
        elif len(data) < 65536:
            head += b"\x7e" + struct.pack(">H", len(data))
        else:
            head += b"\x7f" + struct.pack(">Q", len(data))
        try:
            self.raw.sendall(head + data)
        except OSError:
            self.closed = True

    def wait(self, found, seconds=5):
        """Waits until `found(texts)` holds and says whether it did."""
        end = time.time() + seconds
        while time.time() < end:
            if found(self.texts):
                return True
            if self.closed:
                return False
            time.sleep(0.005)
        return False

    def cut(self):
        try:
            self.raw.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


class Server:
    """`routes` maps a path to a list of `(status, headers, body)`; the last one repeats.

    `script(socket, n)` drives the n-th WebSocket connection, counted from one.
    """

    def __init__(self, routes=None, script=None):
        self.routes, self.script, self.hits, self.connections = routes or {}, script, [], 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def do_GET(self):
                if self.headers.get("Upgrade", "").lower() == "websocket":
                    return self.upgrade()
                path = self.path.split("?")[0]
                outer.hits.append((self.path, dict(self.headers), time.time()))
                answers = outer.routes.get(path, [(404, {}, "{}")])
                status, headers, body = answers.pop(0) if len(answers) > 1 else answers[0]
                if status == "hang":
                    time.sleep(body)
                    return
                data = body.encode()
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def upgrade(self):
                key = self.headers["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
                self.send_response(101)
                self.send_header("Upgrade", "websocket")
                self.send_header("Connection", "Upgrade")
                self.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1(key.encode()).digest()).decode())
                self.end_headers()
                self.wfile.flush()
                self.close_connection = True
                outer.connections += 1
                outer.script(Socket(self.connection), outer.connections)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.http.daemon_threads = True
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.port = self.http.server_address[1]

    def env(self):
        web = f"http://127.0.0.1:{self.port}"
        return {"POLYBLOOD_GAMMA_URL": web, "POLYBLOOD_CLOB_URL": web, "POLYBLOOD_DATA_URL": web,
                "POLYBLOOD_STREAM_URL": f"ws://127.0.0.1:{self.port}/ws/market"}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.http.shutdown()
        self.http.server_close()
