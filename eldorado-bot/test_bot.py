"""Tests contra un servidor HTTP local que imita la API. Ejecutar: python3 -m unittest"""
import copy
import json
import logging
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import bot
import panel

logging.disable(logging.CRITICAL)
EXAMPLE = Path(__file__).with_name("config.example.json")
VALUES = {"Current Rank": "Gold I", "Desired Rank": "Platinum I", "Current RR": "20", "Server": "EU",
          "Completion Method": "Solo"}


class FakeApi(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body, **headers):
        raw = json.dumps(body).encode()
        self.send_response(code)
        for k, v in headers.items():
            self.send_header(k.replace("_", "-"), v)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def authorized(self):
        s = self.server
        if self.headers.get("Authorization") == f"Bearer t{s.tokens}":
            return True
        self.reply(401, {"messages": ["expired"]})

    def do_GET(self):
        s = self.server
        if not self.authorized():
            return
        if "/received" in self.path:
            assert "filter=ActiveRequests" in self.path and "cursorValue=9999" in self.path
            self.reply(200, {"results": [{"id": r["id"], "createdDate": r["createdDate"]}
                                         for r in s.requests.values()], "nextPageCursor": None})
        else:
            r = s.requests[self.path.rsplit("/", 1)[1]]
            self.reply(200, r)

    def do_POST(self):
        s = self.server
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path.endswith("seller/token"):
            if body != {"clientId": "id", "clientSecret": "secret"}:
                return self.reply(401, {"messages": ["Authentication failed."]})
            s.tokens += 1
            return self.reply(200, {"accessToken": f"t{s.tokens}", "expiresIn": 900, "tokenType": "Bearer"})
        if self.authorized():
            s.offers.append(body)
            code = s.codes.pop(0) if s.codes else 200
            if code == 0:
                return self.connection.close()
            self.reply(code, {"id": "o1"} if code == 200 else {"messages": ["no"]}, Retry_After="7")


def request(rid="r1", values=VALUES, **over):
    now = datetime.now(timezone.utc)
    return {"id": rid, "state": "Active", "gameId": "32", "boostingCategoryId": "0",
            "createdDate": now.isoformat(), "expireDate": (now + timedelta(days=1)).isoformat(),
            "boostingRequestDetails": {"descriptionValues": [{"label": k, "value": v} for k, v in values.items()]},
            **over}


class Quotes(unittest.TestCase):
    def setUp(self):
        self.rules = bot.load_config(EXAMPLE)["rules"]

    def q(self, rule=0, **over):
        price, time = bot.quote(self.rules[rule], {**VALUES, **over})
        return str(price), time

    def test_ladder(self):
        self.assertEqual(self.q(), ("21.00", "Day1"))
        self.assertEqual(self.q(**{"Desired Rank": "Diamond I"}), ("51.00", "Day3"))

    def test_extras(self):
        self.assertEqual(self.q(**{"Completion Method": "Duo", "Stream": "Yes"}), ("31.50", "Day1"))
        self.assertEqual(self.q(**{"Specific agents": "Jett, Reyna"}), ("24.15", "Day1"))

    def test_min_price(self):
        self.assertEqual(self.q(**{"Current Rank": "Iron I", "Desired Rank": "Iron II"}), ("5.00", "Day1"))

    def test_per_unit(self):
        v = {"Current season rank": "Gold I", "Server": "EU", "Number of games": "8"}
        self.assertEqual(bot.quote(self.rules[1], v), (bot.Decimal("20.00"), "Day3"))
        for bad in ("many", "-2", "0", "NaN"):
            with self.assertRaises(bot.Skip):
                bot.quote(self.rules[1], {**v, "Number of games": bad})

    def test_skips(self):
        for over in ({"Server": "NA"}, {"Desired Rank": "Radiant"}, {"Desired Rank": "Iron I"},
                     {"Nuevo extra": "Yes"}, {"Completion Method": "Otro"}):
            with self.subTest(over), self.assertRaises(bot.Skip):
                self.q(**over)
        self.rules[0]["max_price"] = 20
        with self.assertRaises(bot.Skip):
            self.q()


class RocketLeague(unittest.TestCase):
    def setUp(self):
        raw = json.loads(EXAMPLE.with_name("config.rocketleague.json").read_text())
        self.cfg = bot.validate_config({**raw, "usd_per_eur": 1.1})
        self.values = {"Current Rank": "Grand Champion III", "Desired Rank": "Supersonic Legend",
                       "Queue type": "Doubles (2v2)", "Platform": "PC", "Completion Method": "Solo"}

    def q(self, category="4", **over):
        return bot.pick_quote(self.cfg["rules"], "1", category, {**self.values, **over}, bot.usd_rate(self.cfg))

    def test_gc3_to_ssl_costs_20_euros_in_usd(self):
        self.assertEqual(str(self.q()[1]), "22.00")
        self.assertEqual(str(self.q("8")[1]), "22.00")

    def test_empty_price_or_unaccepted_option_is_skipped(self):
        for over in ({"Current Rank": "Grand Champion II"}, {"Completion Method": "Duo"}, {"Queue type": "Hoops"}):
            with self.subTest(over), self.assertRaises(bot.Skip):
                self.q(**over)

    def test_exchange_rate_is_required(self):
        with self.assertRaises(bot.ConfigError):
            bot.validate_config({**self.cfg, "usd_per_eur": None})


class Config(unittest.TestCase):
    def test_bad_rules(self):
        good = json.loads(EXAMPLE.read_text())["rules"][0]
        for change in ({"message": "add me on Discord"}, {"delivery": [{"time": "Day4"}]}, {"min_price": 500},
                       {"game_id": 32}, {"price": {"type": "x"}}, {"price": {"type": "fixed", "amount": "a"}}):
            with self.subTest(change), self.assertRaises(bot.ConfigError):
                bot.check_rule({**copy.deepcopy(good), **change})


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        self.srv.requests, self.srv.offers, self.srv.codes, self.srv.tokens = {"r1": request()}, [], [], 0
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = bot.load_config(EXAMPLE)
        self.cfg["seconds_between_offers"] = 0
        self.client = bot.Client("id", "secret", f"http://127.0.0.1:{self.srv.server_port}/api/")

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def bot(self, live=True):
        return bot.Bot(self.cfg, self.client, bot.State(Path(self.tmp.name) / "state.json"), live)

    def test_dry_run_sends_nothing(self):
        self.bot(live=False).run(once=True)
        self.assertEqual(self.srv.offers, [])

    def test_live_payload_and_no_duplicate_after_restart(self):
        self.bot().run(once=True)
        self.bot().run(once=True)
        self.assertEqual(self.srv.offers, [{
            "boostingRequestId": "r1", "guaranteedDeliveryTime": "Day1",
            "pricing": {"quantity": 1, "minQuantity": 1, "volumeDiscounts": None,
                        "pricePerUnit": {"amount": 21.0, "currency": "USD"}}}])

    def test_message_only_when_allowed(self):
        self.srv.requests["r1"]["boostingRequestDetails"]["isInBuyerStartsChatExperiment"] = True
        self.bot().run(once=True)
        self.assertIn("booster", self.srv.offers[0]["message"])

    def test_expired_token_is_renewed(self):
        self.client.token, self.client.token_until = "viejo", 9e12
        self.bot().run(once=True)
        self.assertEqual(len(self.srv.offers), 1)

    def test_unknown_outcome_is_not_resent(self):
        for code in (0, 500):
            with self.subTest(code):
                self.srv.requests, self.srv.offers, self.srv.codes = {f"u{code}": request(f"u{code}")}, [], [code]
                self.bot().run(once=True)
                self.bot().run(once=True)
                self.assertEqual(len(self.srv.offers), 1)

    def test_rate_limit_is_retried_later(self):
        self.srv.codes = [429]
        b = self.bot()
        with self.assertRaises(bot.ApiError) as e:
            b.run(once=True)
        self.assertEqual(e.exception.retry_after, 7)
        self.bot().run(once=True)
        self.assertEqual(len(self.srv.offers), 2)

    def test_hourly_limit(self):
        self.cfg["max_offers_per_hour"] = 2
        self.srv.requests = {r: request(r) for r in ("a", "b", "c")}
        self.bot().run(once=True)
        self.assertEqual(len(self.srv.offers), 2)

    def test_ignores_old_expired_and_inactive(self):
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        self.srv.requests = {"a": request("a", createdDate=past), "b": request("b", expireDate=past),
                             "c": request("c", state="Canceled")}
        self.bot().run(once=True)
        self.assertEqual(self.srv.offers, [])

    def test_price_change_applies_without_restart(self):
        self.cfg["seconds_between_offers"] = 1
        path = Path(self.tmp.name) / "config.json"
        path.write_text(json.dumps({**self.cfg, "prices_reviewed": True}))
        b = self.bot()
        b.run(once=True, config_path=path)
        self.cfg["rules"][0]["price"]["steps"][9][1] = 17
        path.write_text(json.dumps({**self.cfg, "prices_reviewed": True}))
        self.srv.requests = {"r2": request("r2")}
        b.run(once=True, config_path=path)
        self.assertEqual([o["pricing"]["pricePerUnit"]["amount"] for o in self.srv.offers], [21.0, 31.0])
        for broken in ("{", json.dumps({**self.cfg, "prices_reviewed": False})):
            path.write_text(broken)
            self.srv.requests = {"r3": request("r3")}
            b.run(once=True, config_path=path)
            b.run(once=True, config_path=path)
        self.assertEqual(len(self.srv.offers), 2)

    def test_panel(self):
        path = Path(self.tmp.name) / "config.json"
        srv = panel.make_server(path, self.client, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def call(cfg=None, **headers):
            data = None if cfg is None else json.dumps(cfg).encode()
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/api/config", data,
                                         {"Content-Type": "application/json", **headers})
            try:
                return json.load(urllib.request.urlopen(req))
            except urllib.error.HTTPError as e:
                with e:
                    return json.load(e)
        cfg = call()["config"]
        self.assertIn("cambio", call(cfg)["error"])
        cfg["usd_per_eur"] = 1.1
        self.assertIn("error", call(cfg, Host="evil.example"))
        self.assertIsNone(json.loads(path.read_text())["usd_per_eur"])
        self.assertEqual(call(cfg), {"ok": True})
        self.assertEqual(bot.load_config(path)["usd_per_eur"], 1.1)

    def test_bad_credentials(self):
        self.client.secret = "mal"
        with self.assertRaises(bot.ApiError):
            self.bot().run()


if __name__ == "__main__":
    unittest.main()
