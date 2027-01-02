"""Runs the built executable as a user would. Offline: everything talks to tests/server.py.

    python3 tests/test_cli.py            # needs build/polyblood
"""
import concurrent.futures, fcntl, glob, gzip, json, os, pty, select, signal, struct, subprocess, sys, tempfile, termios, time, unittest
from pathlib import Path

from server import OTHER, TOKEN, Server, change, snapshot

ROOT = Path(__file__).resolve().parent.parent
BIN = os.environ.get("POLYBLOOD_BIN", str(ROOT / "build" / "polyblood"))
BOOK = json.dumps({"market": "0x1", "asset_id": TOKEN, "timestamp": "1700000000000", "hash": "h", "tick_size": "0.01",
                   "bids": [{"price": "0.40", "size": "10"}, {"price": "0.41", "size": "4"}],
                   "asks": [{"price": "0.50", "size": "20"}, {"price": "0.43", "size": "10"}]})
MARKET = {"id": "7", "question": "Will it rain?\u001b[31m", "slug": "rain", "conditionId": "0xabc", "active": True, "closed": False,
          "outcomes": '["Yes","No"]', "clobTokenIds": json.dumps([TOKEN, OTHER]), "enableOrderBook": True, "feesEnabled": True,
          "feeSchedule": {"exponent": 1, "rate": 0.05, "takerOnly": True}, "orderMinSize": 5}


def run(*args, server=None, env=None, timeout=20):
    e = {k: v for k, v in os.environ.items() if not k.startswith("POLYBLOOD_")}
    e.update(server.env() if server else {})
    e.update(env or {})
    return subprocess.run([BIN, *args], capture_output=True, text=True, env=e, timeout=timeout)


def ok(body):
    return [(200, {"Content-Type": "application/json"}, body if isinstance(body, str) else json.dumps(body))]


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = lambda n: os.path.join(self.dir.name, n)

    def tearDown(self):
        self.dir.cleanup()

    def doc(self, r, code=0, kind=None):
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        d = json.loads(r.stdout)
        self.assertEqual(d["schema"], "polyblood.v1")
        if kind:
            self.assertEqual(d["kind"], kind)
        return d


class Arguments(Case):
    def test_usage_errors_exit_2_and_leave_stdout_empty(self):
        for args in (["nope"], ["book"], ["quote", TOKEN, "--wat"], ["replay"]):
            r = run(*args)
            self.assertEqual((r.returncode, r.stdout), (2, ""), args)
            self.assertTrue(r.stderr)

    def test_bad_values_are_caught_before_any_request(self):
        with Server() as s:
            for args in (["estimate", "buy", TOKEN], ["estimate", "buy", TOKEN, "--shares", "1e3"],
                         ["estimate", "buy", TOKEN, "--shares", "5", "--limit-price", "1.5"], ["quote", "12x"]):
                r = run(*args, server=s)
                self.assertEqual(r.returncode, 2, (args, r.stderr))
            self.assertEqual(s.hits, [])

    def test_version_help_schema_and_capabilities_need_no_network(self):
        self.assertEqual(run("version").stdout, run("--version").stdout.join(["polyblood ", ""]))
        self.assertIn("Read only", run("--help").stdout)
        caps = self.doc(run("capabilities", "--json"), kind="capabilities")
        self.assertTrue(caps["read_only"])
        self.assertFalse(any(c["auth"] or c["mutates"] for c in caps["capabilities"]))
        names = json.loads(run("schema", "list", "--json").stdout)["names"]
        for n in names:
            self.assertEqual(json.loads(run("schema", "show", n).stdout)["properties"]["kind"]["const"], n.removeprefix("feed."))
        self.assertEqual(run("schema", "show", "nope").returncode, 2)

    def test_committed_capabilities_match_the_build(self):
        self.assertEqual(json.loads((ROOT / "capabilities.json").read_text()), json.loads(run("capabilities", "--json").stdout))


class Requests(Case):
    def required(self, d):
        need = json.loads(run("schema", "show", d["kind"]).stdout)["required"]
        self.assertEqual([k for k in need if k not in d], [], d["kind"])

    def test_every_request_command_prints_its_schema(self):
        event = {"id": "3", "title": "Weather", "slug": "weather", "markets": [MARKET]}
        with Server({
            "/book": ok(BOOK), "/markets": ok([MARKET]), "/markets/7": ok(MARKET), "/events/3": ok(event),
            "/markets/keyset": ok({"markets": [MARKET], "next_cursor": "c"}), "/events/keyset": ok({"events": [event]}),
            "/public-search": ok({"events": [event], "pagination": {"hasMore": False}}),
            "/markets/slug/weather": [(404, {}, "{}")], "/events/slug/weather": ok(event),
            "/v2/trades": ok({"data": [{"side": "BUY", "token_id": TOKEN, "size": 1.5, "price": 0.4, "timestamp": 9}], "pagination": {"has_more": False}}),
            "/v2/prices-history": ok({"data": [{"timestamp": 9, "price": 0.4}], "pagination": {"has_more": False}}),
        }) as s:
            commands = {
                "book": ["book", TOKEN], "quote": ["quote", TOKEN], "spread": ["spread", TOKEN], "liquidity": ["liquidity", TOKEN, "--within", "0.05"],
                "estimate": ["estimate", "buy", TOKEN, "--shares", "15"], "history": ["history", TOKEN], "trades": ["trades", "7"],
                "markets": ["markets", "list", "--active"], "market": ["markets", "show", "7"], "events": ["search", "rain & sun"],
                "event": ["resolve", "weather"]}
            for kind, args in commands.items():
                with self.subTest(kind):
                    self.required(self.doc(run(*args, "--json", server=s), kind=kind))
                    text = run(*args, server=s)
                    self.assertEqual(text.returncode, 0)
                    self.assertNotIn("\x1b", text.stdout, "upstream text must not reach the terminal raw")
            agents = {h[1]["User-Agent"] for h in s.hits}
            self.assertEqual(agents, {"polyblood/0.1.0 (+https://github.com/TrebuchetDynamics/polyblood)"})
            self.assertTrue(any("q=rain%20%26%20sun" in h[0] for h in s.hits))

    def test_an_estimate_adds_up_exactly(self):
        with Server({"/book": ok(BOOK), "/markets": ok([MARKET])}) as s:
            d = self.doc(run("estimate", "buy", TOKEN, "--shares", "15", "--json", server=s))
        self.assertEqual((d["gross_usd"], d["average_price"], d["worst_price"]), ("6.8", "0.453333", "0.5"))
        # 10 x 0.05 x 0.43 x 0.57 + 5 x 0.05 x 0.5 x 0.5
        self.assertEqual((d["fee_usd"], d["fee_status"], d["outcome"]), ("0.18505", "estimated", "Yes"))

    def test_unknown_fee_terms_are_unavailable_not_zero(self):
        with Server({"/book": ok(BOOK)}) as s:
            d = self.doc(run("estimate", "sell", TOKEN, "--shares", "5", "--json", server=s))
        self.assertEqual((d["fee_status"], d["fee_usd"]), ("unavailable", None))

    def test_failures_map_to_codes_and_exit_statuses(self):
        cases = [((404, {}, "{}"), 10, "NOT_FOUND", False), ((503, {}, ""), 3, "UPSTREAM_STATUS", True),
                 ((429, {"Retry-After": "0"}, ""), 8, "RATE_LIMITED", True), ((200, {}, "<html>"), 4, "PROTOCOL", False)]
        for answer, code, name, retryable in cases:
            with self.subTest(name), Server({"/book": [answer]}) as s:
                e = self.doc(run("quote", TOKEN, "--json", server=s), code, "error")["error"]
                self.assertEqual((e["code"], e["retryable"]), (name, retryable))
                self.assertEqual(len(s.hits), 3 if retryable else 1, "retries are bounded and only for retryable answers")

    def test_a_passing_outage_is_retried(self):
        with Server({"/book": [(503, {}, ""), (200, {}, BOOK)]}) as s:
            self.assertEqual(run("spread", TOKEN, server=s).stdout, "0.02\n")

    def test_retry_after_is_respected(self):
        with Server({"/book": [(429, {"Retry-After": "1"}, ""), (200, {}, BOOK)]}) as s:
            self.assertEqual(run("spread", TOKEN, server=s).returncode, 0)
            self.assertGreaterEqual(s.hits[1][2] - s.hits[0][2], 0.95)

    def test_a_hanging_service_times_out(self):
        with Server({"/book": [("hang", {}, 3)]}) as s:
            t = time.time()
            e = self.doc(run("quote", TOKEN, "--json", "--timeout-ms", "300", server=s), 3)["error"]
            self.assertEqual(e["code"], "TIMEOUT")
            self.assertLess(time.time() - t, 4)

    def test_cleartext_is_refused_off_this_machine(self):
        r = run("quote", TOKEN, "--json", env={"POLYBLOOD_CLOB_URL": "http://example.com"})
        self.assertEqual(self.doc(r, 3)["error"]["code"], "CONNECT")


class Configuration(Case):
    def test_the_command_line_beats_the_environment_beats_the_file(self):
        with Server({"/book": ok(BOOK)}) as good, Server({"/book": [(404, {}, "{}")]}) as bad:
            url = lambda s: s.env()["POLYBLOOD_CLOB_URL"]
            with open(self.path("c.json"), "w") as f:
                json.dump({**{k[10:].lower(): v for k, v in good.env().items()}, "timeout_ms": 9000}, f)
            file = {"POLYBLOOD_CONFIG": self.path("c.json")}
            self.assertEqual(run("spread", TOKEN, env=file).stdout, "0.02\n")
            self.assertEqual(run("spread", TOKEN, env={**file, "POLYBLOOD_CLOB_URL": url(bad)}).returncode, 10)
        with Server({"/book": [("hang", {}, 2)]}) as slow:
            for args, env in ((["--timeout-ms", "200"], {"POLYBLOOD_TIMEOUT_MS": "60000"}), ([], {"POLYBLOOD_TIMEOUT_MS": "200"})):
                t = time.time()
                self.assertEqual(run("spread", TOKEN, *args, server=slow, env=env).returncode, 3)
                self.assertLess(time.time() - t, 4)

    def test_a_broken_or_missing_named_file_is_reported(self):
        with open(self.path("c.json"), "w") as f:
            f.write("{oops")
        self.assertEqual(run("spread", TOKEN, env={"POLYBLOOD_CONFIG": self.path("c.json")}).returncode, 2)
        self.assertEqual(run("spread", TOKEN, env={"POLYBLOOD_CONFIG": self.path("none")}).returncode, 5)


class Stream(Case):
    def lines(self, r):
        return [json.loads(x) for x in r.stdout.splitlines()]

    def test_a_gap_is_resynchronized_and_replay_agrees(self):
        def script(ws, n):
            ws.wait(lambda t: any('"type":"market"' in x for x in t))
            ws.send(snapshot(10))
            ws.send(change(11, "0.41", "5"))
            ws.send(change(13, "0.42", "5"))
            ws.wait(lambda t: any('"operation":"subscribe"' in x for x in t))
            ws.send(change(14, "0.43", "5"))
            ws.send(snapshot(20, bid="0.44"))
            ws.send(change(21, "0.45", "7"))
            time.sleep(5)
        with Server(script=script) as s:
            r = run("watch", TOKEN, "--json", "--seconds", "2", "--record", self.path("c"), server=s)
        self.assertEqual(r.returncode, 0, r.stderr)
        seen = self.lines(r)
        self.assertEqual([x["best_bid"] for x in seen if x["kind"] == "book" and x["synchronized"]], ["0.4", "0.41", "0.44", "0.45"])
        self.assertIn("resynchronizing", [x.get("state") for x in seen])
        for x in seen:
            if x["kind"] == "book" and not x["synchronized"]:
                self.assertTrue(x["stale"])
        d = self.doc(run("replay", self.path("c"), "--json"), kind="replay")
        self.assertTrue(d["verified"])
        self.assertEqual((d["books"][0]["best_bid"], d["books"][0]["seq"]), ("0.45", 21))

    def test_a_dropped_connection_reconnects_with_fresh_books(self):
        def script(ws, n):
            ws.wait(lambda t: len(t) > 0)
            ws.send(snapshot(100 if n == 1 else 5, epoch=f"e{n}", bid="0.30" if n == 1 else "0.35"))
            time.sleep(0.1 if n == 1 else 5)
            ws.cut()
        with Server(script=script) as s:
            r = run("watch", TOKEN, "--json", "--seconds", "2", "--record", self.path("c"), server=s)
            self.assertEqual(s.connections, 2)
        states = [x["state"] for x in self.lines(r) if x["kind"] == "status"]
        self.assertEqual(states, ["connected", "disconnected", "connected"])
        self.assertEqual([x["reason"] for x in self.lines(r) if x.get("state") == "disconnected"], ["remote_closed"])
        self.assertEqual(self.lines(r)[-1]["best_bid"], "0.35")
        self.assertEqual(run("replay", self.path("c"), "--verify").returncode, 0)

    def test_garbage_frames_do_not_stop_the_stream(self):
        def script(ws, n):
            ws.wait(lambda t: len(t) > 0)
            for x in (snapshot(1), "{nope", '{"event_type":"price_change"}', '{"event_type":"new_thing","a":[1]}', change(2, "0.41", "1")):
                ws.send(x)
            time.sleep(5)
        with Server(script=script) as s:
            r = run("watch", TOKEN, "--json", "--seconds", "1", server=s)
        self.assertEqual(self.lines(r)[-1]["best_bid"], "0.41")
        self.assertEqual(r.stderr.count("refused"), 2)

    def test_giving_up_after_the_allowed_attempts(self):
        r = run("watch", TOKEN, "--json", "--max-attempts", "2", env={"POLYBLOOD_STREAM_URL": "ws://127.0.0.1:9/"})
        last = json.loads(r.stdout.splitlines()[-1])
        self.assertEqual((r.returncode, last["error"]["code"]), (3, "CONNECT"))

    def test_recording_without_a_connection_ends_cleanly(self):
        r = run("record", TOKEN, "-o", self.path("c"), "--seconds", "1", "--json", env={"POLYBLOOD_STREAM_URL": "ws://127.0.0.1:9/"})
        d = self.doc(r, kind="recording")
        self.assertEqual((d["frames"], d["drops"]), (0, 0))
        self.assertEqual(run("replay", self.path("c"), "--verify").returncode, 0)

    def test_absurd_numbers_do_not_crash(self):
        big = str(2**64 - 1)
        self.assertEqual(run("bench", "--export", self.path("s"), "--quick").returncode, 0)
        for args in (["--until-ms", big], ["--at", big], ["--speed", big], ["--depth", big]):
            self.assertIn(run("replay", self.path("s"), *args).returncode, (0, 2, 4), args)
        with Server({"/book": ok(BOOK)}, lambda ws, n: (ws.wait(lambda t: t), ws.send(snapshot(2**64 - 1)), ws.cut())) as s:
            self.assertIn(run("spread", TOKEN, "--timeout-ms", big, server=s).returncode, (0, 2))
            self.assertIn(run("book", TOKEN, "--depth", big, server=s).returncode, (0, 2))
            p = subprocess.Popen([BIN, "watch", TOKEN, "--plain", "--seconds", big, "--depth", big], env={**os.environ, **s.env()}, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            time.sleep(1)
            p.send_signal(signal.SIGTERM)
            _, err = p.communicate(timeout=5)
            self.assertEqual(p.returncode, 130, err)

    def test_interrupting_a_recording_still_seals_it(self):
        def script(ws, n):
            ws.wait(lambda t: len(t) > 0)
            ws.send(snapshot(1))
            time.sleep(10)
        with Server(script=script) as s:
            p = subprocess.Popen([BIN, "record", TOKEN, "-o", self.path("c")], env={**os.environ, **s.env()}, stderr=subprocess.PIPE)
            end = time.time() + 5
            while time.time() < end and not (os.path.exists(self.path("c")) and b'"frame"' in open(self.path("c"), "rb").read()):
                time.sleep(0.02)
            p.send_signal(signal.SIGINT)
            _, err = p.communicate(timeout=5)
        self.assertEqual(p.returncode, 130, err)
        self.assertEqual(run("replay", self.path("c"), "--verify").returncode, 0)
        before = open(self.path("c"), "rb").read()
        self.assertEqual(run("record", TOKEN, "-o", self.path("c")).returncode, 5)
        self.assertEqual(open(self.path("c"), "rb").read(), before)

    @unittest.skipUnless(os.path.exists("/dev/full"), "needs /dev/full")
    def test_a_full_disk_is_reported(self):
        # A link to /dev/full cannot be created exclusively, so standard output stands in for the disk.
        with open("/dev/full", "w") as full:
            self.assertEqual(subprocess.run([BIN, "capabilities"], stdout=full, stderr=subprocess.PIPE).returncode, 5)

    def test_the_live_screen_draws_obeys_keys_and_restores_the_terminal(self):
        def script(ws, n):
            ws.wait(lambda t: len(t) > 0)
            ws.send(snapshot(1))
            ws.send(change(2, "0.41", "5"))
            for i in range(3, 6000):
                ws.send(change(i, "0.39", str(i)))
                time.sleep(0.0005)
            time.sleep(10)
        with Server({"/markets": ok([MARKET])}, script) as s:
            pid, fd = pty.fork()
            if pid == 0:
                os.environ.update(s.env(), TERM="xterm-256color")
                os.execv(BIN, [BIN, "watch", TOKEN])
            fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
            before = termios.tcgetattr(fd)
            out = b""

            def until(what, seconds=5):
                nonlocal out
                end = time.time() + seconds
                while time.time() < end and what not in out:
                    if select.select([fd], [], [], 0.05)[0]:
                        try:
                            out += os.read(fd, 65536)
                        except OSError:
                            break
                self.assertIn(what, out)
            until(b"0.41")
            until(b"LIVE")
            self.assertIn(b"Will it rain? [31m / Yes", out, "control characters are neutralized")
            out = b""
            os.write(fd, b"h")
            until(b"Up/Down scroll")
            out, end = b"", time.time() + 1.5
            while time.time() < end:  # stay up while changes keep arriving
                if select.select([fd], [], [], 0.05)[0]:
                    out += os.read(fd, 65536)
            self.assertGreater(out.count(b"LIVE"), 10)
            out = b""
            os.write(fd, b"q")
            until(b"\x1b[?1049l")
            _, status = os.waitpid(pid, 0)
            self.assertEqual(os.waitstatus_to_exitcode(status), 0)
            self.assertEqual(termios.tcgetattr(fd)[3], before[3])
            os.close(fd)


class Captures(Case):
    def setUp(self):
        super().setUp()
        self.cap = self.path("s")
        self.assertEqual(run("bench", "--export", self.cap, "--quick").returncode, 0)

    def test_replay_is_repeatable_and_seekable(self):
        a, b = run("replay", self.cap, "--json").stdout, run("replay", self.cap, "--json").stdout
        self.assertEqual(a, b)
        d = self.doc(run("replay", self.cap, "--at", "50", "--json"))
        self.assertEqual((d["records"], d["complete"], d["verified"]), (50, False, False))
        self.assertLessEqual(self.doc(run("replay", self.cap, "--until-ms", "100", "--json"))["elapsed_us"], 100_000)
        e = self.doc(run("replay", self.cap, "--at", "50", "--buy", "100", "--json"), kind="estimate")
        self.assertEqual((e["source"], e["filled_shares"]), ("replay", "100"))

    def test_the_committed_sample_still_replays(self):
        self.assertTrue(self.doc(run("replay", str(ROOT / "examples" / "sample.ndjson"), "--json"))["verified"])

    def test_events_are_one_json_object_per_line(self):
        lines = run("replay", self.cap, "--events", "--json").stdout.splitlines()
        records = [json.loads(x).get("record") for x in lines[:-1]]
        self.assertEqual(records, sorted(records))
        self.assertEqual(json.loads(lines[-1])["kind"], "replay")

    def test_damage_is_found(self):
        lines = open(self.cap).read().splitlines(True)

        def damaged(name, content, *flags):
            with open(self.path(name), "w") as f:
                f.write(content)
            return run("replay", self.path(name), "--json", *flags)
        self.assertEqual(damaged("cut", "".join(lines[:-1])).returncode, 4)
        torn = "".join(lines[:100]) + lines[100][:40]
        self.assertEqual(damaged("torn", torn).returncode, 4)
        self.assertFalse(self.doc(damaged("torn2", torn, "--allow-partial"))["verified"])
        self.assertIn("expected record", damaged("gap", "".join(lines[:50] + lines[51:])).stdout)
        self.assertEqual(damaged("edit", "".join(lines[:-3]) + lines[-3].replace('\\"size\\":\\"', '\\"size\\":\\"1') + "".join(lines[-2:])).returncode, 4)
        self.assertEqual(damaged("other", "hello\n").returncode, 4)
        self.assertEqual(run("replay", self.path("missing")).returncode, 5)

    def test_every_benchmark_still_runs_and_checks_itself(self):
        d = self.doc(run("bench", "--quick", "--json"), kind="bench")
        self.assertEqual([r["group"] for r in d["results"]], ["orderbook", "decode", "estimate", "pipeline", "replay"])
        self.assertEqual(len({r["digest"] for r in d["results"] if "digest" in r}), 1)
        self.assertEqual(run("bench", "nope").returncode, 2)


def wide(text, size):
    """The same frame, made `size` bytes longer by a field nobody reads. Random, so it hardly compresses."""
    return text[:-1] + ',"hash":"' + os.urandom(size // 2).hex() + '"}'


class Recordings(Case):
    """Limits, parts and compression of `record`."""

    def stream(self, count=320, size=10_000, pause=0.0):
        """Two books, one of which loses its place half way, then a reconnect."""
        def script(ws, n):
            ws.wait(lambda t: len(t) > 0)
            ws.send(snapshot(10, epoch=f"e{n}"))
            ws.send(snapshot(10, epoch=f"e{n}", token=OTHER))
            for i in range(count):
                # The second book misses a number in the middle and gets no new snapshot.
                ws.send(wide(change(11 + i, "0.41", str(i + 1), epoch=f"e{n}"), size))
                if i < 50 or i == 150:
                    ws.send(change(11 + i, "0.42", str(i + 1), epoch=f"e{n}", token=OTHER))
                time.sleep(pause)
            time.sleep(0.2 if n == 1 else 10)
            ws.cut()
        return Server(script=script)

    def record(self, server, name, *flags, seconds="3", code=0):
        r = run("record", TOKEN, OTHER, "-o", self.path(name), "--seconds", seconds, "--json", *flags, server=server, timeout=40)
        return self.doc(r, code, "recording")

    def verify(self, path, code=0):
        r = run("replay", path, "--verify", "--json")
        self.assertEqual(r.returncode, code, r.stdout)
        return json.loads(r.stdout)

    def text(self, path):
        return [json.loads(x) for x in (gzip.open if path.endswith(".gz") else open)(path, "rt")]

    def check_parts(self, d):
        """Each part stands alone, and begins with exactly the books the one before it sealed."""
        self.assertGreaterEqual(len(d["files"]), 3)
        self.assertEqual(sorted(glob.glob(self.path("*"))), d["files"])
        self.assertEqual(sum(os.path.getsize(x) for x in d["files"]), d["bytes"])
        with tempfile.TemporaryDirectory() as alone:
            frames = records = 0
            before = None
            for i, path in enumerate(d["files"]):
                copy = os.path.join(alone, os.path.basename(path))
                with open(path, "rb") as src, open(copy, "wb") as dst:
                    dst.write(src.read())
                v = self.verify(copy)
                self.assertTrue(v["verified"])
                os.remove(copy)
                lines = self.text(path)
                self.assertEqual(lines[0]["part"], i + 1)
                frames += v["frames"]
                records += v["records"]
                if before:
                    marks = [x for x in lines if x["kind"] == "checkpoint"]
                    self.assertEqual(lines[1:3], marks)
                    start = self.doc(run("replay", path, "--at", "2", "--depth", "1000", "--json"))
                    self.assertEqual([b["synchronized"] for b in start["books"]], [b["live"] for b in before])
                    self.assertEqual([b["seq"] for b in start["books"]], [b["seq"] for b in before])
                    self.assertEqual([(b["bid_levels"], b["ask_levels"]) for b in start["books"]], [(b["bids"], b["asks"]) for b in before])
                before = lines[-1]["books"]
            self.assertEqual((frames, records), (d["frames"], d["records"]))

    def test_every_part_replays_alone(self):
        with self.stream() as s:
            d = self.record(s, "c.ndjson", "--rotate-mb", "1")
        self.assertEqual((os.path.basename(d["file"]), d["file"], d["stopped"]), ("c.0001.ndjson", d["files"][0], "finished"))
        self.assertGreaterEqual(d["drops"], 1)
        self.check_parts(d)
        for path in d["files"][:-1]:
            self.assertLess(os.path.getsize(path), 1_100_000)
        # One of the parts began while the second book was out of step.
        standings = [x["standing"] for p in d["files"] for x in self.text(p) if x["kind"] == "checkpoint"]
        self.assertEqual(set(standings), {"live", "waiting"})

    def test_every_compressed_part_replays_alone(self):
        with self.stream(count=700) as s:
            d = self.record(s, "c.ndjson.gz", "--rotate-mb", "1")
        self.assertTrue(all(x.endswith(".ndjson.gz") for x in d["files"]))
        self.check_parts(d)
        size = sum(len(gzip.open(x).read()) for x in d["files"])
        self.assertLess(d["bytes"] * 1.5, size)

    def test_compression_is_recognised_without_the_name(self):
        with self.stream(count=20) as s:
            d = self.record(s, "c.gz", seconds="1")
        os.rename(d["file"], self.path("plain.ndjson"))
        self.assertTrue(self.verify(self.path("plain.ndjson"))["verified"])

    def test_the_size_limit_seals_the_recording(self):
        for name, flags in (("a.ndjson", []), ("b.ndjson", ["--rotate-mb", "1"]), ("c.ndjson.gz", [])):
            with self.stream(count=900) as s:
                d = self.record(s, name, "--max-mb", "2", *flags, seconds="15", code=5)
            self.assertEqual(d["stopped"], "size_limit")
            self.assertLess(d["elapsed_ms"], 14_000)
            self.assertGreaterEqual(d["bytes"], 2_000_000)
            # Past the limit by at most one frame, or one compressed block, and the seals.
            self.assertLess(d["bytes"], 2_000_000 + (700_000 if name.endswith("gz") else 30_000))
            for path in d["files"]:
                self.assertTrue(self.verify(path)["verified"])

    def test_a_nearly_full_disk_refuses_to_start(self):
        r = run("record", TOKEN, "-o", self.path("c"), "--min-free-mb", str(10**12), "--json")
        self.assertEqual(self.doc(r, 5, "error")["error"]["code"], "LOW_DISK")
        self.assertEqual(os.listdir(self.dir.name), [])

    @unittest.skipUnless(os.path.isdir("/dev/shm") and os.statvfs("/dev/shm").f_bavail * os.statvfs("/dev/shm").f_frsize > 600_000_000, "needs 600 MB in /dev/shm")
    def test_a_disk_that_fills_up_seals_the_recording(self):
        with tempfile.TemporaryDirectory(dir="/dev/shm") as d, self.stream(count=5, pause=0.1) as s:
            v = os.statvfs(d)
            floor = v.f_bavail * v.f_frsize // 1_000_000 - 200
            p = subprocess.Popen([BIN, "record", TOKEN, OTHER, "-o", d + "/c.ndjson", "--min-free-mb", str(floor), "--seconds", "15", "--json"],
                                 env={**os.environ, **s.env()}, stdout=subprocess.PIPE, text=True)
            time.sleep(1.5)
            self.assertIsNone(p.poll())
            with open(d + "/ballast", "wb") as f:
                os.posix_fallocate(f.fileno(), 0, 400_000_000)
            out, _ = p.communicate(timeout=10)
            self.assertEqual((p.returncode, json.loads(out)["stopped"]), (5, "low_disk"))
            self.assertTrue(self.verify(d + "/c.ndjson")["verified"])

    def test_parts_never_replace_a_file(self):
        with open(self.path("c.0002.ndjson"), "w") as f:
            f.write("mine")
        with self.stream() as s:
            r = run("record", TOKEN, OTHER, "-o", self.path("c.ndjson"), "--seconds", "5", "--json", "--rotate-mb", "1", server=s)
        self.assertEqual(self.doc(r, 5, "error")["error"]["code"], "FILE")
        self.assertEqual(open(self.path("c.0002.ndjson")).read(), "mine")
        self.assertTrue(self.verify(self.path("c.0001.ndjson"))["verified"])

    def test_a_crash_costs_only_the_end_of_a_compressed_part(self):
        with self.stream(count=900) as s:
            p = subprocess.Popen([BIN, "record", TOKEN, OTHER, "-o", self.path("c.gz")], env={**os.environ, **s.env()}, stderr=subprocess.DEVNULL)
            end = time.time() + 10
            while time.time() < end and not (os.path.exists(self.path("c.gz")) and os.path.getsize(self.path("c.gz")) > 1_500_000):
                time.sleep(0.02)
            p.kill()
            p.wait()
        self.verify(self.path("c.gz"), code=4)
        d = self.doc(run("replay", self.path("c.gz"), "--allow-partial", "--json"))
        self.assertEqual((d["complete"], d["verified"]), (False, False))
        self.assertGreater(d["frames"], 200)

    def test_damaged_compression_is_found(self):
        with self.stream(count=300) as s:
            self.record(s, "c.gz", seconds="2")
        raw = open(self.path("c.gz"), "rb").read()
        for name, data in (("cut", raw[:len(raw) // 2]), ("flip", raw[:5000] + bytes([raw[5000] ^ 255]) + raw[5001:]),
                           ("tail", raw + b"more"), ("magic", raw[:2]), ("none", b"")):
            with open(self.path(name), "wb") as f:
                f.write(data)
            r = run("replay", self.path(name), "--verify", "--json")
            self.assertEqual((r.returncode, json.loads(r.stdout)["error"]["code"]), (4, "CAPTURE"), name)

    def test_watch_obeys_the_same_limits(self):
        with self.stream(count=900) as s:
            r = run("watch", TOKEN, OTHER, "--json", "--seconds", "15", "--record", self.path("c.ndjson.gz"), "--max-mb", "1", server=s)
        self.assertEqual(r.returncode, 5, r.stderr)
        self.assertIn("size limit", r.stderr)
        self.assertTrue(self.verify(self.path("c.ndjson.gz"))["verified"])


def flat(suite):
    for t in suite:
        yield from flat(t) if isinstance(t, unittest.TestSuite) else [t]


def run_all(module):
    """Runs a module's tests, or those whose names contain the first argument, and exits."""
    # Each test owns its server, files and processes, so they can share the wall clock. The
    # terminal test forks, which is only safe while nothing else is running.
    tests = [t for t in flat(unittest.defaultTestLoader.loadTestsFromModule(module)) if not sys.argv[1:] or sys.argv[1] in t.id()]
    alone = [t for t in tests if "live_screen" in t.id()]

    def one(t):
        r = unittest.TestResult()
        t.run(r)
        return t, r
    results = [one(t) for t in alone]
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        results += pool.map(one, [t for t in tests if t not in alone])
    bad = skipped = 0
    for t, r in results:
        skipped += len(r.skipped)
        for _, why in r.failures + r.errors:
            bad += 1
            print(f"FAIL {t.id()}\n{why}")
    print(f"{len(tests)} tests, {bad} failures, {skipped} skipped")
    sys.exit(1 if bad or not tests else 0)


if __name__ == "__main__":
    run_all(sys.modules[__name__])
