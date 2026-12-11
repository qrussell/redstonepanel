"""World maps (1.30): finding a server's map tool, keeping its web server on this machine,
serving the map on the join site's address (never the panel's), the map cookie, join page maps
without players, and the panel's own drawing. Run: python -m unittest discover -s tests"""
import contextlib
import gzip
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

TMP = tempfile.mkdtemp(prefix="rp-test-worldmap-")
os.environ.setdefault("RP_LOG_FILE", os.path.join(TMP, "panel.log"))
os.environ.setdefault("RP_DATA_DIR", os.path.join(TMP, "data"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import auth                  # noqa: E402
from core import backups               # noqa: E402
from core import cluster               # noqa: E402
from core import grants as G           # noqa: E402
from core import joinpage as J         # noqa: E402
from core import manager as M          # noqa: E402
from core import mapdraw as D          # noqa: E402
from core import mapsite as S          # noqa: E402
from core import modports as MP        # noqa: E402
from core import worldmap as W         # noqa: E402

BLUEMAP_WEB = 'accept-download: false\nip: "0.0.0.0"\nport: 8100\nwebroot: "bluemap/web"\n'
SQUAREMAP = "settings:\n  internal-webserver:\n    enabled: true\n    bind: 0.0.0.0\n    port: 8080\n"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rp-map-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.server = os.path.join(self.tmp, "minecraft-java")
        os.makedirs(self.server)
        self.jars = []
        patches = [
            mock.patch.object(M, "_check_server", lambda s: None),
            mock.patch.object(M, "get_server_dir", lambda s: self.server),
            mock.patch.object(M, "write_log", lambda *a, **k: None),
            mock.patch.object(W, "SETTINGS_FILE", os.path.join(self.tmp, "world-maps.json")),
            mock.patch.object(W, "_jar_ids", lambda s: set(self.jars)),
            mock.patch.object(W, "_kind", lambda s: ("paper", None)),
            mock.patch.object(W, "_running", lambda s: False),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def put(self, rel, data):
        path = os.path.join(self.server, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode())
        return path

    def text(self, rel):
        with open(os.path.join(self.server, rel)) as f:
            return f.read()

    def body(self, reply):
        if reply.chunks is None:
            return reply.body
        try:
            return b"".join(reply.chunks)
        finally:
            reply.close()


class ConfigText(unittest.TestCase):
    def test_set_value_keeps_the_rest_of_the_line(self):
        out = W.set_value('ip: "0.0.0.0" # who can reach it\nport: 8100\n', "hocon", ("ip",), "127.0.0.1")
        self.assertEqual(out, 'ip: "127.0.0.1" # who can reach it\nport: 8100\n')

    def test_nested_yaml(self):
        out = W.set_value(SQUAREMAP, "yaml", ("settings", "internal-webserver", "bind"), "127.0.0.1", False)
        self.assertIn("    bind: 127.0.0.1\n", out)
        self.assertIn("    port: 8080\n", out)

    def test_missing_nested_key_waits_for_the_tool(self):
        self.assertIsNone(W.set_value("settings:\n  other: 1\n", "yaml",
                                      ("settings", "internal-webserver", "bind"), "127.0.0.1"))

    def test_missing_top_level_key_is_added(self):
        self.assertEqual(W.set_value("port: 8100\n", "hocon", ("ip",), "127.0.0.1"), 'port: 8100\nip: "127.0.0.1"\n')

    def test_listens_locally(self):
        self.assertTrue(W.listens_locally("bluemap", 'ip: "127.0.0.1"\n'))
        self.assertTrue(W.listens_locally("dynmap", "webserver-bindaddress: localhost\n"))
        self.assertFalse(W.listens_locally("bluemap", 'ip: "0.0.0.0"\n'))
        self.assertFalse(W.listens_locally("nothing", 'ip: "127.0.0.1"\n'))


class Finding(Base):
    def test_nothing(self):
        self.assertEqual(W.detect("minecraft-java"), [])
        self.assertIsNone(W.current("minecraft-java"))

    def test_bluemap_by_config(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)
        found = W.detect("minecraft-java")
        self.assertEqual([f["id"] for f in found], ["bluemap"])
        self.assertEqual(found[0]["port"], 8100)
        self.assertFalse(found[0]["local"])

    def test_squaremap_by_jar_before_config(self):
        self.jars = ["squaremap"]
        self.assertEqual(W.current("minecraft-java")["id"], "squaremap")

    def test_web_folder_never_leaves_the_server(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB.replace("bluemap/web", "../../etc"))
        found = W.detect("minecraft-java")[0]
        self.assertNotIn("..", found["web"])

    def test_drawn_map_for_vanilla(self):
        W._store("minecraft-java", drawn=True)
        cur = W.current("minecraft-java", kind="vanilla")
        self.assertTrue(cur["drawn"])
        self.assertEqual(cur["web"], W.DRAWN_DIR + "/web")
        self.assertIsNone(W.current("minecraft-java", kind="paper"))     # a plugin server uses its plugin


class KeepingItLocal(Base):
    def test_sync_moves_the_web_server_to_this_machine(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)
        W._store("minecraft-java", local_only=True)
        with mock.patch.object(W, "_bluemap_reload", lambda s: None):
            W.sync("minecraft-java")
        self.assertIn('ip: "127.0.0.1"', self.text("plugins/BlueMap/webserver.conf"))

    def test_a_map_added_by_hand_keeps_its_address(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)
        with mock.patch.object(W, "_bluemap_reload", lambda s: None):
            W.sync("minecraft-java")
        self.assertIn('ip: "0.0.0.0"', self.text("plugins/BlueMap/webserver.conf"))

    def test_textures_only_after_the_admin_agreed(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)
        self.put("plugins/BlueMap/core.conf", "accept-download: false\n")
        with mock.patch.object(W, "_bluemap_reload", lambda s: None):
            W.sync("minecraft-java")
            self.assertIn("accept-download: false", self.text("plugins/BlueMap/core.conf"))
            W._store("minecraft-java", accept_download=True)
            W.sync("minecraft-java")
        self.assertIn("accept-download: true", self.text("plugins/BlueMap/core.conf"))

    def add_bluemap(self):
        with mock.patch("core.catalog.install", lambda *a, **k: {"installed": [], "notes": []}), \
                mock.patch.object(W, "_site_changed", lambda: None), \
                mock.patch.object(W, "_bluemap_reload", lambda s: False):
            return W.add("minecraft-java", "bluemap", accept_download=True)

    def test_adding_bluemap_writes_its_first_settings(self):
        # BlueMap keeps settings it finds on its first start, so one restart starts the map
        self.put("plugins/bluemap.jar", b"x")
        self.add_bluemap()
        self.assertIn("accept-download: true", self.text("plugins/BlueMap/core.conf"))
        self.assertIn('ip: "127.0.0.1"', self.text("plugins/BlueMap/webserver.conf"))
        self.assertTrue(W.detect("minecraft-java")[0]["local"])

    def test_bluemaps_own_settings_are_left_alone(self):
        self.put("plugins/BlueMap/core.conf", "accept-download: false\nrender-thread-count: 3\n")
        self.add_bluemap()
        self.assertEqual(self.text("plugins/BlueMap/core.conf"), "accept-download: false\nrender-thread-count: 3\n")
        self.assertFalse(os.path.exists(os.path.join(self.server, "plugins/BlueMap/webserver.conf")))

    def test_a_restart_is_asked_for_until_the_server_starts_again(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)
        W._store("minecraft-java", local_only=True)
        with mock.patch.object(W, "_running", lambda s: True), \
                mock.patch.object(W, "_bluemap_reload", lambda s: False):          # no RCON
            W.sync("minecraft-java")
            with mock.patch.object(W.services, "started_at", lambda s: int(time.time()) - 600, create=True):
                self.assertTrue(W.restart_needed("minecraft-java"))
            with mock.patch.object(W.services, "started_at", lambda s: int(time.time()) + 5, create=True):
                self.assertFalse(W.restart_needed("minecraft-java"))
            self.assertFalse(W.restart_needed("minecraft-java"))                   # and it stays cleared

    def test_bluemap_reload_needs_no_restart(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)
        W._store("minecraft-java", local_only=True)
        with mock.patch.object(W, "_running", lambda s: True), \
                mock.patch.object(W, "_bluemap_reload", lambda s: True):
            W.sync("minecraft-java")
            self.assertFalse(W.restart_needed("minecraft-java"))

    def test_a_local_map_port_is_never_opened(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB.replace("0.0.0.0", "127.0.0.1"))
        ports = [p for p in MP.server_ports("minecraft-java") if p.get("mod") == "bluemap"]
        self.assertEqual([p["local"] for p in ports], [True])
        self.assertEqual(MP.firewall_rules("minecraft-java"), set())


class Serving(Base):
    def setUp(self):
        super().setUp()
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)

    def test_first_page(self):
        self.put("bluemap/web/index.html", "<html>map</html>")
        r = W.serve_local("minecraft-java", "")
        self.assertEqual(r.status, 200)
        self.assertEqual(r.headers["Content-Type"], "text/html; charset=utf-8")
        self.assertEqual(self.body(r), b"<html>map</html>")

    def test_gzip_tile(self):
        self.put("bluemap/web/maps/world/tiles/0/x1/z2.prbm.gz", gzip.compress(b"tile"))
        r = W.serve_local("minecraft-java", "maps/world/tiles/0/x1/z2.prbm")
        self.assertEqual(r.status, 200)
        self.assertEqual(r.headers["Content-Encoding"], "gzip")
        self.assertEqual(gzip.decompress(self.body(r)), b"tile")

    def test_tile_not_drawn_yet(self):
        self.assertEqual(W.serve_local("minecraft-java", "maps/world/tiles/0/x9/z9.prbm").status, 204)

    def test_resting_server_has_empty_live_data(self):
        r = W.serve_local("minecraft-java", "maps/world/live/players.json")
        self.assertEqual(json.loads(r.body), {"players": []})

    def test_players_hidden_for_join_visitors(self):
        live = {"players": [{"name": "Alex", "position": {"x": 1}}], "other": 1}
        self.put("bluemap/web/maps/world/live/players.json", json.dumps(live))
        shown = json.loads(self.body(W.serve_local("minecraft-java", "maps/world/live/players.json")))
        self.assertEqual(shown["players"][0]["name"], "Alex")
        hidden = json.loads(self.body(W.serve_local("minecraft-java", "maps/world/live/players.json", players=False)))
        self.assertEqual(hidden, {"players": [], "other": 1})

    def test_dynmap_updates_lose_players_and_chat(self):
        d = {"currentcount": 2, "players": [{"name": "Alex"}],
             "updates": [{"type": "tile", "name": "t"}, {"type": "chat", "message": "hi"}]}
        self.assertEqual(json.loads(W._no_players(json.dumps(d).encode())),
                         {"currentcount": 0, "players": [], "updates": [{"type": "tile", "name": "t"}]})

    @unittest.skipIf(os.name == "nt", "symlinks")
    def test_symlink_out_of_the_server_is_refused(self):
        outside = os.path.join(self.tmp, "secret.txt")
        with open(outside, "w") as f:
            f.write("secret")
        os.makedirs(os.path.join(self.server, "bluemap/web"), exist_ok=True)
        os.symlink(outside, os.path.join(self.server, "bluemap/web/leak.txt"))
        r = W.serve_local("minecraft-java", "leak.txt")
        self.assertNotEqual(r.status, 200)
        self.assertNotIn(b"secret", self.body(r) or b"")

    def test_only_looking(self):
        self.assertEqual(W.serve_local("minecraft-java", "", method="POST").status, 405)

    def test_no_map(self):
        os.remove(os.path.join(self.server, "plugins/BlueMap/webserver.conf"))
        self.assertEqual(W.serve_local("minecraft-java", "").status, 404)


class Cookie(Base):
    USER = {"username": "alex", "source": "panel", "role": "admin"}

    def setUp(self):
        super().setUp()
        p = mock.patch.object(auth, "account_role", lambda src, name: "admin" if name == "alex" else None)
        p.start()
        self.addCleanup(p.stop)

    def test_ticket_is_for_one_map(self):
        t = W.make_ticket("local", "minecraft-java", self.USER)
        self.assertTrue(W.read_ticket(t, "local", "minecraft-java"))
        self.assertIsNone(W.read_ticket(t, "local", "minecraft-other"))
        self.assertIsNone(W.read_ticket(t, "n-abcd", "minecraft-java"))

    def test_ticket_is_not_a_cookie_and_cookie_is_not_a_session(self):
        t = W.make_ticket("local", "minecraft-java", self.USER)
        self.assertIsNone(W.read_viewer(t, "local", "minecraft-java"))
        v = W.make_viewer(W.read_ticket(t, "local", "minecraft-java"))
        self.assertIsNone(W.read_ticket(v, "local", "minecraft-java"))
        self.assertEqual(W.read_viewer(v, "local", "minecraft-java")["username"], "alex")

    def test_ticket_expires(self):
        t = W.make_ticket("local", "minecraft-java", self.USER)
        with mock.patch.object(time, "time", lambda: 10 ** 12):
            self.assertIsNone(W.read_ticket(t, "local", "minecraft-java"))

    def test_removed_account_loses_the_map(self):
        v = W.make_viewer(W.read_ticket(W.make_ticket("local", "minecraft-java", dict(self.USER, username="gone")),
                                        "local", "minecraft-java"))
        self.assertIsNone(W.read_viewer(v, "local", "minecraft-java"))

    def test_site_flow(self):
        self.put("plugins/BlueMap/webserver.conf", BLUEMAP_WEB)
        self.put("bluemap/web/index.html", "<html>map</html>")
        S._rate.clear()
        base = "/map/local/minecraft-java/"
        self.assertEqual(S.handle("GET", base, "", "198.51.100.1", "", {}, True).status, 403)
        t = W.make_ticket("local", "minecraft-java", self.USER)
        r = S.handle("GET", base, "t=" + t, "198.51.100.1", "", {}, True)
        self.assertEqual(r.status, 303)
        cookie = r.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn(f"Path={base}", cookie)
        self.assertIn("Secure", cookie)
        value = cookie.split(";")[0].split("=", 1)[1]
        r = S.handle("GET", base, "", "198.51.100.1", f"{S.MAP_COOKIE}={value}", {}, True)
        self.assertEqual(r.status, 200)
        self.assertIn("frame-ancestors", r.headers["Content-Security-Policy"])
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        other = S.handle("GET", "/map/local/minecraft-other/", "", "198.51.100.1", f"{S.MAP_COOKIE}={value}", {}, True)
        self.assertEqual(other.status, 403)
        self.assertEqual(S.handle("POST", base, "", "198.51.100.1", "", {}, True).status, 405)

    def test_ping_for_the_map_card(self):
        S._rate.clear()
        r = S.handle("GET", "/map/_rp/ping", "", "198.51.100.1", "", {}, True)
        self.assertEqual(r.status, 204)
        self.assertEqual(r.headers["Cross-Origin-Resource-Policy"], "cross-origin")
        self.assertEqual(S.handle("POST", "/map/_rp/ping", "", "198.51.100.1", "", {}, True).status, 405)

    def test_paths(self):
        self.assertTrue(S.is_map_path("/map/local/minecraft-java/"))
        self.assertTrue(S.is_map_path("/join/survival/map/"))
        self.assertFalse(S.is_map_path("/map/local/../etc/"))
        self.assertFalse(S.is_map_path("/api/servers"))
        self.assertIsNone(S._sub("/a/../b"))
        self.assertIsNone(S._sub("/a%2F..%2Fb"))


class JoinPages(unittest.TestCase):
    KEY = "local/minecraft-java"

    def cfg(self, **kw):
        return dict(J.defaults("minecraft-java"), **kw)

    def test_map_is_off_until_the_page_shows_it(self):
        self.assertFalse(J.abilities(self.cfg(), self.KEY, None)["map"])
        self.assertTrue(J.abilities(self.cfg(show_map=True), self.KEY, None)["map"])

    def test_by_permission_the_map_needs_its_tick(self):
        rows = [{"who": J.ANYONE, "see": True, "start": False, "stop": False, "map": False}]
        cfg = self.cfg(show_map=True, access="permission", rules=rows)
        self.assertFalse(J.abilities(cfg, self.KEY, None)["map"])
        cfg["rules"][0]["map"] = True
        self.assertTrue(J.abilities(cfg, self.KEY, None)["map"])
        cfg["show_map"] = False
        self.assertFalse(J.abilities(cfg, self.KEY, None)["map"])

    def test_players_hidden_by_default(self):
        self.assertFalse(self.cfg()["map_players"])

    def test_nothing_includes_map(self):
        self.assertIn("map", J.NOTHING)


class Plumbing(unittest.TestCase):
    def test_map_tiles_are_left_out_of_backups(self):
        for p in ("bluemap/web/maps/world/tiles/0/x.prbm", "plugins/squaremap/web/tiles/world/0/0_0.png"):
            self.assertTrue(any(p.startswith(x) for x in backups.SKIP_MAP_PREFIXES), p)

    def test_node_map_files_are_cluster_only(self):
        self.assertEqual(G.rule_for("GET", "/api/cluster/maps/{server_name}/{path:path}"), "node")
        self.assertFalse(cluster.proxy_allowed("GET", "/api/cluster/maps/minecraft-java/index.html"))

    def test_routes(self):
        self.assertEqual(G.rule_for("GET", "/api/servers/{server_name}/map"), "view")
        self.assertEqual(G.rule_for("POST", "/api/servers/{server_name}/map/add"), "admin")
        self.assertEqual(G.rule_for("POST", "/api/servers/{server_name}/map/draw"), "settings")


class Drawing(Base):
    def test_world_stamp_changes_with_the_world(self):
        world = os.path.join(self.server, "world")
        self.put("world/region/r.0.0.mca", b"a")
        first = D.world_stamp(world)
        self.assertEqual(first, D.world_stamp(world))
        os.utime(os.path.join(world, "region/r.0.0.mca"), (time.time() + 60, time.time() + 60))
        self.assertNotEqual(first, D.world_stamp(world))

    def test_timer_unit(self):
        text = D._timer_unit("minecraft-java", "03:15")
        self.assertIn("*-*-* 03:15:00", text)

    def test_bedrock_maps_are_lit_evenly(self):
        self.assertNotIn("ambient-light", D.map_config("/w", "overworld"))
        conf = D.map_config("/w", "nether", converted=True)
        self.assertIn('dimension: "minecraft:the_nether"', conf)
        self.assertIn("ignore-missing-light-data: true", conf)
        self.assertIn("ambient-light: 1.0", conf)

    def test_an_unexplored_world_says_so(self):
        base = os.path.join(self.server, W.DRAWN_DIR)
        self.assertEqual(D.hires_tiles(base), 0)
        self.assertIn("nothing to show yet", D.describe({"state": "done", "finished": 1, "tiles": 0}))
        self.put(W.DRAWN_DIR + "/web/maps/overworld/tiles/0/x0/z0.prbm.gz", b"x")
        self.put(W.DRAWN_DIR + "/web/maps/overworld/tiles/1/x0/z0.png", b"x")
        self.assertEqual(D.hires_tiles(base), 1)

    def test_java_25_for_bluemap(self):
        with mock.patch("core.javaservers.installed_javas", lambda: {21: "/j21/bin/java"}), \
                mock.patch.object(M, "_is_java", lambda s: False):
            with self.assertRaises(D.DrawError):
                D.choose_java("minecraft-java")
        with mock.patch("core.javaservers.installed_javas", lambda: {21: "/j21/bin/java", 25: "/j25/bin/java"}), \
                mock.patch.object(M, "_is_java", lambda s: False):
            self.assertEqual(D.choose_java("minecraft-java"), "/j25/bin/java")

    def state_here(self):
        for name, value in (("STATE_DIR", os.path.join(self.tmp, "map-draw")),):
            p = mock.patch.object(D, name, value)
            p.start()
            self.addCleanup(p.stop)
        W._store("minecraft-java", drawn=True, accept_download=True)

    def test_the_timer_skips_a_turn_and_clears_old_failures(self):
        """1.30.1: a timer run that finds a drawing running exits 0 (no "has failed" alert), and a
        good drawing clears a timer run that failed before."""
        import run as R
        self.state_here()
        os.makedirs(D.STATE_DIR, exist_ok=True)
        with mock.patch("core.mapdraw.system.lock", side_effect=BlockingIOError), \
                mock.patch.object(D.services, "reset_failed") as reset:
            with self.assertRaises(D.Busy):
                D.run("minecraft-java")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                R.map_draw_cmd("minecraft-java")         # no SystemExit: the unit doesn't fail
            self.assertIn("skipped", out.getvalue())
            reset.assert_not_called()
        with mock.patch.object(D, "_draw", lambda *a: {"stamp": 5.0, "tiles": 3}), \
                mock.patch.object(D.services, "reset_failed") as reset:
            with contextlib.redirect_stdout(io.StringIO()):
                R.map_draw_cmd("minecraft-java", now=True)
        reset.assert_called_once_with("redstonepanel-map@minecraft-java.service", timeout=10)

    def test_a_drawing_keeps_its_tile_count_and_output(self):
        self.state_here()
        with mock.patch.object(D, "_draw", lambda *a: {"stamp": 5.0, "tiles": 0}):
            st = D.run("minecraft-java", now=True)
        self.assertEqual((st["state"], st["tiles"]), ("done", 0))
        self.assertIn("nothing to show yet", D.describe(st))
        # The output is the panel's own file: read directly, not as the game account
        self.assertIn("drawing the map of minecraft-java", st["tail"])
        self.assertIn("drawing the map of minecraft-java", D.read_log("minecraft-java"))

    def test_a_skipped_check_says_so(self):
        self.state_here()
        with mock.patch.object(D, "_draw", lambda *a: {"stamp": 5.0, "tiles": 3}):
            D.run("minecraft-java", now=True)
        with mock.patch.object(D, "_draw", lambda *a: {"skipped": True}):
            st = D.run("minecraft-java")
        self.assertIn("hasn't changed", D.describe(st))
        self.assertIn("nothing new to draw", D.read_log("minecraft-java"))

    def test_draw_now_shows_as_drawing_at_once(self):
        # The Map tab only follows a drawing (polls) when it sees one running
        self.state_here()
        ok = mock.Mock(returncode=0, stdout="", stderr="")
        with mock.patch.object(D.services, "run_detached", lambda *a, **k: ok):
            D.start("minecraft-java")
        st = D.status("minecraft-java")
        self.assertEqual((st["state"], st.get("pid")), ("drawing", None))
        # A drawing that never wrote its pid doesn't stay "drawing" for ever
        D._write_state("minecraft-java", started=int(time.time()) - D.START_GRACE - 5)
        self.assertEqual(D.status("minecraft-java")["state"], "failed")

    def test_draw_now_that_cant_start_leaves_the_status(self):
        self.state_here()
        D._write_state("minecraft-java", state="done", finished=7, started=6)
        bad = mock.Mock(returncode=1, stdout="", stderr="no systemd")
        with mock.patch.object(D.services, "run_detached", lambda *a, **k: bad):
            with self.assertRaises(D.DrawError):
                D.start("minecraft-java")
        self.assertEqual(D.status("minecraft-java")["state"], "done")

    def test_bluemaps_settings_are_written_with_the_game_accounts_rights(self):
        # ...but BlueMap itself runs outside that switch (its output goes to the panel's own log)
        entered, depth = [], [0]

        class Switch:
            def __enter__(self):
                entered.append(True)
                depth[0] += 1

            def __exit__(self, *a):
                depth[0] -= 1
                return False

        def first_run(server, argv, cwd, **k):          # BlueMap writes its defaults
            self.assertEqual(depth[0], 0)
            self.put(W.DRAWN_DIR + "/config/core.conf", "accept-download: false\nmetrics: true\n")
            self.put(W.DRAWN_DIR + "/config/webserver.conf", "enabled: true\nwebroot: \"web\"\n")
            return mock.Mock(returncode=1)
        with mock.patch.object(D.system, "game_files", lambda *a, **k: Switch()):
            conf = D.prepare_config("minecraft-java", self.server, {"overworld": "/w"}, "/j/java", "/b.jar",
                                    ["overworld"], run=first_run)
        self.assertGreaterEqual(len(entered), 2)
        core = self.text(W.DRAWN_DIR + "/config/core.conf")
        self.assertIn("accept-download: true", core)
        self.assertIn("metrics: false", core)
        self.assertIn("enabled: false", self.text(W.DRAWN_DIR + "/config/webserver.conf"))
        self.assertTrue(os.path.isfile(os.path.join(conf, "maps", "overworld.conf")))

    def test_pins_are_checked(self):
        for tool in (D.BLUEMAP, D.CHUNKER):
            self.assertTrue(tool["url"].startswith("https://github.com/"), tool)
            self.assertRegex(tool["sha256"], r"^[0-9a-f]{64}$")
            self.assertIn(tool["version"], tool["file"])


if __name__ == "__main__":
    unittest.main()


class MakingLand(Base):
    """1.30: the land the map shows is made while an admin looks at it (core/mapgen.py)."""

    def setUp(self):
        super().setUp()
        from core import mapgen as G2
        self.G = G2
        self.sent = []
        patches = [mock.patch.object(G2, "STATE_DIR", os.path.join(self.tmp, "map-gen")),
                   mock.patch.object(G2, "_running", lambda s: True),
                   mock.patch.object(G2, "_edition", lambda s: "java"),
                   mock.patch.object(G2, "_sender", lambda s, e: self.sent.append),
                   mock.patch.object(G2, "WAIT", {"java": 0, "bedrock": 0}),
                   mock.patch.object(G2, "PAUSE", 0),
                   mock.patch.object(G2, "_redraw", lambda s: None)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        G2._jobs.clear()

    def wait(self):
        t = self.G._jobs["minecraft-java"]["thread"]
        t.join(300)                 # a capped request makes ~1,000 squares, each saved to a file:
                                    # a Windows VM with antivirus scanning took over 60 s
        self.assertFalse(t.is_alive())

    def test_squares_nearest_first_and_the_zoom_out_limit(self):
        sq = self.G.squares_for(10, 10, 100, 1000, 256)
        self.assertEqual(sq[0], (0, 0))
        self.assertEqual(set(sq), {(-1, -1), (-1, 0), (0, -1), (0, 0)})
        far = self.G.squares_for(100000, 0, 50000, 500, 256)          # zoomed out: only the middle
        self.assertLessEqual(len(far), 25)
        self.assertTrue(all(abs(sx * 256 - 100000) < 1000 for sx, _ in far))
        self.assertEqual(self.G.squares_for(0, 0, 100, 0, 256), [])

    def test_commands(self):
        self.assertEqual(self.G.commands("java", "overworld", 1, -1, 256),
                         ("forceload add 256 -256 511 -1", "forceload remove 256 -256 511 -1"))
        add, rm = self.G.commands("java", "nether", 0, 0, 256)
        self.assertTrue(add.startswith("execute in minecraft:the_nether run forceload add 0 0 255 255"))
        self.assertEqual(self.G.commands("bedrock", "overworld", 0, 0, 160),
                         ("tickingarea add 0 0 0 159 0 159 rp_map", "tickingarea remove rp_map"))
        self.assertEqual(self.G.dimension_of("world_nether"), "nether")
        self.assertEqual(self.G.dimension_of("world_the_end"), "end")
        self.assertEqual(self.G.dimension_of("overworld"), "overworld")

    def test_land_is_made_once_and_remembered(self):
        st = self.G.request("minecraft-java", "world", 10, 10, 100)
        self.assertFalse(st["capped"])
        self.wait()
        adds = [c for c in self.sent if " add " in c]
        self.assertEqual(len(adds), 16)
        self.assertEqual(len([c for c in self.sent if " remove " in c]), 16)   # nothing stays loaded
        self.sent.clear()
        self.G._jobs.clear()                                                   # a panel restart
        self.G.request("minecraft-java", "world", 10, 10, 100)
        self.assertEqual(self.sent, [])

    def test_a_square_left_loaded_is_removed_first(self):
        def boom(cmd):
            self.sent.append(cmd)
            if " add " in cmd:
                raise OSError("timed out")
        with mock.patch.object(self.G, "_sender", lambda s, e: boom):
            st = self.G.request("minecraft-java", "world", 10, 10, 10)
            self.wait()
        self.assertTrue(self.sent[-1].startswith("forceload remove"))   # removed even after a failed add
        self.assertIn("didn't take", self.G.status("minecraft-java")["error"])
        self.G._save("minecraft-java", {}, "forceload remove 0 0 63 63")   # the panel stopped in between
        self.sent.clear()
        self.G._jobs.clear()
        self.G.request("minecraft-java", "world", 10, 10, 10)
        self.wait()
        self.assertEqual(self.sent[0], "forceload remove 0 0 63 63")

    def test_off_and_stopped(self):
        W._store("minecraft-java", explore=0)
        self.G.request("minecraft-java", "world", 0, 0, 100)
        self.assertNotIn("minecraft-java", self.G._jobs)
        W._store("minecraft-java", explore=1000)
        with mock.patch.object(self.G, "_running", lambda s: False):
            self.assertIn("stopped", self.G.request("minecraft-java", "world", 0, 0, 100)["note"])
        self.assertEqual(self.sent, [])

    def test_bad_views(self):
        for bad in (("x", 0, 1), (float("nan"), 0, 1), (0, float("inf"), 1)):
            with self.assertRaises(self.G.GenError):
                self.G.request("minecraft-java", "world", *bad)

    def test_capped(self):
        st = self.G.request("minecraft-java", "world", 0, 0, 5000)
        self.assertTrue(st["capped"])
        self.wait()

    def test_setting(self):
        with self.assertRaises(W.MapError):
            W.update("minecraft-java", {"explore": 1234})
        with mock.patch.object(W, "sync", lambda *a, **k: []):
            self.assertEqual(W.update("minecraft-java", {"explore": 500})["explore"], 500)

    def test_pace_follows_the_server(self):
        with mock.patch.object(self.G, "PAUSE", 0.3):
            self.assertEqual(self.G.pace(0.01), 0.3)
        self.assertEqual(self.G.pace(2.5), 2.5)
        self.assertEqual(self.G.pace(500), 30.0)

    def test_limit_chosen_on_the_map(self):
        with mock.patch.object(W, "sync", lambda *a, **k: []):
            self.G.set_limit("minecraft-java", 2000)
        self.assertEqual(self.G.limit_of("minecraft-java"), 2000)
        with self.assertRaises(W.MapError):
            self.G.set_limit("minecraft-java", 7)

    def test_visitor_gets_at_most_500(self):
        W._store("minecraft-java", explore=2000)
        st = self.G.request("minecraft-java", "world", 0, 0, 1500, visitor=True)
        self.assertTrue(st["capped"])
        self.wait()
        W._store("minecraft-java", explore=0)                          # off in the panel is off here
        self.G._jobs.clear()
        self.G.request("minecraft-java", "world", 0, 0, 100, visitor=True)
        self.assertNotIn("minecraft-java", self.G._jobs)

    def test_opens_zoomed_in_on_the_land(self):
        self.assertIsNone(self.G.start_view("minecraft-java"))
        self.G.request("minecraft-java", "world", 0, 0, 200)          # 8 x 8 squares around 0,0
        self.wait()
        h = self.G.start_view("minecraft-java")
        m, x, z, d = self.G.parse_bluemap_hash(h)
        self.assertEqual(m, "world")
        self.assertTrue(abs(x) < 128 and abs(z) < 128)
        self.assertTrue(64 <= d <= 256, d)                             # inside the made land
        self.assertTrue(h.endswith(":1:flat"))
        self.assertEqual(self.G.status("minecraft-java")["start"], h)
        self.G._remember_id("minecraft-java", "overworld", "bad id<")    # never a strange map id
        self.assertEqual(self.G.start_view("minecraft-java"), h)

    def test_drawn_while_panning(self):
        drawn = []
        with mock.patch.object(self.G, "_redraw", lambda s: drawn.append(s) or True), \
                mock.patch.object(self.G, "REDRAW_EVERY", 4):
            self.G.request("minecraft-java", "world", 0, 0, 200)
            self.wait()
        self.assertGreaterEqual(len(drawn), 64 // 4)

    def test_bluemap_address(self):
        self.assertEqual(self.G.parse_bluemap_hash("#world:12:64:-30:500:0:0:0:0:perspective"),
                         ("world", 12.0, -30.0, 500.0))
        self.assertIsNone(self.G.parse_bluemap_hash("#nothing"))


class LandRoute(Cookie):
    """Only an account that may change the server, from the map's own address, asks for land."""

    def cookie(self, user=None):
        t = W.make_ticket("local", "minecraft-java", user or self.USER)
        return S.MAP_COOKIE + "=" + W.make_viewer(W.read_ticket(t, "local", "minecraft-java"))

    def post(self, cookie, origin="https://maps.example:8444", body=b'{"map":"world","x":0,"z":0,"r":100}'):
        S._rate.clear()
        return S.handle("POST", "/map/local/minecraft-java/_rp/land", "", "198.51.100.1", cookie,
                        {"host": "maps.example:8444", "origin": origin}, True, body=body)

    def test_frame_and_land(self):
        S._rate.clear()
        r = S.handle("GET", "/map/local/minecraft-java/_rp/frame", "", "198.51.100.1", self.cookie(), {}, True)
        self.assertEqual(r.status, 200)
        self.assertIn(b'<iframe id=m', r.body)
        got = []
        with mock.patch("core.mapgen.request", lambda *a, **k: got.append(a) or {"working": True}):
            r = self.post(self.cookie())
        self.assertEqual(r.status, 200)
        self.assertEqual(got[0][:2], ("minecraft-java", "world"))

    def test_refused(self):
        with mock.patch("core.mapgen.request", lambda *a, **k: self.fail("asked")):
            self.assertEqual(self.post("").status, 403)                                   # no cookie
            self.assertEqual(self.post(self.cookie(), origin="https://evil.example").status, 403)
            self.assertEqual(self.post(self.cookie(), origin="").status, 403)
            helper = {"username": "alex", "source": "panel", "role": "user"}
            with mock.patch.object(auth, "account_role", lambda s, n: "user"), \
                    mock.patch.object(G, "perms_for", lambda u, k: {"view"}):
                self.assertEqual(self.post(self.cookie(helper)).status, 403)
            S._rate.clear()
            r = S.handle("POST", "/join/survival/map/_rp/land", "", "198.51.100.1", self.cookie(), {}, True)
            self.assertEqual(r.status, 404)                                               # no such join page
            r = S.handle("POST", "/map/local/minecraft-java/index.html", "", "198.51.100.1", self.cookie(), {}, True)
            self.assertEqual(r.status, 405)

    def test_behind_cloudflare_tunnel(self):
        # The browser is on https://play.example.org; the tunnel reaches the listener over http
        got = []
        with mock.patch("core.mapgen.request", lambda *a, **k: got.append(a) or {"working": True}):
            S._rate.clear()
            r = S.handle("POST", "/map/local/minecraft-java/_rp/land", "", "198.51.100.1", self.cookie(),
                         {"host": "play.example.org", "origin": "https://play.example.org"}, False,
                         body=b'{"map":"world","x":0,"z":0,"r":100}')
        self.assertEqual(r.status, 200)
        self.assertFalse(S._same_site("https://play.example.org.evil.example", "play.example.org"))
        self.assertFalse(S._same_site("null", "play.example.org"))
        from core import cftunnel
        self.assertRegex("/map/local/minecraft-java/_rp/frame", cftunnel.JOIN_PATH)
        self.assertRegex("/join/survival/map/", cftunnel.JOIN_PATH)
        self.assertNotRegex("/api/servers", cftunnel.JOIN_PATH)

    def test_ticket_opens_the_frame(self):
        S._rate.clear()
        t = W.make_ticket("local", "minecraft-java", self.USER)
        r = S.handle("GET", "/map/local/minecraft-java/_rp/frame", "t=" + t, "198.51.100.1", "", {}, True)
        self.assertEqual(r.status, 303)
        self.assertEqual(r.headers["Location"], "/map/local/minecraft-java/_rp/frame")


class VisitorLand(unittest.TestCase):
    """1.30: a join page may let visitors make land too, only when switched on, 500 at most."""

    PATH = "/join/survival/map/_rp/land"
    HDR = {"host": "join.example:8444", "origin": "https://join.example:8444"}

    def setUp(self):
        self.cfg = dict(J.defaults("minecraft-java"), show_map=True)
        patches = [mock.patch.object(J, "find", lambda path: ("local/minecraft-java", self.cfg)),
                   mock.patch("core.joinsite.panel_settings.load", lambda: {"join_enabled": True})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        S._rate.clear()
        S._land_rate.clear()

    def post(self, headers=None, body=b'{"map":"world","x":0,"z":0,"r":900}'):
        S._rate.clear()
        return S.handle("POST", self.PATH, "", "198.51.100.7", "", headers or self.HDR, True, body=body)

    def test_off_by_default(self):
        self.assertFalse(J.defaults("minecraft-java")["map_land"])
        with mock.patch("core.mapgen.request", lambda *a, **k: self.fail("asked")), \
                mock.patch("core.mapgen.status", lambda s: {"start": "#world:32:64:32:96:0:0:0:0:perspective",
                                                            "limit": 1000}):
            r = self.post()
            self.assertEqual(r.status, 200)                 # where the map opens, and nothing more
            self.assertEqual(json.loads(r.body), {"start": "#world:32:64:32:96:0:0:0:0:perspective",
                                                  "drawn_at": None, "land": False})
            r = S.handle("GET", "/join/survival/map/_rp/frame", "", "198.51.100.7", "", {}, True)
            self.assertEqual(r.status, 200)

    def test_on(self):
        self.cfg["map_land"] = True
        r = S.handle("GET", "/join/survival/map/_rp/frame", "", "198.51.100.7", "", {}, True)
        self.assertEqual(r.status, 200)
        got = []
        with mock.patch("core.mapgen.request",
                        lambda *a, **k: got.append(k) or {"working": True, "limit": 2000, "made": 3}):
            r = self.post()
        self.assertEqual(r.status, 200)
        self.assertTrue(got[0]["visitor"])
        self.assertEqual(got[0]["actor"], "join page")
        body = json.loads(r.body)
        self.assertTrue(body["working"])
        self.assertNotIn("limit", body)                     # the panel's own setting stays private

    def test_visitor_cannot_change_the_setting(self):
        self.cfg["map_land"] = True
        with mock.patch("core.mapgen.set_limit", lambda *a, **k: self.fail("changed")), \
                mock.patch("core.mapgen.status", lambda s: {}):
            self.assertEqual(self.post(body=b'{"explore":2000}').status, 200)

    def test_refused(self):
        self.cfg["map_land"] = True
        with mock.patch("core.mapgen.request", lambda *a, **k: {}):
            self.assertEqual(self.post({"host": "join.example:8444", "origin": "https://evil.example"}).status, 403)
            self.assertEqual(self.post(body=b"[").status, 400)
            S._land_rate.clear()
            codes = [self.post().status for _ in range(S.VISITOR_LAND_RATE + 1)]
        self.assertEqual(codes[-1], 429)
        self.assertEqual(codes[0], 200)
        r = S.handle("POST", "/join/survival/map/index.html", "", "198.51.100.7", "", self.HDR, True)
        self.assertEqual(r.status, 405)


class MapOnTheJoinPage(unittest.TestCase):
    """1.30: the join page shows the map itself, like the panel's Map tab."""

    def view(self, **kw):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
        from test_joinpage import summary
        v = J.public_view(dict(J.defaults("minecraft-java"), enabled=True, path="survival"), summary())
        v.update(dict({"path": "survival", "map": True}, **kw))
        return v

    def test_map_in_the_page(self):
        from core import joinsite
        html = joinsite.render_page(self.view())
        self.assertIn('<iframe src="/join/survival/map/_rp/frame"', html)      # opens zoomed in on the land
        self.assertIn("Open the map full screen", html)
        self.assertNotIn("<iframe", joinsite.render_page(self.view(map=False)))

    def test_page_may_frame_only_its_own_map(self):
        from core import joinsite
        csp = joinsite.SECURITY_HEADERS["Content-Security-Policy"]
        self.assertIn("frame-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)


class NodeMaps(unittest.TestCase):
    """1.30: a node lets its master's join site fetch its maps and ask for land (a real cluster
    refused them: "Not allowed for the cluster master")."""

    def test_master_may_reach_a_nodes_map(self):
        for m, p in (("GET", "/api/cluster/maps/minecraft-java/"),
                     ("GET", "/api/cluster/maps/minecraft-java/index.html"),
                     ("GET", "/api/cluster/maps/minecraft-java/maps/overworld/tiles/1/x-1/z-1.png"),
                     ("HEAD", "/api/cluster/maps/minecraft-java/settings.json"),
                     ("POST", "/api/cluster/maps/minecraft-java/_rp/land")):
            self.assertTrue(cluster.path_allowed(m, p), f"{m} {p}")
        for m, p in (("GET", "/api/cluster/maps/minecraft-java/../../etc/passwd"),
                     ("POST", "/api/cluster/maps/minecraft-java/index.html"),
                     ("GET", "/api/cluster/maps/other/index.html")):
            self.assertFalse(cluster.path_allowed(m, p), f"{m} {p}")
        # never through the master's proxy for its users: only the join site fetches maps
        self.assertFalse(cluster.proxy_allowed("GET", "/api/cluster/maps/minecraft-java/index.html"))


class NodePanelFromOutside(Cookie):
    """1.30: a node's own panel opened from outside shows its map through the master's join site,
    with a ticket the node itself checks."""

    def test_node_checks_its_ticket(self):
        t = W.make_ticket("n-abcd", "minecraft-java", self.USER)
        got = W.node_ticket(t, "n-abcd", "minecraft-java")
        self.assertEqual(got, {"u": "alex", "role": "admin", "land": True})
        self.assertIsNone(W.node_ticket(t, "n-other", "minecraft-java"))
        self.assertIsNone(W.node_ticket(t, "n-abcd", "minecraft-other"))
        self.assertIsNone(W.node_ticket(W.make_ticket("n-abcd", "minecraft-java", dict(self.USER, username="gone")),
                                        "n-abcd", "minecraft-java"))

    def test_master_takes_a_nodes_ticket(self):
        S._rate.clear()
        node = {"id": "n-abcd", "name": "Superman"}
        calls = []
        def call(n, method, path, body, **k):
            calls.append((path, body))
            return {"u": "alex", "role": "user", "land": False}
        with mock.patch.object(cluster, "role", lambda: "master"), \
                mock.patch.object(cluster, "find_node", lambda i: node if i == "n-abcd" else None), \
                mock.patch("core.cluster_client.call_node", call):
            r = S.handle("GET", "/map/n-abcd/minecraft-java/_rp/frame", "t=from-the-node", "198.51.100.1", "", {}, True)
            self.assertEqual(r.status, 303)
            self.assertEqual(calls[0], ("/api/cluster/maps/minecraft-java/_rp/ticket", {"t": "from-the-node"}))
            value = r.headers["Set-Cookie"].split(";")[0].split("=", 1)[1]
            v = W.read_viewer(value, "n-abcd", "minecraft-java")
            self.assertEqual(v["username"], "alex@Superman")
            self.assertFalse(W.may_change(v, "n-abcd", "minecraft-java"))     # the node said no land
            self.assertIsNone(W.read_viewer(value, "n-abcd", "minecraft-other"))
        with mock.patch.object(cluster, "role", lambda: "master"), \
                mock.patch.object(cluster, "find_node", lambda i: node), \
                mock.patch("core.cluster_client.call_node", lambda *a, **k: {}):
            S._rate.clear()
            r = S.handle("GET", "/map/n-abcd/minecraft-java/", "t=nonsense", "198.51.100.1", "", {}, True)
            self.assertEqual(r.status, 403)

    def test_master_site_address(self):
        with mock.patch.object(M, "DATA_DIR", self.tmp), mock.patch.dict(W._master_site, {"url": None}):
            W.set_master_site("https://play.example.org")
            self.assertEqual(W.master_site(), "https://play.example.org")
            for bad in ("javascript:alert(1)", "https://play.example.org/x", "https://u@evil.example", "x" * 300):
                W.set_master_site(bad)
                self.assertEqual(W.master_site(), "https://play.example.org", bad)
            W.set_master_site("")
            self.assertEqual(W.master_site(), "")
