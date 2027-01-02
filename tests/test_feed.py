"""Runs `polyblood feed` as another program would, against tests/server.py. Offline.

    python3 tests/test_feed.py [substring]     # needs build/polyblood
"""
import fcntl, json, os, signal, subprocess, sys, threading, time, unittest
from pathlib import Path

from server import OTHER, TOKEN, Server, change, snapshot

ROOT = Path(__file__).resolve().parent.parent
BIN = os.environ.get("POLYBLOOD_BIN", str(ROOT / "build" / "polyblood"))


class Feed:
    """A running feed. Lines are collected as they come unless `reading` is false."""

    def __init__(self, server, *args, reading=True):
        # As a careful parent would start it: nothing inherited but what it needs.
        self.p = subprocess.Popen([BIN, "feed", *args], env=server.env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.lines, self.times = [], []
        self.reader = threading.Thread(target=self._read, daemon=True)
        if reading:
            self.reader.start()

    def _read(self):
        for raw in self.p.stdout:
            line = json.loads(raw)
            assert line["schema"] == "polyblood.feed.v1", line
            self.times.append(time.time())
            self.lines.append(line)

    def send(self, command, *tokens, **more):
        self.raw(json.dumps({"command": command, **({"tokens": list(tokens)} if tokens else {}), **more}))

    def raw(self, text):
        self.p.stdin.write(text.encode() + b"\n")
        self.p.stdin.flush()

    def all(self, kind, **fields):
        return [x for x in list(self.lines) if x["kind"] == kind and all(x.get(k) == v for k, v in fields.items())]

    def wait(self, kind, count=1, seconds=8, **fields):
        """The `count`-th matching line, once it has come."""
        end = time.time() + seconds
        while time.time() < end:
            found = self.all(kind, **fields)
            if len(found) >= count:
                return found[count - 1]
            time.sleep(0.005)
        raise AssertionError(f"no {kind} {fields} #{count}; got {[x for x in self.lines if x['kind'] != 'heartbeat'][-12:]}")

    def rss_kb(self):
        return int(next(x for x in open(f"/proc/{self.p.pid}/status") if x.startswith("VmRSS")).split()[1])

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait()
        for f in (self.p.stdin, self.p.stdout, self.p.stderr):
            try:
                f.close()
            except OSError:
                pass


def subscribed(ws, token=TOKEN):
    """Waits until the client has asked for `token`, on opening or later."""
    return ws.wait(lambda texts: any(token in t and "unsubscribe" not in t for t in texts))


class Protocol(unittest.TestCase):
    def test_a_book_says_everything_a_reader_needs(self):
        def script(ws, n):
            subscribed(ws)
            ws.send(json.dumps([{"event_type": "book", "asset_id": TOKEN, "timestamp": "1700000000000", "epoch": "e1", "seq": 7, "tick_size": "0.01",
                                 "bids": [{"price": f"0.{i:02}", "size": "1.5"} for i in range(1, 31)], "asks": [{"price": "0.60", "size": "50"}]}]))
            time.sleep(10)
        with Server(script=script) as s, Feed(s) as f:
            self.assertEqual(f.wait("ready")["depth"], 20)
            f.send("add", TOKEN)
            f.wait("status", state="added", token=TOKEN)
            b = f.wait("book")
            self.assertEqual((b["token"], b["sequence"], b["epoch"], b["generation"]), (TOKEN, 7, "e1", 1))
            self.assertEqual((b["synchronized"], b["stale"], b["tick_size"], b["upstream_time_ms"]), (True, False, "0.01", 1700000000000))
            self.assertEqual((len(b["bids"]), b["bid_levels"], b["ask_levels"], b["truncated"]), (20, 30, 1, True))
            self.assertEqual((b["bids"][0], b["asks"]), ({"price": "0.3", "shares": "1.5"}, [{"price": "0.6", "shares": "50"}]))
            self.assertRegex(b["received_at"], r"^20\d\d-\d\d-\d\dT[\d:.]+Z$")
            self.assertEqual(f.wait("heartbeat", synchronized=1)["state"], "live")

    def test_what_upstream_left_out_is_null(self):
        def script(ws, n):
            subscribed(ws)
            ws.send(json.dumps({"event_type": "book", "asset_id": TOKEN, "bids": [], "asks": []}))
            time.sleep(10)
        with Server(script=script) as s, Feed(s) as f:
            f.send("add", TOKEN)
            b = f.wait("book")
            self.assertEqual([b[k] for k in ("sequence", "epoch", "tick_size", "upstream_time_ms")], [None] * 4)
            self.assertEqual((b["bids"], b["bid_levels"], b["truncated"]), ([], 0, False))

    def test_tokens_change_on_one_connection(self):
        def script(ws, n):
            subscribed(ws)
            ws.send(snapshot(1))
            subscribed(ws, OTHER)
            ws.send(snapshot(1, OTHER, bid="0.20"))
            ws.wait(lambda t: any("unsubscribe" in x and TOKEN in x for x in t))
            ws.send(change(2, "0.41", "5"))
            ws.send(change(2, "0.21", "5", OTHER))
            time.sleep(10)
        with Server(script=script) as s, Feed(s) as f:
            time.sleep(0.3)
            self.assertEqual(s.connections, 0, "nothing to follow yet")
            f.send("add", TOKEN)
            f.wait("book", token=TOKEN)
            f.send("add", OTHER)
            f.wait("book", token=OTHER)
            f.send("remove", TOKEN)
            f.wait("status", state="removed", token=TOKEN)
            f.wait("book", token=OTHER, sequence=2)
            self.assertEqual(f.all("book", token=TOKEN, sequence=2), [])
            self.assertEqual((s.connections, f.wait("heartbeat", tokens=1)["bad_frames"]), (1, 0))

    def test_a_wrong_command_changes_nothing_and_is_answered(self):
        with Server(script=lambda ws, n: time.sleep(5)) as s, Feed(s) as f:
            for bad in ("{", "[]", '{"command":"buy","tokens":["1"]}', '{"command":"add"}', '{"command":"add","tokens":["x1"]}',
                        '{"command":"add","tokens":["5","5"]}', '{"command":"resync","tokens":[]}', '{"command":"add","tokens":"5"}'):
                f.raw(bad)
            f.send("add", *[str(i) for i in range(1, 202)])
            f.wait("error", count=9)
            self.assertEqual({(x["error"]["code"], x["error"]["fatal"]) for x in f.all("error")}, {("INVALID_ARGUMENT", False)})
            self.assertEqual((f.all("status"), s.connections), ([], 0))

    def test_an_endless_command_line_ends_the_feed(self):
        with Server() as s, Feed(s) as f:
            try:
                f.raw("x" * 200_000)
            except BrokenPipeError:
                pass
            self.assertTrue(f.wait("error")["error"]["fatal"])
            self.assertEqual(f.p.wait(5), 2)


    def test_every_line_has_the_fields_its_schema_promises(self):
        def script(ws, n):
            subscribed(ws)
            ws.send(snapshot(1))
            time.sleep(10)
        with Server(script=script) as s, Feed(s) as f:
            f.raw("?")
            f.send("add", TOKEN)
            for kind in ("ready", "error", "status", "book", "heartbeat"):
                line = f.wait(kind)
                shown = subprocess.run([BIN, "schema", "show", f"feed.{kind}"], capture_output=True, text=True, check=True).stdout
                self.assertEqual(sorted(json.loads(shown)["required"]), sorted(line), kind)


class Pace(unittest.TestCase):
    def test_books_are_coalesced_to_the_newest(self):
        def script(ws, n):
            subscribed(ws)
            ws.send(snapshot(0))
            for i in range(1, 1501):
                ws.send(change(i, "0.41", str(i)))
                time.sleep(0.001)
            time.sleep(10)
        with Server(script=script) as s, Feed(s) as f:
            f.send("add", TOKEN)
            last = f.wait("book", sequence=1500)
            self.assertEqual(last["bids"][0]["shares"], "1500")
            at = [t for t, x in zip(f.times, f.lines) if x["kind"] == "book"]
            self.assertGreater(len(at), 3)
            self.assertLess(len(at), 30)
            # The reader's own clock wobbles, so look at the whole run as well as each step.
            self.assertGreaterEqual((at[-1] - at[0]) / (len(at) - 1), 0.245)
            self.assertGreater(min(b - a for a, b in zip(at, at[1:])), 0.2)

    def test_both_outcomes_of_one_message_leave_together(self):
        def script(ws, n):
            subscribed(ws, OTHER)
            ws.send(snapshot(0))
            ws.send(snapshot(0, OTHER))
            for i in range(1, 1000):
                a, b = (json.loads(change(i, "0.41", str(i), t))["price_changes"][0] for t in (TOKEN, OTHER))
                ws.send(json.dumps({"event_type": "price_change", "timestamp": "1700000000001", "price_changes": [a, b]}))
                time.sleep(0.001)
            time.sleep(10)
        with Server(script=script) as s, Feed(s) as f:
            f.send("add", TOKEN, OTHER)
            f.wait("book", token=OTHER, sequence=999)
            one, two = ([x["sequence"] for x in f.all("book", token=t) if x["sequence"]] for t in (TOKEN, OTHER))
            self.assertEqual(one, two)

    def test_a_slow_reader_gets_every_status_and_only_the_newest_book(self):
        done = threading.Event()

        def script(ws, n):
            subscribed(ws)
            ws.send(json.dumps([{"event_type": "book", "asset_id": TOKEN, "timestamp": "1", "epoch": "e1", "seq": 0, "tick_size": "0.001",
                                 "bids": [{"price": f"0.{i:03}", "size": "123456.789"} for i in range(1, 401)], "asks": []}]))
            for i in range(1, 15001):
                ws.send(change(i, "0.401", str(i)))
                if i % 10 == 0:
                    time.sleep(0.004)
            ws.send(change(15005, "0.401", "1"))  # a gap while nobody reads
            ws.wait(lambda t: any('"operation":"subscribe"' in x for x in t))
            ws.send(snapshot(40000, bid="0.44"))
            done.set()
            time.sleep(20)
        with Server(script=script) as s, Feed(s, reading=False) as f:
            fcntl.fcntl(f.p.stdout, fcntl.F_SETPIPE_SZ, 4096)  # room for about four books
            f.send("add", TOKEN)
            time.sleep(2)
            early = f.rss_kb()
            self.assertTrue(done.wait(40), "a stuck reader must not stop the feed")
            time.sleep(1)
            self.assertLess(f.rss_kb() - early, 1024)
            f.reader.start()
            self.assertEqual(f.wait("book", sequence=40000)["bids"][0]["price"], "0.44")
            states = [x["state"] for x in f.all("status", token=TOKEN)]
            self.assertEqual(states, ["added", "synchronized", "stale", "synchronized"])
            self.assertLess(len(f.all("book")), 10, "books nobody read are not kept")

    def test_a_reader_that_never_reads_is_given_up(self):
        with Server(script=lambda ws, n: time.sleep(30)) as s, Feed(s, reading=False) as f:
            line = json.dumps({"command": "resync", "tokens": []}) + "\n"  # each is answered with an error
            try:
                for _ in range(40):
                    f.p.stdin.write(line.encode() * 400)
                    f.p.stdin.flush()
            except BrokenPipeError:
                pass
            self.assertEqual(f.p.wait(10), 5)


class Ending(unittest.TestCase):
    def quiet(self, ws, n):
        subscribed(ws)
        ws.send(snapshot(1))
        time.sleep(30)

    def test_it_ends_with_its_input(self):
        with Server(script=self.quiet) as s, Feed(s) as f:
            f.send("add", TOKEN)
            f.wait("book")
            f.p.stdin.close()
            self.assertEqual(f.p.wait(3), 0)
            f.reader.join(2)
            self.assertEqual((f.lines[-1]["state"], f.lines[-1]["reason"]), ("stopped", "input_closed"))
            self.assertEqual(f.p.stderr.read(), b"")

    def test_it_ends_while_it_cannot_connect(self):
        class Nowhere:
            env = staticmethod(lambda: {"POLYBLOOD_STREAM_URL": "ws://127.0.0.1:9/"})
        with Feed(Nowhere) as f:
            f.send("add", TOKEN)
            self.assertEqual(f.wait("status", state="disconnected", count=2)["reason"], "connect_failed")
            f.p.stdin.close()
            self.assertEqual(f.p.wait(3), 0)

    def test_it_ends_on_stop_and_on_a_signal(self):
        with Server(script=self.quiet) as s:
            with Feed(s) as f:
                f.send("add", TOKEN)
                f.wait("book")
                f.send("stop")
                self.assertEqual(f.p.wait(3), 0)
            with Feed(s) as f:
                f.wait("ready")
                f.p.send_signal(signal.SIGTERM)
                self.assertEqual(f.p.wait(3), 130)

    def test_it_ends_when_its_reader_is_gone(self):
        with Server(script=self.quiet) as s, Feed(s, reading=False) as f:
            f.p.stdout.close()
            self.assertEqual(f.p.wait(5), 5)

    def test_it_ends_when_its_parent_is_killed(self):
        code = ("import subprocess,sys,time;p=subprocess.Popen([sys.argv[1],'feed'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL);"
                "print(p.pid,flush=True);time.sleep(60)")
        with Server(script=self.quiet) as s:
            parent = subprocess.Popen([sys.executable, "-c", code, BIN], env=s.env(), stdout=subprocess.PIPE)
            child = int(parent.stdout.readline())
            self.assertTrue(os.path.exists(f"/proc/{child}"))
            parent.kill()
            parent.communicate()
            end = time.time() + 5
            while time.time() < end and running(child):
                time.sleep(0.02)
            self.assertFalse(running(child), "no orphan may stay behind")


def running(pid):
    try:
        return open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


if __name__ == "__main__":
    from test_cli import run_all
    run_all(sys.modules[__name__])
