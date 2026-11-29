"""Voz en off de los reels.

Motor principal: voces neuronales de Microsoft (paquete `edge-tts`). Son gratis,
no necesitan clave y suenan mucho más humanas que Kokoro: respiran en las comas,
suben el tono en las preguntas y devuelven el tiempo exacto de cada palabra,
así que los subtítulos karaoke quedan sincronizados de verdad.

Respaldo: Kokoro local (el motor anterior). Se usa solo si la voz pedida es de
Kokoro o si edge-tts falla (sin red, servicio caído), para que la producción
diaria nunca se quede sin video.

API: sintetizar(texto, voz, velocidad, tono) -> (muestras float32 mono, sr, palabras|None)
     `palabras` es una lista de (inicio_s, fin_s) por palabra, o None si el
     motor no da tiempos (entonces producir.py los estima).
"""
from __future__ import annotations

import asyncio
import io
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

RAIZ = Path(__file__).resolve().parent.parent
MODELOS = RAIZ / "modelos"
SR = 24000

# Voz por defecto: masculina, cálida, español latino neutro. Alternativas
# probadas: es-CO-GonzaloNeural (más cercano), es-MX-DaliaNeural y
# es-CO-SalomeNeural (femeninas), es-US-AlonsoNeural.
VOZ_DEFECTO = "es-MX-JorgeNeural"
VELOCIDAD_DEFECTO = 1.06  # 6 % más rápido que lo normal: ágil sin atropellar
TONO_DEFECTO = 2  # Hz por encima: un punto más de asombro y energía


def es_kokoro(voz: str) -> bool:
    return not voz.startswith(("es-", "en-"))


def _recortar(m: np.ndarray, umbral: float = 0.01) -> tuple[np.ndarray, int]:
    """Quita el silencio del principio y del final; devuelve cuántas muestras quitó al inicio."""
    activo = np.where(np.abs(m) > umbral)[0]
    if not len(activo):
        return m, 0
    ini = max(0, activo[0] - int(0.03 * SR))
    fin = min(len(m), activo[-1] + int(0.06 * SR))
    return m[ini:fin], ini


def _a_mono_24k(datos: bytes) -> np.ndarray:
    try:
        m, sr = sf.read(io.BytesIO(datos), dtype="float32")
    except Exception:  # libsndfile sin soporte MP3: usar ffmpeg
        crudo = subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
            input=datos, capture_output=True, check=True,
        ).stdout
        return np.frombuffer(crudo, dtype=np.float32).copy()
    if m.ndim > 1:
        m = m.mean(axis=1)
    if sr != SR:
        x = np.linspace(0, len(m) - 1, int(len(m) * SR / sr))
        m = np.interp(x, np.arange(len(m)), m).astype(np.float32)
    return m


def _edge(texto: str, voz: str, velocidad: float, tono: int):
    import edge_tts

    async def run():
        com = edge_tts.Communicate(
            texto, voz,
            rate=f"{round((velocidad - 1) * 100):+d}%",
            pitch=f"{int(tono):+d}Hz",
            boundary="WordBoundary",
        )
        audio, marcas = bytearray(), []
        async for c in com.stream():
            if c["type"] == "audio":
                audio += c["data"]
            elif c["type"] == "WordBoundary":
                s = c["offset"] / 1e7
                marcas.append((s, s + c["duration"] / 1e7))
        return bytes(audio), marcas

    ultimo = None
    for _ in range(3):
        try:
            datos, marcas = asyncio.run(run())
            if datos:
                break
        except Exception as e:  # red inestable: reintentar
            ultimo = e
    else:
        raise RuntimeError(f"edge-tts no respondió: {ultimo}")
    m = _a_mono_24k(datos)
    m, quitado = _recortar(m)
    d = quitado / SR
    marcas = [(max(0.0, s - d), max(0.0, e - d)) for s, e in marcas]
    return m, SR, marcas


def asegurar_modelos():
    """Descarga los modelos de Kokoro (solo hacen falta como respaldo)."""
    MODELOS.mkdir(exist_ok=True)
    base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    for f in ["kokoro-v1.0.onnx", "voices-v1.0.bin"]:
        if not (MODELOS / f).exists():
            print(f"Descargando {f}...")
            subprocess.run(["curl", "-sSL", "-o", str(MODELOS / f), base + f], check=True)


_kokoro = None


def _kokoro_tts(texto: str, voz: str, velocidad: float):
    global _kokoro
    if _kokoro is None:
        asegurar_modelos()
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(str(MODELOS / "kokoro-v1.0.onnx"), str(MODELOS / "voices-v1.0.bin"))
    m, sr = _kokoro.create(texto, voice=voz, speed=velocidad, lang="es")
    m, _ = _recortar(m.astype(np.float32))
    return m, sr, None


def sintetizar(texto: str, voz: str = VOZ_DEFECTO, velocidad: float = VELOCIDAD_DEFECTO, tono: int = TONO_DEFECTO):
    if es_kokoro(voz):
        return _kokoro_tts(texto, voz, velocidad)
    try:
        return _edge(texto, voz, velocidad, tono)
    except Exception as e:
        print(f"Aviso: voz neuronal no disponible ({e}); uso Kokoro de respaldo.")
        return _kokoro_tts(texto, "em_alex", 1.05)


def pulir(pista: np.ndarray, sr: int) -> np.ndarray:
    """Acabado de locución: quita graves que embarran, comprime suave y deja el pico a -1 dB."""
    # filtro paso alto de 1.er orden a ~80 Hz
    a = np.exp(-2 * np.pi * 80 / sr)
    y = np.empty_like(pista)
    prev_x = prev_y = 0.0
    for i, x in enumerate(pista):
        prev_y = a * (prev_y + x - prev_x)
        prev_x = x
        y[i] = prev_y
    # compresión suave (tanh) para que las sílabas débiles no se pierdan en el móvil
    y = y / max(1e-6, np.abs(y).max())
    y = np.tanh(y * 1.6) / np.tanh(1.6)
    return (y * 0.89).astype(np.float32)
