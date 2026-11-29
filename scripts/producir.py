#!/usr/bin/env python3
"""Convierte un guion JSON en un reel 9:16 listo para Instagram.

Uso:  python scripts/producir.py guiones/<id>.json

Pasos: voz neuronal (edge-tts, gratis; Kokoro de respaldo) -> tiempos de palabras -> render Remotion
-> portada -> normalizacion con FFmpeg -> salida/<id>/
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from voz import (  # noqa: E402
    TONO_DEFECTO, VELOCIDAD_DEFECTO, VOZ_DEFECTO, asegurar_modelos, es_kokoro, pulir, sintetizar,
)

RAIZ = Path(__file__).resolve().parent.parent
VIDEO = RAIZ / "video"
PAUSA = 0.24  # silencio normal entre bloques
PAUSA_GANCHO = 0.38  # respiro tras el gancho: deja que el dato "caiga"
PAUSA_PREGUNTA = 0.5  # tras una pregunta, el espectador piensa la respuesta
PAUSA_REMATE = 0.45  # suspense antes del remate final
COLA_CIERRE = 1.2  # segundos extra para que el sello final respire


def navegador() -> str | None:
    for p in [
        os.environ.get("RPC_CHROME"),
        "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell",
    ]:
        if p and Path(p).exists():
            return p
    return None  # Remotion descargara su propio navegador


def pausa_tras(i: int, bloques: list) -> float:
    b = bloques[i]
    if "pausa" in b:
        return float(b["pausa"])
    texto = b["narracion"].strip()
    if texto.endswith("?"):
        return PAUSA_PREGUNTA
    if i == 0:
        return PAUSA_GANCHO
    if i == len(bloques) - 2 or (i + 1 < len(bloques) and bloques[i + 1]["escena"]["tipo"] == "cierre"):
        return PAUSA_REMATE
    return PAUSA


def palabras_con_marcas(texto: str, inicio: float, marcas, dur: float):
    """Usa los tiempos reales que devuelve la voz neuronal si casan con el texto."""
    palabras = texto.split()
    if not marcas or len(marcas) != len(palabras):
        return tiempos_palabras(texto, inicio, dur)
    return [{"w": w, "s": round(inicio + s, 3), "e": round(inicio + e, 3)} for w, (s, e) in zip(palabras, marcas)]


def tiempos_palabras(texto: str, inicio: float, dur: float):
    """Reparte la duracion del bloque entre palabras segun su longitud.
    Aproximacion suficiente para subtitulos de 1 a 3 palabras."""
    palabras = texto.split()
    pesos = [len(w.strip("¿¡?!.,;:")) + 2 + (3 if w[-1] in ".,;:?!" else 0) for w in palabras]
    total = sum(pesos)
    t = inicio
    out = []
    for w, p in zip(palabras, pesos):
        d = dur * p / total
        out.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)})
        t += d
    return out


def main(ruta_guion: str):
    g = json.loads(Path(ruta_guion).read_text(encoding="utf-8"))
    gid = g["id"]
    salida = RAIZ / "salida" / gid
    salida.mkdir(parents=True, exist_ok=True)
    publico = VIDEO / "public" / gid
    publico.mkdir(parents=True, exist_ok=True)

    voz = os.environ.get("RPC_VOZ") or g.get("voz") or VOZ_DEFECTO
    if g.get("voz") == "em_alex" and not os.environ.get("RPC_VOZ"):
        voz = VOZ_DEFECTO  # guiones antiguos: pasar a la voz neuronal
    vel = float(g.get("velocidad", VELOCIDAD_DEFECTO))
    if voz != g.get("voz") and vel > 1.08:
        vel = VELOCIDAD_DEFECTO  # 1,12 era para Kokoro; en voz neuronal suena atropellado
    tono = int(g.get("tono", TONO_DEFECTO))
    if es_kokoro(voz):
        asegurar_modelos()
    print(f"Voz: {voz}  velocidad {vel}  tono {tono:+d} Hz")

    audio, palabras, escenas = [], [], []
    t = 0.25
    sr = 24000
    audio.append(np.zeros(int(sr * t), dtype=np.float32))
    bloques = g["bloques"]
    for i, b in enumerate(bloques):
        texto = b["narracion"].strip()
        muestras, sr, marcas = sintetizar(texto, voz, vel, tono)
        dur = len(muestras) / sr
        palabras += palabras_con_marcas(texto, t, marcas, dur)
        pausa = pausa_tras(i, bloques)
        esc = dict(b["escena"])
        esc["inicio"] = round(max(0, t - (0.1 if i else 0)), 3)
        fin = t + dur + pausa
        if esc["tipo"] == "cierre":
            fin += COLA_CIERRE
        esc["fin"] = round(fin, 3)
        escenas.append(esc)
        audio.append(muestras.astype(np.float32))
        audio.append(np.zeros(int(sr * pausa), dtype=np.float32))
        t = fin if esc["tipo"] != "cierre" else t + dur + pausa
    duracion = escenas[-1]["fin"]
    pista = np.concatenate(audio)
    pista = pulir(pista, sr)
    sf.write(publico / "voz.wav", pista, sr)
    shutil.copy(publico / "voz.wav", salida / "voz.wav")

    props = {
        "id": gid,
        "tema": g["tema"],
        "titulo": g["titulo"],
        "tituloAcento": g["tituloAcento"],
        "duracion": round(duracion + 0.2, 3),
        "audio": f"{gid}/voz.wav",
        "escenas": escenas,
        "palabras": palabras,
        "fuente": g["fuente"],
        "evidencia": g["evidencia"],
    }
    (salida / "props.json").write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")

    base = [shutil.which("npx") or "npx", "remotion"]  # en Windows es npx.cmd
    extra = ["--props", str(salida / "props.json")]
    nav = navegador()
    if nav:
        extra += ["--browser-executable", nav]
    crudo = salida / "crudo.mp4"
    subprocess.run(base + ["render", "src/index.ts", "Dato", str(crudo), "--codec", "h264", "--concurrency", "4"] + extra, cwd=VIDEO, check=True)
    subprocess.run(base + ["still", "src/index.ts", "Portada", str(salida / "portada.jpg"), "--image-format", "jpeg"] + extra, cwd=VIDEO, check=True)

    # Normaliza al formato que pide la API de Instagram: H.264, yuv420p, AAC 48 kHz, moov al inicio
    final = salida / "video.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(crudo),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-crf", "20", "-r", "30",
        "-c:a", "aac", "-ar", "48000", "-b:a", "128k", "-movflags", "+faststart", str(final),
    ], check=True)
    crudo.unlink(missing_ok=True)

    pub = g.get("publicacion", {})
    texto = pub.get("descripcion", "") + "\n\n" + " ".join(pub.get("hashtags", []))
    (salida / "publicacion.txt").write_text(texto.strip() + "\n", encoding="utf-8")
    shutil.rmtree(publico, ignore_errors=True)
    print(f"Listo: {final}  ({duracion:.1f} s)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
