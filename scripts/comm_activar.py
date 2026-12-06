#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Activa un bruto en 'Alumnos para la comunidad'.

- Usa un v determinista por bruto, para poder volver a entrenarlo/quitarlo luego.
- No imprime tokens ni el token de comunidad.
- Con --train llama a /api/comm/train (1 XP por alumno, una vez al día).
"""

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://es.elbruto.my/api/comm"
UA = "ElBrutoCommWorker/1.0"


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
    ap = argparse.ArgumentParser()
    ap.add_argument("--union", required=True)
    ap.add_argument("--bruto", required=True)
    ap.add_argument("--rate", type=float, default=3)
    ap.add_argument("--train", action="store_true")
    args = ap.parse_args()

    c = os.environ.get("COMM_C", "")
    if not c:
        print("FALTA COMM_C")
        return 1

    u = json.load(open(args.union, encoding="utf-8"))
    a = next((x for x in u.get("alumnos", []) if str(x.get("nombre", "")).lower() == args.bruto.lower()), None)
    if not a or not a.get("token"):
        print("NO ENCONTRE EL BRUTO", args.bruto)
        return 1
    token = a["token"]

    # v determinista: el mismo bruto siempre cae en el mismo "navegador".
    v = hashlib.sha256(("comm-v1:" + args.bruto).encode("utf-8")).hexdigest()[:24]
    qs = "?c=" + urllib.parse.quote(c) + "&v=" + urllib.parse.quote(v)
    print(f"BRUTO {args.bruto} v={v} rate={args.rate}")

    st0, j0 = api(qs)
    rows0 = j0.get("rows", [])
    print(f"  GET inicial: {st0} rows={len(rows0)} max={j0.get('max')} full={j0.get('full')}")
    ya = any(str(r.get("name", "")).lower() == args.bruto.lower() for r in rows0)
    add_status = "skip"
    if ya:
        print("  ya estaba en la lista; salto ADD")
    else:
        st1, j1 = api("/add", "POST", {"c": c, "v": v, "name": args.bruto}, token)
        print(f"  ADD: {st1} {j1}")
        add_status = st1
        if st1 != 200:
            return 1

    st2, j2 = api("/speed", "POST", {"c": c, "v": v, "name": args.bruto, "rate": args.rate}, token)
    print(f"  SPEED {args.rate}/s: {st2} {j2}")
    if st2 != 200:
        return 1

    st3, j3 = api(qs)
    rows = j3.get("rows", [])
    print(f"  GET: {st3} rows={len(rows)}")
    for r in rows:
        print(f"    row: {r.get('name')} auto={r.get('auto')} rate={r.get('rate')}")
    if not rows:
        print("  AVISO: el add fue 200 pero este v no figura en la lista (puede estar tomado por otro v).")

    if args.train:
        st4, j4 = api("/train", "POST", {"c": c, "v": v, "name": args.bruto}, token)
        print(f"  TRAIN: {st4} {j4}")

    print(f"RESULT bruto={args.bruto} add={add_status} speed={st2} rows={len(rows)} v={v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
