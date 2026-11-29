#!/usr/bin/env python3
"""Estado de la cola de publicacion y alertas en GitHub Issues (sin IA, sin cupo de Claude).

Subcomandos:
  estado                       imprime el estado de la cola (JSON)
  necesita-produccion MODO     escribe produccion=1/0 en $GITHUB_OUTPUT
                               MODO=diario: produce si hay menos de 3 videos en cola
                               MODO=respaldo: produce solo si hoy no hay nada listo ni publicado
  esperar-hora                 duerme hasta las 18:00 de Bogota si el flujo arranco antes
  revisar                      abre una alerta si llevamos mas de MAX_HORAS sin publicar; la cierra si no
  alerta TITULO CUERPO         abre (o comenta) una issue con la etiqueta "alerta"
  cerrar TITULO CUERPO         cierra la issue abierta con ese titulo, si existe

Las alertas usan la CLI `gh` (preinstalada en los runners de GitHub) con GH_TOKEN y REPO.
GitHub avisa por correo al dueno del repositorio cuando se abre una issue.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BOGOTA = dt.timezone(dt.timedelta(hours=-5))
HORA_PUBLICACION = 18  # hora de Bogota
MAX_COLA = 3
MAX_HORAS = int(os.environ.get("MAX_HORAS_SIN_PUBLICAR", "30"))  # mas de 1 dia, con margen por retrasos de Actions
TITULO_SIN_PUBLICAR = "Alerta: la cuenta lleva más de un día sin publicar"


def ahora() -> dt.datetime:
    return dt.datetime.now(BOGOTA)


def aprobado(c: Path) -> bool:
    qa = c / "qa.md"
    return qa.exists() and "Resultado: APROBADO" in qa.read_text(encoding="utf-8")[:300]


def publicaciones() -> list[dict]:
    out = []
    for pub in sorted((RAIZ / "salida").glob("*/publicado.json")):
        p = json.loads(pub.read_text(encoding="utf-8"))
        ts = dt.datetime.fromisoformat(p["timestamp"].replace("+0000", "+00:00"))
        out.append({"id": pub.parent.name, "cuando": ts, "permalink": p.get("permalink")})
    return sorted(out, key=lambda x: x["cuando"])


def cola() -> list[str]:
    """Videos aprobados, sin publicar y sin veto (de cualquier fecha)."""
    out = []
    for c in sorted((RAIZ / "salida").iterdir()):
        if c.is_dir() and aprobado(c) and not (c / "publicado.json").exists() and not (c / "NO_PUBLICAR").exists():
            out.append(c.name)
    return out


def estado() -> dict:
    hoy = ahora().date().isoformat()
    pubs = publicaciones()
    ultima = pubs[-1] if pubs else None
    q = cola()
    return {
        "hoy": hoy,
        "cola": q,
        "listo_para_hoy": [i for i in q if i[:10] <= hoy],
        "publicado_hoy": bool(ultima and ultima["cuando"].astimezone(BOGOTA).date().isoformat() == hoy),
        "ultima_publicacion": ultima and {"id": ultima["id"], "cuando": ultima["cuando"].isoformat(), "permalink": ultima["permalink"]},
        "horas_sin_publicar": ultima and round((dt.datetime.now(dt.timezone.utc) - ultima["cuando"]).total_seconds() / 3600, 1),
    }


def salida_gha(clave: str, valor: str):
    ruta = os.environ.get("GITHUB_OUTPUT")
    if ruta:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(f"{clave}={valor}\n")
    print(f"{clave}={valor}")


# ---------- alertas (GitHub Issues) ----------

def gh(*args: str, check=True) -> str:
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        print(f"Aviso gh {' '.join(args[:2])}: {r.stderr.strip()}")
    return r.stdout


def issue_abierta(titulo: str) -> str | None:
    repo = os.environ["REPO"]
    datos = gh("issue", "list", "--repo", repo, "--state", "open", "--label", "alerta", "--limit", "50", "--json", "number,title")
    for i in json.loads(datos or "[]"):
        if i["title"] == titulo:
            return str(i["number"])
    return None


def alerta(titulo: str, cuerpo: str):
    repo = os.environ["REPO"]
    enlace = os.environ.get("RUN_URL")
    if enlace:
        cuerpo += f"\n\nEjecución: {enlace}"
    num = issue_abierta(titulo)
    if num:
        gh("issue", "comment", num, "--repo", repo, "--body", cuerpo)
        print(f"Alerta actualizada (#{num}): {titulo}")
        return
    gh("label", "create", "alerta", "--repo", repo, "--color", "d93f0b", "--description", "Avisos automáticos del sistema de publicación", "--force", check=False)
    gh("issue", "create", "--repo", repo, "--title", titulo, "--label", "alerta", "--body", cuerpo)
    print(f"Alerta abierta: {titulo}")


def cerrar(titulo: str, cuerpo: str):
    num = issue_abierta(titulo)
    if num:
        gh("issue", "close", num, "--repo", os.environ["REPO"], "--comment", cuerpo)
        print(f"Alerta cerrada (#{num}): {titulo}")


def resumen(e: dict) -> str:
    u = e["ultima_publicacion"]
    lineas = [
        f"- Última publicación: {u['id']} ({u['cuando']}, hace {e['horas_sin_publicar']} h) {u['permalink'] or ''}" if u else "- Nunca se ha publicado nada.",
        f"- Videos en cola: {len(e['cola'])} ({', '.join(e['cola']) or 'ninguno'})",
        f"- Listos para hoy ({e['hoy']}): {', '.join(e['listo_para_hoy']) or 'ninguno'}",
    ]
    return "\n".join(lineas)


def revisar():
    e = estado()
    print(json.dumps(e, ensure_ascii=False, indent=1))
    horas = e["horas_sin_publicar"]
    if horas is not None and horas <= MAX_HORAS:
        cerrar(TITULO_SIN_PUBLICAR, f"Se volvió a publicar.\n\n{resumen(e)}")
        return
    pistas = []
    if not e["cola"]:
        pistas.append("La cola está vacía: revisa la última ejecución de **Producir reel del día** (¿falta el secreto `CLAUDE_CODE_OAUTH_TOKEN` o se agotó el cupo de Claude?).")
    elif not e["listo_para_hoy"]:
        pistas.append("Hay videos en cola pero con fecha futura.")
    else:
        pistas.append("Hay videos listos pero no salen: revisa la última ejecución de **Publicar reel del día** (¿token de Instagram vencido o sin permisos?).")
    alerta(TITULO_SIN_PUBLICAR, f"Han pasado más de {MAX_HORAS} h sin publicar.\n\n{resumen(e)}\n\n" + "\n".join(f"- {p}" for p in pistas))


def esperar_hora():
    objetivo = ahora().replace(hour=HORA_PUBLICACION, minute=0, second=0, microsecond=0)
    faltan = (objetivo - ahora()).total_seconds()
    if 0 < faltan < 4 * 3600:
        print(f"Esperando {int(faltan // 60)} min hasta las {HORA_PUBLICACION}:00 de Bogotá")
        time.sleep(faltan)
    else:
        print("No hace falta esperar")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "estado":
        print(json.dumps(estado(), ensure_ascii=False, indent=1))
    elif cmd == "necesita-produccion":
        modo = sys.argv[2] if len(sys.argv) > 2 else "diario"
        e = estado()
        if modo == "respaldo":
            hace_falta = not e["listo_para_hoy"] and not e["publicado_hoy"]
        else:
            hace_falta = len(e["cola"]) < MAX_COLA
        print(json.dumps(e, ensure_ascii=False, indent=1))
        salida_gha("produccion", "1" if hace_falta else "0")
        salida_gha("en_cola", str(len(e["cola"])))
    elif cmd == "esperar-hora":
        esperar_hora()
    elif cmd == "revisar":
        revisar()
    elif cmd == "alerta":
        alerta(sys.argv[2], sys.argv[3])
    elif cmd == "cerrar":
        cerrar(sys.argv[2], sys.argv[3])
    else:
        sys.exit(f"Subcomando desconocido: {cmd}")


if __name__ == "__main__":
    main()
