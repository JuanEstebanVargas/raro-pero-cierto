#!/usr/bin/env python3
"""Guarda metricas de los reels publicados a las 24 h, 72 h y 7 dias (sin IA, sin cupo de Claude).

Variables: IG_TOKEN, IG_API_VERSION (opcional). Escribe metricas/<id>.json.
"""
import datetime as dt
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
# Los tokens de "Instagram Login" empiezan por IG y van a graph.instagram.com;
# los de "Facebook Login" (EAA...) van a graph.facebook.com. Se aceptan ambos.
_TOKEN = os.environ.get("IG_TOKEN", "").strip().strip("\"'")
_HOST = "graph.facebook.com" if _TOKEN.startswith("EAA") else "graph.instagram.com"
API = f"https://{_HOST}/{os.environ.get('IG_API_VERSION', 'v25.0')}"
HITOS = {"24h": 24, "72h": 72, "7d": 168}
ERRORES: list[str] = []
METRICAS = ["views", "reach", "likes", "comments", "saved", "shares", "total_interactions", "ig_reels_avg_watch_time"]


def get(ruta: str, params: dict) -> dict | None:
    q = urllib.parse.urlencode({**params, "access_token": _TOKEN})
    try:
        with urllib.request.urlopen(f"{API}/{ruta}?{q}", timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        detalle = e.read().decode(errors="replace")[:300]
        print(f"Aviso {ruta}: {e.code} {detalle}")
        ERRORES.append(f"{e.code} {detalle}")
        return None


def insights(media_id: str) -> dict:
    out = {}
    # se piden de una en una para que una metrica no disponible no tumbe las demas
    for m in METRICAS:
        r = get(f"{media_id}/insights", {"metric": m})
        if r and r.get("data"):
            out[m] = r["data"][0].get("values", [{}])[0].get("value")
    return out


def main():
    ahora = dt.datetime.now(dt.timezone.utc)
    (RAIZ / "metricas").mkdir(exist_ok=True)
    for pub in sorted((RAIZ / "salida").glob("*/publicado.json")):
        p = json.loads(pub.read_text(encoding="utf-8"))
        gid = pub.parent.name
        ts = dt.datetime.fromisoformat(p["timestamp"].replace("+0000", "+00:00"))
        horas = (ahora - ts).total_seconds() / 3600
        ruta = RAIZ / "metricas" / f"{gid}.json"
        datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {"id": gid, "media_id": p["media_id"], "permalink": p.get("permalink")}
        for nombre, h in HITOS.items():
            # un hito vacio (la API no devolvio nada) se vuelve a intentar en la siguiente pasada
            if horas >= h and len(datos.get(nombre, {})) <= 1:
                valores = insights(p["media_id"])
                if valores:
                    datos[nombre] = {"tomado": ahora.isoformat(timespec="minutes"), **valores}
                    print(gid, nombre, datos[nombre])
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    # si la API rechaza las metricas (p. ej. el token no tiene el permiso de estadisticas),
    # se deja constancia para que el flujo abra una alerta
    if ERRORES and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("errores=1\n")
        with open(os.environ.get("RUNNER_TEMP", ".") + "/errores_metricas.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(sorted(set(ERRORES))[:5]))


if __name__ == "__main__":
    main()
