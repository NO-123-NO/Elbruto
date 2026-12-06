#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prueba controlada de /api/comm: agrega el mismo bruto con un v distinto,
le pone velocidad 3/s, espera 10 s, mide y lo quita. No imprime tokens."""

import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://es.elbruto.my/api/comm"
C = os.environ.get("COMM_C", "")
NAME = os.environ.get("BRUTO", "iym_qixywmb")
WORKER = os.environ.get("WORKER", "?")
UA = "ElBrutoCommTest/1.0"


def api(path="", method="GET", body=None, token=None):
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", UA)
    if token:
        req.add_header("X-Token", token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            j = json.loads(e.read().decode("utf-8") or "{}")
        except Exception:
            j = {}
        return e.code, j
    except Exception as e:
        return 0, {"error": str(e)}


def main():
    if not C:
        print("FALTA COMM_C")
        return 0
    u = json.load(open(".trabajo/union.json", encoding="utf-8"))
    a = next((x for x in u.get("alumnos", []) if str(x.get("nombre", "")).lower() == NAME.lower()), None)
    if not a or not a.get("token"):
        print("NO ENCONTRE EL BRUTO", NAME)
        return 0
    token = a["token"]
    v = secrets.token_hex(12)
    qs = "?c=" + urllib.parse.quote(C) + "&v=" + urllib.parse.quote(v)

    print(f"WORKER {WORKER} v={v} bruto={NAME}")
    st0, j0 = api(qs)
    print(f"  GET inicial: {st0} rows={len(j0.get('rows', []))} max={j0.get('max')} full={j0.get('full')}")

    st1, j1 = api("/add", "POST", {"c": C, "v": v, "name": NAME}, token)
    print(f"  ADD: {st1} {j1}")
    st2, j2 = api("/speed", "POST", {"c": C, "v": v, "name": NAME, "rate": 3}, token)
    print(f"  SPEED 3/s: {st2} {j2}")

    time.sleep(10)
    st3, j3 = api(qs)
    rows = j3.get("rows", [])
    print(f"  GET a los 10s: {st3} rows={len(rows)}")
    for r in rows:
        print(f"    row: {r.get('name')} auto={r.get('auto')} rate={r.get('rate')} every={r.get('every')}")

    st4, j4 = api("/remove", "POST", {"c": C, "v": v, "name": NAME}, token)
    print(f"  REMOVE: {st4} {j4}")
    print(f"RESULT worker={WORKER} add={st1} speed={st2} rows={len(rows)} auto={[r.get('auto') for r in rows]} rm={st4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
