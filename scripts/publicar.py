#!/usr/bin/env python3
"""Publica en Instagram el reel pendiente mas antiguo (API oficial de Instagram con Instagram Login).

Requiere variables de entorno (secretos de GitHub Actions):
  IG_TOKEN    token de larga duracion de la cuenta profesional
  IG_USER_ID  id de la cuenta de Instagram (lo devuelve /me)
  REPO        owner/nombre del repositorio PUBLICO donde estan los videos (lo pone Actions)
Opcionales: IG_API_VERSION (por defecto v25.0), RAMA (por defecto main), SOLO_PROBAR=1,
  FORZAR=1 (publica aunque ya se haya publicado algo hoy)

Un reel es "pendiente" si salida/<id>/qa.md dice APROBADO, no existe publicado.json,
no existe NO_PUBLICAR y la fecha del id es hoy o anterior (hora de Bogota).
Se publica como maximo un reel por dia (hora de Bogota), asi el flujo puede
ejecutarse varias veces al dia como respaldo sin duplicar publicaciones.
Los errores transitorios de la API (red, 429, 5xx) se reintentan con espera creciente.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BOGOTA = dt.timezone(dt.timedelta(hours=-5))
# Los tokens de "Instagram Login" empiezan por IG y van a graph.instagram.com;
# los de "Facebook Login" (EAA...) van a graph.facebook.com. Se aceptan ambos.
_TOKEN = os.environ.get("IG_TOKEN", "").strip().strip("\"'")
_HOST = "graph.facebook.com" if _TOKEN.startswith("EAA") else "graph.instagram.com"
API = f"https://{_HOST}/{os.environ.get('IG_API_VERSION', 'v25.0')}"


def llamar(metodo: str, ruta: str, datos: dict, intentos: int = 5) -> dict:
    datos = {**datos, "access_token": _TOKEN}
    cuerpo = urllib.parse.urlencode(datos).encode()
    url = f"{API}/{ruta}"
    for n in range(1, intentos + 1):
        if metodo == "GET":
            req = urllib.request.Request(url + "?" + cuerpo.decode())
        else:
            req = urllib.request.Request(url, data=cuerpo, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            detalle = e.read().decode(errors="replace")
            transitorio = e.code == 429 or e.code >= 500 or '"is_transient":true' in detalle
            if not transitorio or n == intentos:
                raise SystemExit(f"Error de la API ({e.code}) en {ruta}: {detalle}")
            print(f"Error transitorio ({e.code}) en {ruta}, reintento {n}/{intentos - 1}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if n == intentos:
                raise SystemExit(f"Sin conexion con la API en {ruta}: {e}")
            print(f"Fallo de red en {ruta} ({e}), reintento {n}/{intentos - 1}")
        time.sleep(15 * n)
    raise AssertionError("inalcanzable")


def publicado_hoy() -> str | None:
    hoy = dt.datetime.now(BOGOTA).date()
    for pub in (RAIZ / "salida").glob("*/publicado.json"):
        ts = json.loads(pub.read_text(encoding="utf-8")).get("timestamp", "")
        try:
            cuando = dt.datetime.fromisoformat(ts.replace("+0000", "+00:00")).astimezone(BOGOTA).date()
        except ValueError:
            continue
        if cuando == hoy:
            return pub.parent.name
    return None


def salida_gha(clave: str, valor: str):
    ruta = os.environ.get("GITHUB_OUTPUT")
    if ruta:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(f"{clave}={valor}\n")


def crear_contenedor(uid: str, base: str, caption: str) -> str:
    """Crea el contenedor del reel y espera a FINISHED (hasta 10 minutos). Devuelve su id."""
    cont = llamar("POST", f"{uid}/media", {
        "media_type": "REELS",
        "video_url": f"{base}/video.mp4",
        "cover_url": f"{base}/portada.jpg",
        "caption": caption,
        "share_to_feed": "true",
    })["id"]
    for _ in range(60):
        estado = llamar("GET", cont, {"fields": "status_code,status"})
        if estado.get("status_code") == "FINISHED":
            return cont
        if estado.get("status_code") in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"Instagram rechazo el video: {estado}")
        time.sleep(10)
    raise RuntimeError("El contenedor no termino de procesarse en 10 minutos")


def publicar_contenedor(uid: str, cont: str) -> str:
    """Publica el contenedor sin arriesgar un duplicado: si la llamada falla, antes de
    reintentar se comprueba si Instagram llego a publicarlo."""
    for intento in range(1, 4):
        try:
            return llamar("POST", f"{uid}/media_publish", {"creation_id": cont}, intentos=1)["id"]
        except SystemExit as e:
            print(f"Fallo al publicar ({e}); comprobando el contenedor")
            time.sleep(20 * intento)
            if llamar("GET", cont, {"fields": "status_code"}).get("status_code") == "PUBLISHED":
                ultimo = llamar("GET", f"{uid}/media", {"fields": "id", "limit": "1"})["data"][0]["id"]
                print("El contenedor ya estaba publicado")
                return ultimo
            if intento == 3:
                raise
    raise AssertionError("inalcanzable")


def pendientes() -> list[Path]:
    hoy = dt.datetime.now(BOGOTA).date().isoformat()
    out = []
    for c in sorted((RAIZ / "salida").iterdir()):
        if not c.is_dir():
            continue
        qa = c / "qa.md"
        if (c / "publicado.json").exists() or (c / "NO_PUBLICAR").exists():
            continue
        if not qa.exists():
            continue
        cabecera = qa.read_text(encoding="utf-8")[:300]
        if "Resultado: APROBADO" not in cabecera:
            continue
        if c.name[:10] > hoy:
            continue
        out.append(c)
    return out


def main():
    ya = publicado_hoy()
    if ya and not os.environ.get("FORZAR") and not os.environ.get("SOLO_PROBAR"):
        print(f"Hoy ya se publico {ya}; no se publica otro.")
        salida_gha("resultado", "ya_publicado")
        return
    cola = pendientes()
    if not cola:
        print("No hay reels pendientes de publicar.")
        salida_gha("resultado", "cola_vacia")
        return
    c = cola[0]
    repo, rama = os.environ["REPO"], os.environ.get("RAMA", "main")
    base = f"https://raw.githubusercontent.com/{repo}/{rama}/salida/{c.name}"
    caption = (c / "publicacion.txt").read_text(encoding="utf-8").strip()[:2200]
    print(f"Publicando {c.name}")
    if os.environ.get("SOLO_PROBAR"):
        print("SOLO_PROBAR activo: no se publica.", base)
        tipo = "Instagram Login (IG...)" if _TOKEN.startswith("IG") else "Facebook Login (EAA...)" if _TOKEN.startswith("EAA") else "desconocido"
        print(f"Token: tipo {tipo}, {len(_TOKEN)} caracteres, API {_HOST}")
        yo = llamar("GET", os.environ["IG_USER_ID"].strip(), {"fields": "username"})
        print(f"Token valido: publicaria en @{yo.get('username')}")
        return
    uid = os.environ["IG_USER_ID"]
    # Instagram a veces rechaza el video al descargarlo (ERROR) sin que el archivo tenga
    # problemas; se reintenta con un contenedor nuevo antes de rendirse.
    for intento in range(1, 4):
        try:
            cont = crear_contenedor(uid, base, caption)
            break
        except RuntimeError as e:
            if intento == 3:
                raise SystemExit(str(e))
            print(f"{e}. Reintento {intento}/2 en 60 s")
            time.sleep(60)
    media = publicar_contenedor(uid, cont)
    # se guarda el registro en cuanto existe la publicacion, para que un fallo al pedir
    # el enlace no haga que el siguiente intento publique el mismo video otra vez
    registro = c / "publicado.json"
    marca = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    registro.write_text(json.dumps({"media_id": media, "id": media, "timestamp": marca}, indent=1), encoding="utf-8")
    try:
        info = llamar("GET", media, {"fields": "permalink,timestamp"})
    except SystemExit as e:
        print(f"Aviso: publicado, pero no se pudo leer el enlace: {e}")
        info = {}
    registro.write_text(json.dumps({"media_id": media, "id": media, "timestamp": marca, **info}, indent=1), encoding="utf-8")
    print("Publicado:", info.get("permalink"))
    salida_gha("resultado", "publicado")


if __name__ == "__main__":
    if not os.environ.get("IG_TOKEN") or not os.environ.get("IG_USER_ID"):
        sys.exit("Faltan IG_TOKEN o IG_USER_ID")
    main()
