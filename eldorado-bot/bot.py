#!/usr/bin/env python3
"""Bot de ofertas de boosting para sellers de Eldorado.gg (Python 3.11+, sin dependencias)."""
import argparse
import getpass
import json
import logging
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = os.environ.get("ELDORADO_API_BASE", "https://www.eldorado.gg/api/")
SITE = "https://www.eldorado.gg/"
FIRST_CURSOR = "9999-99-99 99:99:99.999999999999999-9999-9999-9999-999999999999"
DELIVERY = ["Minute20", "Hour1", "Hour2", "Hour3", "Hour5", "Hour8", "Hour12", "Day1", "Day2",
            "Day3", "Day5", "Day7", "Day10", "Day14", "Day28", "Day45", "Day60", "Day80", "Day100"]
CONTACT = re.compile(r"https?:|www\.|discord|telegram|t\.me|whatsapp|skype|@", re.I)
log = logging.getLogger("eldorado")


class ConfigError(Exception):
    pass


class Skip(Exception):
    """La solicitud no encaja con las reglas: no se oferta."""


class ApiError(Exception):
    def __init__(self, status, detail, retry_after=None):
        super().__init__(f"HTTP {status}: {detail}")
        self.status, self.retry_after = status, retry_after


class NetworkError(Exception):
    """Sin respuesta: en un POST no se sabe si el servidor lo procesó."""


# ---------------------------------------------------------------- API

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # una redirección convertiría el POST en GET y reenviaría el token


class Client:
    def __init__(self, client_id="", client_secret="", base=API):
        self.id, self.secret, self.base = client_id, client_secret, base
        self.token, self.token_until = None, 0.0
        self.opener = urllib.request.build_opener(NoRedirect)

    def _http(self, method, path, body=None, params=None, token=None):
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        headers = {"Accept": "application/json", "User-Agent": "eldorado-boost-bot/1.0"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=30) as res:
                raw = res.read()
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            try:
                text = "; ".join(json.loads(text)["messages"])
            except (ValueError, KeyError, TypeError):
                text = text[:300]
            retry = e.headers.get("Retry-After", "")
            raise ApiError(e.code, text, int(retry) if retry.isdigit() else None) from None
        except OSError as e:
            raise NetworkError(str(e)) from None
        try:
            return json.loads(raw) if raw else None
        except ValueError:
            raise NetworkError("la respuesta no es JSON") from None

    def public(self, path):
        return self._http("GET", path)

    def _auth(self):
        if not self.token or time.time() >= self.token_until:
            r = self._http("POST", "authentication/seller/token",
                           {"clientId": self.id, "clientSecret": self.secret})
            self.token = r["accessToken"]
            self.token_until = time.time() + max(int(r.get("expiresIn", 900)) - 60, 30)
        return self.token

    def call(self, method, path, body=None, params=None):
        try:
            return self._http(method, path, body, params, self._auth())
        except ApiError as e:
            if e.status != 401 or not self.token:
                raise
            self.token = None  # token revocado o caducado: uno nuevo y un solo reintento
            return self._http(method, path, body, params, self._auth())

    def received(self, game_id, max_pages=5):
        cursor = FIRST_CURSOR
        for _ in range(max_pages):
            page = self.call("GET", "boostingOffers/me/boostingRequests/received", params={
                "cursorValue": cursor, "pageSize": 20, "pageDirection": "Next",
                "filter": "ActiveRequests", "gameId": game_id})
            yield from page["results"]
            cursor = page.get("nextPageCursor")
            if not cursor or not page["results"]:
                return

    def request(self, request_id):
        return self.call("GET", f"boostingOffers/boostingRequests/{urllib.parse.quote(request_id)}")

    def send_offer(self, payload):
        return self.call("POST", "boostingOffers", payload)


# ---------------------------------------------------------------- Precios

def money(value):
    try:
        d = Decimal(str(value))
    except InvalidOperation:
        raise ConfigError(f"importe no válido: {value!r}") from None
    if not d.is_finite():
        raise ConfigError(f"importe no válido: {value!r}")
    return d


def priced(value, what):
    """Un precio vacío (null) significa «esto no lo hago»."""
    if value is None:
        raise Skip(f"sin precio para {what}")
    return money(value)


def field(values, label):
    if label not in values:
        raise Skip(f"la solicitud no trae el campo «{label}»")
    return values[label]


def base_price(price, values):
    """Devuelve (precio, unidades). Unidades = rangos a subir o cantidad pedida."""
    kind = price["type"]
    if kind == "fixed":
        return priced(price["amount"], "esta categoría"), 1
    if kind == "ladder":
        ranks = [r for r, _ in price["steps"]]
        start, end = field(values, price["from"]), field(values, price["to"])
        for rank in (start, end):
            if rank not in ranks:
                raise Skip(f"rango «{rank}» fuera de tu tabla")
        a, b = ranks.index(start), ranks.index(end)
        if b <= a:
            raise Skip(f"rangos incoherentes: {start} -> {end}")
        return sum(priced(p, f"{r} -> {ranks[i + 1]}") for i, (r, p) in enumerate(price["steps"][a:b], a)), b - a
    # per_unit
    raw = field(values, price["quantity"])
    try:
        quantity = Decimal(raw)
    except InvalidOperation:
        raise Skip(f"cantidad no numérica: «{raw}»") from None
    if not quantity.is_finite() or quantity <= 0:
        raise Skip(f"cantidad no válida: «{raw}»")
    if "rates_by" in price:
        key = field(values, price["rates_by"])
        if key not in price["rates"]:
            raise Skip(f"sin tarifa para «{key}»")
        rate = priced(price["rates"][key], key)
    else:
        rate = priced(price["rate"], "esta categoría")
    return rate * quantity, quantity


def quote(rule, values, usd_rate=1):
    """values: {etiqueta: valor} de la solicitud. Devuelve (precio en USD, entrega) o lanza Skip."""
    for label, allowed in rule.get("match", {}).items():
        if field(values, label) not in allowed:
            raise Skip(f"«{label}» = «{values[label]}» no aceptado")
    for label, banned in rule.get("exclude", {}).items():
        if values.get(label) in banned:
            raise Skip(f"«{label}» = «{values[label]}» excluido")

    total, units = base_price(rule["price"], values)

    percent, extras, price = Decimal(0), rule.get("extras", {}), rule["price"]
    covered = {price.get(k) for k in ("from", "to", "quantity", "rates_by")}
    covered |= {*rule.get("match", {}), *rule.get("ignore", [])}
    for label, value in values.items():
        key = f"{label}={value}" if f"{label}={value}" in extras else label
        if key in extras and extras[key] is None:
            raise Skip(f"no aceptas «{key}»")
        extra = extras.get(key)
        if extra is not None:
            percent += money(extra.get("percent", 0))
            total += money(extra.get("add", 0))
        elif label not in covered and value not in ("No", ""):
            # Algo que pide el comprador y no has tarificado: mejor no regalarlo.
            raise Skip(f"«{label}» = «{value}» no está en extras ni en ignore")
    total = max(total * (1 + percent / 100), money(rule["min_price"]))
    if total > money(rule["max_price"]):
        raise Skip(f"precio {total} por encima de max_price")
    total = (total * money(usd_rate)).quantize(Decimal("0.01"), ROUND_HALF_UP)

    for tier in rule["delivery"]:
        if "up_to" not in tier or units <= money(tier["up_to"]):
            return total, tier["time"]
    raise Skip(f"sin plazo de entrega para {units} unidades")


def pick_quote(rules, game_id, category_id, values, usd_rate=1):
    """Primera regla del juego y categoría que acepta la solicitud."""
    reasons = []
    for rule in rules:
        if rule["game_id"] != game_id or category_id not in rule["category_ids"]:
            continue
        try:
            return rule, *quote(rule, values, usd_rate)
        except Skip as e:
            reasons.append(f"{rule['name']}: {e}")
    raise Skip(" | ".join(reasons) or f"sin regla para juego {game_id} categoría {category_id}")


# ---------------------------------------------------------------- Configuración

def load_config(path):
    try:
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"no existe {path}: ejecuta «python3 bot.py panel» para crearlo") from None
    except ValueError as e:
        raise ConfigError(f"{path} no es JSON válido: {e}") from None
    return validate_config(cfg)


def usd_rate(cfg):
    return money(cfg["usd_per_eur"]) if cfg.get("currency", "USD") == "EUR" else Decimal(1)


def validate_config(cfg):
    if not isinstance(cfg, dict) or not cfg.get("rules"):
        raise ConfigError("config: falta «rules»")
    for key, low in (("poll_seconds", 5), ("seconds_between_offers", 1),
                     ("max_offers_per_hour", 1), ("max_request_age_minutes", 1)):
        if not isinstance(cfg.get(key), (int, float)) or cfg[key] < low:
            raise ConfigError(f"config: «{key}» debe ser un número >= {low}")
    if cfg.get("currency", "USD") not in ("USD", "EUR"):
        raise ConfigError("config: «currency» debe ser USD o EUR")
    if cfg.get("currency") == "EUR":
        if cfg.get("usd_per_eur") is None or not Decimal("0.5") <= money(cfg["usd_per_eur"]) <= 2:
            raise ConfigError("falta el cambio: cuántos dólares vale hoy 1 euro (usd_per_eur, entre 0.5 y 2)")
    for rule in cfg["rules"]:
        name = rule.get("name", "sin nombre")
        try:
            check_rule(rule, usd_rate(cfg))
        except KeyError as e:
            raise ConfigError(f"regla «{name}»: falta {e}") from None
        except (TypeError, ValueError, AttributeError) as e:
            raise ConfigError(f"regla «{name}»: formato incorrecto ({e})") from None
        except ConfigError as e:
            raise ConfigError(f"regla «{name}»: {e}") from None
    return cfg


def check_rule(rule, rate=1):
    rule["name"]
    if not isinstance(rule["game_id"], str) or not all(isinstance(c, str) for c in rule["category_ids"]):
        raise ConfigError("game_id y category_ids van entre comillas")
    low, high = money(rule["min_price"]) * rate, money(rule["max_price"]) * rate
    if not Decimal("0.05") <= low <= high <= 20000:
        raise ConfigError("el mínimo y el máximo deben ir en orden y entre 0.05 y 20000 USD (límites de Eldorado)")
    if not rule["delivery"]:
        raise ConfigError("«delivery» está vacío")
    for tier in rule["delivery"]:
        if tier["time"] not in DELIVERY:
            raise ConfigError(f"entrega «{tier['time']}» no existe; usa: {', '.join(DELIVERY)}")
        money(tier.get("up_to", 0))
    price, amounts = rule["price"], []
    if price["type"] == "fixed":
        amounts = [price["amount"]]
    elif price["type"] == "ladder":
        price["from"], price["to"]
        amounts = [p for _, p in price["steps"]]
        if len({r for r, _ in price["steps"]}) != len(price["steps"]):
            raise ConfigError("hay rangos repetidos en steps")
    elif price["type"] == "per_unit":
        price["quantity"]
        amounts = list(price["rates"].values()) if "rates_by" in price else [price["rate"]]
    else:
        raise ConfigError(f"price.type «{price['type']}» desconocido")
    if any(money(a) < 0 for a in amounts if a is not None):
        raise ConfigError("hay precios negativos")
    for extra in rule.get("extras", {}).values():
        if extra is None:
            continue
        money(extra.get("percent", 0)), money(extra.get("add", 0))
    message = rule.get("message", "")
    if len(message) > 500:
        raise ConfigError("el mensaje supera 500 caracteres")
    if CONTACT.search(message):
        raise ConfigError("el mensaje lleva enlaces o contacto externo: Eldorado suspende cuentas por eso")


def form_fields(form):
    """{etiqueta: opciones} del formulario público de una categoría."""
    fields = {i["title"]: [v["name"] for v in i["values"]] for c in form["cards"] for i in c["inputs"]}
    custom = form.get("customizations") or []
    if custom:
        fields[form.get("selectedCustomizationLabel") or "Completion Method"] = [c["title"] for c in custom]
        for c in custom:
            for i in c["inputs"]:
                fields[i["title"]] = [v["name"] for v in i["values"]] or ["Yes"]
    return fields


def new_rule(client, game_id, category_id):
    """Regla con todos los campos de la categoría y los precios vacíos (no oferta hasta que los pongas)."""
    game = client.public(f"library/{game_id}/RequestedBoosting")
    names = {c["id"]: c["name"] for c in game["boostingCategories"]}
    form = client.public(f"boosting/formConfig/{game_id}/{category_id}")
    fields = form_fields(form)
    selects = [f for f, options in fields.items() if options]
    start = next((f for f in selects if f == "Current Rank"), None)
    end = next((f for f in selects if f == "Desired Rank"), None)
    quantity = next((f for f in fields if f.startswith(("Number of", "Hours of"))), None)
    if start and end:
        ranks = list(dict.fromkeys(fields[start] + fields[end]))
        price = {"type": "ladder", "from": start, "to": end, "steps": [[r, None] for r in ranks]}
        used = {start, end}
    elif quantity:
        price, used = {"type": "per_unit", "quantity": quantity}, {quantity}
        rank = next((f for f in selects if "rank" in f.lower()), None)
        if rank:
            price |= {"rates_by": rank, "rates": dict.fromkeys(fields[rank])}
            used.add(rank)
        else:
            price["rate"] = None
    else:
        price, used = {"type": "fixed", "amount": None}, set()
    extras = {}
    for label in selects:
        if label not in used:
            many = len(fields[label]) > 10  # listas largas (agentes, campeones): un solo recargo
            keys = [label] if many or fields[label] == ["Yes"] else [f"{label}={v}" for v in fields[label]]
            extras |= dict.fromkeys(keys)
    return {"name": f"{game.get('gameName', game_id)} - {names[category_id]}", "game_id": game_id,
            "category_ids": [category_id], "price": price, "extras": extras,
            "ignore": [f for f, options in fields.items() if not options and f not in used],
            "min_price": 1, "max_price": 500, "delivery": [{"time": "Day3"}], "message": ""}


def check_against_site(cfg, client):
    """Compara las etiquetas de tus reglas con los formularios reales. Devuelve avisos."""
    warnings = []
    for rule in cfg["rules"]:
        for cat in rule["category_ids"]:
            where = f"{rule['name']} (categoría {cat})"
            try:
                fields = form_fields(client.public(f"boosting/formConfig/{rule['game_id']}/{cat}"))
            except ApiError as e:
                warnings.append(f"{where}: no se pudo leer el formulario ({e})")
                continue
            price, used = rule["price"], []
            for label, values in (*rule.get("match", {}).items(), *rule.get("exclude", {}).items()):
                used.append((label, values))
            if price["type"] == "ladder":
                ranks = [r for r, _ in price["steps"]]
                used += [(price["from"], []), (price["to"], [])]
                options = set(fields.get(price["from"], [])) | set(fields.get(price["to"], []))
                if options:
                    used_bad = [r for r in ranks if r not in options]
                    missing = sorted(options - set(ranks))
                    if used_bad:
                        warnings.append(f"{where}: rangos que no existen: {used_bad}")
                    if missing:
                        warnings.append(f"{where}: rangos sin precio, se saltarán: {missing}")
                else:
                    warnings.append(f"{where}: el rango es texto libre; solo se ofertará si coincide exactamente")
            if price["type"] == "per_unit":
                used.append((price["quantity"], []))
                if "rates_by" in price:
                    used.append((price["rates_by"], list(price["rates"])))
            used += [(label, []) for label in rule.get("ignore", [])]
            for key in rule.get("extras", {}):
                label, _, value = key.partition("=")
                used.append((label, [value] if value else []))
            handled = {label for label, _ in used}
            unpriced = [f for f in fields if f not in handled]
            if unpriced:
                warnings.append(f"{where}: se saltarán las solicitudes que traigan {unpriced}")
            for label, values in used:
                if label not in fields:
                    warnings.append(f"{where}: el campo «{label}» no existe; hay: {list(fields)}")
                elif fields[label]:
                    bad = [v for v in values if v not in fields[label]]
                    if bad:
                        warnings.append(f"{where}: «{label}» no admite {bad}")
    return list(dict.fromkeys(warnings))


# ---------------------------------------------------------------- Estado

class State:
    """Solicitudes ya tratadas en modo live, para no ofertar dos veces tras reiniciar."""

    def __init__(self, path):
        self.path = Path(path)
        self.done = json.loads(self.path.read_text()) if self.path.exists() else {}

    def mark(self, request_id, status):
        self.done[request_id] = {"status": status, "at": time.time()}
        cutoff = time.time() - 60 * 86400
        self.done = {k: v for k, v in self.done.items() if v["at"] > cutoff}
        self._save()

    def forget(self, request_id):
        del self.done[request_id]
        self._save()

    def _save(self):
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.done, indent=1))
        tmp.replace(self.path)

    def last_hour(self):
        return sum(v["at"] > time.time() - 3600 and v["status"] != "rejected" for v in self.done.values())


# ---------------------------------------------------------------- Bucle

def parse_date(text):
    d = datetime.fromisoformat(text)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def build_payload(request, rule, price, delivery):
    payload = {
        "boostingRequestId": request["id"],
        "guaranteedDeliveryTime": delivery,
        "pricing": {"quantity": 1, "minQuantity": 1, "volumeDiscounts": None,
                    "pricePerUnit": {"amount": float(price), "currency": "USD"}},
    }
    # La web solo permite mensaje cuando la solicitud lleva esta marca.
    if rule.get("message") and request["boostingRequestDetails"].get("isInBuyerStartsChatExperiment"):
        payload["message"] = rule["message"]
    return payload


class Bot:
    def __init__(self, cfg, client, state, live):
        self.cfg, self.client, self.state, self.live = cfg, client, state, live
        self.seen = set()

    def reload(self, path):
        """Aplica cambios de config.json sin reiniciar. Devuelve False si no se debe ofertar."""
        try:
            stamp = Path(path).stat().st_mtime_ns
            if stamp != getattr(self, "stamp", None):
                first, self.stamp = not hasattr(self, "stamp"), stamp
                self.cfg = load_config(path)
                self.seen.clear()
                self.valid = True
                if not first:
                    log.info("Configuración recargada")
        except (ConfigError, OSError) as e:
            self.valid = False
            log.error("config.json no es válido, no se oferta hasta corregirlo: %s", e)
        if self.live and self.valid and self.cfg.get("prices_reviewed") is not True:
            log.warning("«Precios revisados» está desmarcado: en pausa")
            return False
        return self.valid

    def handle(self, request_id):
        try:
            request = self.client.request(request_id)
        except ApiError as e:
            if e.status == 404:
                raise Skip("ya no existe") from None
            raise
        if request["state"] != "Active":
            raise Skip(f"estado {request['state']}")
        if request.get("expireDate") and parse_date(request["expireDate"]) <= datetime.now(timezone.utc):
            raise Skip("caducada")
        values = {v["label"]: str(v["value"]) for v in request["boostingRequestDetails"]["descriptionValues"]}
        rule, price, delivery = pick_quote(self.cfg["rules"], str(request["gameId"]),
                                           str(request["boostingCategoryId"]), values,
                                           usd_rate(self.cfg))
        payload = build_payload(request, rule, price, delivery)
        summary = f"{rule['name']} | {price} USD | {delivery} | {SITE}boosting-request/{request_id}"
        if not self.live:
            log.info("[SIMULACIÓN] ofertaría %s | %s", summary, values)
            return
        # Se apunta antes de enviar: si el proceso muere a mitad, no se duplica la oferta.
        self.state.mark(request_id, "unknown")
        try:
            offer = self.client.send_offer(payload)
        except ApiError as e:
            if e.status == 429 or e.status in (401, 403):
                self.state.forget(request_id)
                raise
            if e.status >= 500:
                log.error("Respuesta %s: no se sabe si la oferta entró, revísala a mano: %s", e, summary)
                return
            self.state.mark(request_id, "rejected")
            log.error("Oferta rechazada (%s): %s", e, summary)
            return
        except NetworkError as e:
            log.error("Sin respuesta (%s): revisa a mano si la oferta entró: %s", e, summary)
            return
        self.state.mark(request_id, "sent")
        log.info("OFERTA ENVIADA %s | id %s", summary, (offer or {}).get("id"))
        time.sleep(self.cfg["seconds_between_offers"])

    def cycle(self):
        oldest = datetime.now(timezone.utc) - timedelta(minutes=self.cfg["max_request_age_minutes"])
        for game_id in dict.fromkeys(r["game_id"] for r in self.cfg["rules"]):
            for item in self.client.received(game_id):
                rid = item["id"]
                if rid in self.seen or rid in self.state.done:
                    continue
                if parse_date(item["createdDate"]) < oldest:
                    self.seen.add(rid)
                    continue
                if self.live and self.state.last_hour() >= self.cfg["max_offers_per_hour"]:
                    log.warning("Límite de %s ofertas/hora alcanzado", self.cfg["max_offers_per_hour"])
                    return
                try:
                    self.handle(rid)
                except Skip as e:
                    log.info("Saltada %s: %s", rid, e)
                self.seen.add(rid)

    def run(self, once=False, config_path=None):
        failures = 0
        while True:
            wait = self.cfg["poll_seconds"]
            try:
                if config_path is None or self.reload(config_path):
                    self.cycle()
                failures = 0
            except ApiError as e:
                if once or e.status in (400, 401, 403, 404):
                    raise
                failures += 1
                wait = e.retry_after or min(wait * 2 ** failures, 600)
                log.warning("%s; reintento en %ss", e, wait)
            except NetworkError as e:
                if once:
                    raise
                failures += 1
                wait = min(wait * 2 ** failures, 600)
                log.warning("Red: %s; reintento en %ss", e, wait)
            if once:
                return
            time.sleep(wait)


# ---------------------------------------------------------------- CLI

def login():
    """Pide las credenciales, las comprueba con Eldorado y las guarda solo en este equipo."""
    print("Créalas en https://www.eldorado.gg/dashboard/seller-api")
    client_id = input("Client ID: ").strip()
    secret = getpass.getpass("Client secret (no se ve al escribir): ").strip()
    if not client_id or not secret:
        raise ConfigError("faltan datos")
    Client(client_id, secret)._auth()
    path = HERE / ".env"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(f"ELDORADO_CLIENT_ID={client_id}\nELDORADO_CLIENT_SECRET={secret}\n")
    print("Credenciales correctas, guardadas en", path)


def load_env(path):
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=HERE / "config.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("games", help="lista juegos con boosting y sus ids")
    p.add_argument("search", nargs="?", default="")
    p = sub.add_parser("form", help="categorías de un juego, o campos de una categoría")
    p.add_argument("game_id")
    p.add_argument("category_id", nargs="?")
    sub.add_parser("login", help="guarda y comprueba tus credenciales")
    p = sub.add_parser("panel", help="abre el editor de precios en el navegador")
    p.add_argument("--port", type=int, default=8765)
    sub.add_parser("check", help="valida config.json contra los formularios reales")
    p = sub.add_parser("run", help="vigila solicitudes; sin --live solo simula")
    p.add_argument("--live", action="store_true", help="ENVÍA ofertas reales")
    p.add_argument("--once", action="store_true", help="una sola pasada")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.cmd == "login":
        return login()
    load_env(HERE / ".env")
    client = Client(os.environ.get("ELDORADO_CLIENT_ID", ""), os.environ.get("ELDORADO_CLIENT_SECRET", ""))

    if args.cmd == "panel":
        import panel
        return panel.serve(Path(args.config), client, args.port)
    if args.cmd == "games":
        for g in client.public("library"):
            if g["category"] == "RequestedBoosting" and args.search.lower() in g["gameName"].lower():
                print(g["gameId"], g["gameName"], sep="\t")
        return
    if args.cmd == "form":
        if args.category_id is None:
            for c in client.public(f"library/{args.game_id}/RequestedBoosting")["boostingCategories"]:
                print(c["id"], c["name"], sep="\t")
        else:
            form = client.public(f"boosting/formConfig/{args.game_id}/{args.category_id}")
            for label, options in form_fields(form).items():
                print(f"{label}: {', '.join(options) or '(texto o número libre)'}")
        return

    cfg = load_config(args.config)
    warnings = check_against_site(cfg, client)
    for w in warnings:
        log.warning(w)
    if args.cmd == "check":
        print("Configuración válida" + (f", con {len(warnings)} aviso(s)" if warnings else ", sin avisos"))
        return
    if not client.id or not client.secret:
        raise ConfigError("faltan tus credenciales: ejecuta «python3 bot.py login»")
    if args.live and cfg.get("prices_reviewed") is not True:
        raise ConfigError("marca «Precios revisados» en el panel antes de usar --live")
    log.info("Modo %s", "LIVE: envía ofertas reales" if args.live else "SIMULACIÓN: no envía nada")
    Bot(cfg, client, State(HERE / "state.json"), args.live).run(args.once, args.config)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ConfigError, ApiError, NetworkError) as err:
        sys.exit(f"ERROR: {err}")
    except KeyError as err:
        sys.exit(f"ERROR: la API devolvió una respuesta sin el campo {err}; el formato no es el esperado")
