import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  random,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
  Sequence,
} from 'remotion';
import '@fontsource/montserrat/800.css';
import '@fontsource/montserrat/900.css';
import {C, FUENTE, Tema, contorno, temaDe} from './marca';

export const FPS = 30;

export type Palabra = {w: string; s: number; e: number};
export type Escena =
  | {tipo: 'svg'; inicio: number; fin: number; svg: string; etiqueta?: string}
  | {tipo: 'numero'; inicio: number; fin: number; valor: number; decimales?: number; unidad?: string; etiqueta: string}
  | {tipo: 'comparacion'; inicio: number; fin: number; a: {nombre: string; valor: number; texto: string}; b: {nombre: string; valor: number; texto: string}}
  | {tipo: 'lista'; inicio: number; fin: number; titulo: string; items: string[]}
  | {tipo: 'cierre'; inicio: number; fin: number};

export type DatoProps = {
  id: string;
  tema: string; // etiqueta corta, p. ej. "CUERPO", "ESPACIO"
  titulo: string; // gancho, 2 a 5 palabras
  tituloAcento: string; // parte resaltada del gancho
  duracion: number; // segundos
  audio: string; // ruta relativa a public/
  musica?: string; // ruta relativa a public/, opcional
  escenas: Escena[];
  palabras: Palabra[];
  fuente: string; // cita corta de la fuente principal
  evidencia: string; // p. ej. "Revisión científica", "Dato histórico", "NASA"
};

const sec = (f: number) => f / FPS;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const GANCHO = 2.6; // segundos en que el título ocupa el protagonismo (debe leerse sin sonido)

/* ---------- fondo vivo ---------- */

const Fondo: React.FC<{tema: Tema}> = ({tema}) => {
  const frame = useCurrentFrame();
  const ang = 160 + Math.sin(frame / 90) * 25;
  const manchas = [0, 1, 2].map((i) => ({
    x: 540 + Math.sin(frame / (70 + i * 23) + i * 2) * 420,
    y: 960 + Math.cos(frame / (85 + i * 17) + i) * 700,
    r: 520 + i * 90,
    o: 0.55 - i * 0.12,
  }));
  const off = (frame * 0.6) % 72;
  return (
    <AbsoluteFill style={{background: `linear-gradient(${ang}deg, ${tema.a} 0%, ${tema.b} 100%)`, overflow: 'hidden'}}>
      {manchas.map((m, i) => (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: m.x - m.r,
            top: m.y - m.r,
            width: m.r * 2,
            height: m.r * 2,
            borderRadius: '50%',
            background: `radial-gradient(circle, ${i === 1 ? C.blanco : tema.brillo} 0%, transparent 65%)`,
            opacity: m.o,
            mixBlendMode: 'soft-light',
          }}
        />
      ))}
      <svg width="1080" height="1920" style={{position: 'absolute', opacity: 0.16}}>
        <defs>
          <pattern id="pts" width="72" height="72" patternUnits="userSpaceOnUse" patternTransform={`translate(${off} ${-off})`}>
            <circle cx="36" cy="36" r="4" fill={C.blanco} />
          </pattern>
        </defs>
        <rect width="1080" height="1920" fill="url(#pts)" />
      </svg>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, transparent 55%, rgba(29,26,43,0.45) 100%)'}} />
    </AbsoluteFill>
  );
};

// Chispas que suben y titilan: dan sensación de "maravilla" sin distraer.
const Chispas: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {Array.from({length: 22}).map((_, i) => {
        const x = random(`x${i}`) * 1080;
        const vel = 0.6 + random(`v${i}`) * 1.4;
        const y = 1920 - ((random(`y${i}`) * 1920 + frame * vel * 2) % 2100);
        const tam = 6 + random(`t${i}`) * 14;
        const brillo = 0.35 + 0.65 * Math.abs(Math.sin(frame / (10 + random(`b${i}`) * 20) + i));
        const estrella = i % 3 === 0;
        return estrella ? (
          <svg key={i} width={tam * 3} height={tam * 3} viewBox="-10 -10 20 20" style={{position: 'absolute', left: x, top: y, opacity: brillo, transform: `rotate(${frame * 2 + i * 40}deg)`}}>
            <path d="M0 -10 L2.5 -2.5 L10 0 L2.5 2.5 L0 10 L-2.5 2.5 L-10 0 L-2.5 -2.5 Z" fill={C.blanco} />
          </svg>
        ) : (
          <div key={i} style={{position: 'absolute', left: x, top: y, width: tam, height: tam, borderRadius: '50%', background: C.blanco, opacity: brillo * 0.6}} />
        );
      })}
    </AbsoluteFill>
  );
};

/* ---------- piezas comunes ---------- */

const Cabecera: React.FC<{tema: string}> = ({tema}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame, fps, config: {damping: 14, stiffness: 160}});
  return (
    <div style={{position: 'absolute', top: 70, left: 60, right: 60, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: FUENTE, transform: `translateY(${(1 - s) * -120}px)`}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
        <div style={{width: 58, height: 58, borderRadius: 29, background: C.amarillo, border: `5px solid ${C.tinta}`, display: 'flex', alignItems: 'center', justifyContent: 'center', color: C.tinta, fontWeight: 900, fontSize: 36, transform: `rotate(${Math.sin(frame / 12) * 10}deg)`}}>?</div>
        <div style={{fontWeight: 900, fontSize: 34, color: C.blanco, letterSpacing: 1, ...contorno(6)}}>RARO PERO CIERTO</div>
      </div>
      <div style={{background: C.blanco, color: C.tinta, fontWeight: 900, fontSize: 28, padding: '10px 22px', borderRadius: 14, letterSpacing: 2, border: `5px solid ${C.tinta}`, boxShadow: `0 6px 0 ${C.tinta}`}}>{tema.toUpperCase()}</div>
    </div>
  );
};

// Gancho: entra palabra a palabra, grande, y a los ~2,6 s se encoge a su sitio
// arriba para dejar paso a la escena. Funciona en silencio.
const Titulo: React.FC<{titulo: string; acento: string; grande?: boolean}> = ({titulo, acento, grande}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const palabras = titulo.toUpperCase().split(' ');
  const encoge = grande ? 0 : interpolate(frame, [GANCHO * fps, GANCHO * fps + 12], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const size = grande ? 128 : interpolate(encoge, [0, 1], [104, 68]);
  // durante el gancho el título va centrado en pantalla; luego sube a su sitio
  const top = grande ? 520 : interpolate(encoge, [0, 1], [560, 180]);
  const nAcento = palabras.length;
  const sa = spring({frame: frame - nAcento * 4 - 2, fps, config: {damping: 10, stiffness: 180}});
  const barra = interpolate(frame, [nAcento * 4, nAcento * 4 + 8], [0, 1], clamp);
  const respira = 1 + Math.sin(frame / 14) * 0.015;
  return (
    <div style={{position: 'absolute', top, left: 40, right: 40, textAlign: 'center', fontFamily: FUENTE, fontWeight: 900, lineHeight: 1.02, transform: `scale(${respira})`}}>
      <div style={{fontSize: size, color: C.blanco, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '0 0.25em'}}>
        {palabras.map((w, i) => {
          const s = spring({frame: frame - i * 4, fps, config: {damping: 11, stiffness: 200}});
          return (
            <span key={i} style={{display: 'inline-block', opacity: s, transform: `translateY(${(1 - s) * 60}px) scale(${interpolate(s, [0, 1], [1.8, 1])}) rotate(${(1 - s) * (i % 2 ? 8 : -8)}deg)`, ...contorno(size * 0.12)}}>
              {w}
            </span>
          );
        })}
      </div>
      <div style={{position: 'relative', display: 'inline-block', marginTop: 16, transform: `rotate(-2.5deg) scale(${interpolate(sa, [0, 1], [0.3, 1])})`, opacity: sa}}>
        <div style={{position: 'absolute', inset: 0, background: C.amarillo, borderRadius: 18, border: `6px solid ${C.tinta}`, boxShadow: `0 10px 0 ${C.tinta}`, transform: `scaleX(${barra})`, transformOrigin: 'left'}} />
        <div style={{position: 'relative', fontSize: size, color: C.tinta, padding: '4px 26px'}}>{acento.toUpperCase()}</div>
      </div>
    </div>
  );
};

const Subtitulos: React.FC<{palabras: Palabra[]}> = ({palabras}) => {
  const frame = useCurrentFrame();
  const t = sec(frame);
  // grupos de hasta 3 palabras, cortando en signos de puntuación
  const grupos: Palabra[][] = [];
  let g: Palabra[] = [];
  palabras.forEach((p) => {
    g.push(p);
    if (g.length === 3 || /[.,;:?!]$/.test(p.w)) {
      grupos.push(g);
      g = [];
    }
  });
  if (g.length) grupos.push(g);
  const actual = grupos.find((gr) => t >= gr[0].s - 0.05 && t < gr[gr.length - 1].e + 0.15);
  if (!actual) return null;
  const pop = interpolate(t - actual[0].s, [0, 0.1, 0.18], [0.7, 1.08, 1], clamp);
  // una sola palabra encendida: la última que ya empezó a sonar
  let iActiva = -1;
  actual.forEach((p, k) => {
    if (t >= p.s - 0.02) iActiva = k;
  });
  return (
    <div style={{position: 'absolute', top: 1440, left: 30, right: 30, display: 'flex', justifyContent: 'center', fontFamily: FUENTE}}>
      <div style={{transform: `scale(${pop})`, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '0 30px', maxWidth: 1020}}>
        {actual.map((p, i) => {
          const activa = i === iActiva;
          const k = interpolate(t - p.s, [0, 0.06, 0.14], [1, 1.12, 1.04], clamp);
          return (
            <span
              key={i}
              style={{
                display: 'inline-block',
                fontWeight: 900,
                fontSize: 82,
                textTransform: 'uppercase',
                color: activa ? C.amarillo : C.blanco,
                transform: activa ? `scale(${k}) rotate(-2deg)` : 'none',
                margin: activa ? '0 14px' : 0, // deja aire para que la palabra crecida no pise a sus vecinas
                ...contorno(14),
              }}
            >
              {p.w.replace(/[.,;:]$/, '')}
            </span>
          );
        })}
      </div>
    </div>
  );
};

const Progreso: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  return (
    <div style={{position: 'absolute', bottom: 0, left: 0, right: 0, height: 18, background: 'rgba(29,26,43,0.5)'}}>
      <div style={{height: '100%', width: `${(frame / durationInFrames) * 100}%`, background: C.amarillo, borderRight: `6px solid ${C.tinta}`}} />
    </div>
  );
};

// Barrido diagonal entre escenas: dos franjas (amarilla y blanca) cruzan la
// pantalla en 10 fotogramas y tapan el corte.
const Barrido: React.FC<{tema: Tema}> = ({tema}) => {
  const frame = useCurrentFrame();
  const franja = (retraso: number, color: string, ancho: number) => {
    const x = interpolate(frame - retraso, [0, 10], [-1500, 1700], {...clamp, easing: Easing.inOut(Easing.quad)});
    return <div style={{position: 'absolute', top: -400, left: x, width: ancho, height: 2800, background: color, transform: 'rotate(14deg)', borderLeft: `10px solid ${C.tinta}`, borderRight: `10px solid ${C.tinta}`}} />;
  };
  return (
    <AbsoluteFill style={{overflow: 'hidden', pointerEvents: 'none'}}>
      {franja(0, C.amarillo, 260)}
      {franja(2, tema.brillo, 140)}
    </AbsoluteFill>
  );
};

/* ---------- escenas ---------- */

// Entrada y salida de cada escena; la variante cambia con el índice para que
// ningún corte se sienta igual al anterior.
const Entrada: React.FC<{children: React.ReactNode; i: number; dur: number}> = ({children, i, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame, fps, config: {damping: 12, stiffness: 130}});
  const sal = interpolate(frame, [dur - 8, dur], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
  const v = i % 3;
  const dx = v === 0 ? (1 - s) * 700 : v === 2 ? (1 - s) * -700 : 0;
  const dy = v === 1 ? (1 - s) * 500 : 0;
  const rot = v === 0 ? (1 - s) * 18 : v === 2 ? (1 - s) * -18 : 0;
  const esc = v === 1 ? interpolate(s, [0, 1], [0.3, 1]) : 1;
  const flota = Math.sin(frame / 18) * 12;
  return (
    <div
      style={{
        position: 'absolute',
        top: 470,
        left: 0,
        right: 0,
        height: 940,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        opacity: Math.min(1, s * 1.5) * (1 - sal),
        transform: `translate(${dx + sal * (v === 2 ? 600 : -600)}px, ${dy + flota}px) rotate(${rot + sal * -10}deg) scale(${esc * (1 - sal * 0.3)})`,
      }}
    >
      {children}
    </div>
  );
};

const Rotulo: React.FC<{texto: string; size?: number}> = ({texto, size = 62}) => (
  <div style={{fontFamily: FUENTE, fontWeight: 900, fontSize: size, color: C.blanco, textAlign: 'center', maxWidth: 980, lineHeight: 1.05, ...contorno(size * 0.14)}}>{texto.toUpperCase()}</div>
);

// Ilustración sobre tarjeta blanca con efecto Ken Burns (zoom lento + paneo).
const EscenaSvg: React.FC<{svg: string; etiqueta?: string; i: number; dur: number}> = ({svg, etiqueta, i, dur}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [0, dur], [0, 1], clamp);
  const zoom = interpolate(p, [0, 1], [1.0, 1.18]);
  const dir = i % 2 ? 1 : -1;
  const panX = interpolate(p, [0, 1], [-24 * dir, 24 * dir]);
  const panY = interpolate(p, [0, 1], [16, -16]);
  return (
    <Entrada i={i} dur={dur}>
      <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 28}}>
        {etiqueta ? <Rotulo texto={etiqueta} /> : null}
        <div style={{width: 760, height: 760, borderRadius: 56, background: C.blanco, border: `10px solid ${C.tinta}`, boxShadow: `0 18px 0 ${C.tinta}`, overflow: 'hidden', transform: `rotate(${dir * 1.5}deg)`}}>
          <div
            style={{width: 760, height: 760, transform: `translate(${panX}px, ${panY}px) scale(${zoom})`}}
            dangerouslySetInnerHTML={{__html: svg.replace('<svg', '<svg width="760" height="760"')}}
          />
        </div>
      </div>
    </Entrada>
  );
};

// Rayos que giran detrás de cifras y del sello final.
const Rayos: React.FC<{color?: string; size?: number; opacidad?: number}> = ({color = C.blanco, size = 1100, opacidad = 0.22}) => {
  const frame = useCurrentFrame();
  return (
    <svg width={size} height={size} viewBox="-100 -100 200 200" style={{position: 'absolute', opacity: opacidad, transform: `rotate(${frame * 0.8}deg)`}}>
      {Array.from({length: 16}).map((_, k) => {
        const a = (k / 16) * Math.PI * 2;
        const b = a + Math.PI / 32;
        return <path key={k} d={`M0 0 L${Math.cos(a) * 100} ${Math.sin(a) * 100} L${Math.cos(b) * 100} ${Math.sin(b) * 100} Z`} fill={color} />;
      })}
    </svg>
  );
};

const EscenaNumero: React.FC<{valor: number; decimales?: number; unidad?: string; etiqueta: string; i: number; dur: number}> = ({valor, decimales = 0, unidad, etiqueta, i, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const v = interpolate(frame, [4, 34], [0, valor], {...clamp, easing: Easing.out(Easing.cubic)});
  const golpe = spring({frame: frame - 34, fps, config: {damping: 7, stiffness: 220}});
  const k = 1 + Math.sin(golpe * Math.PI) * 0.12;
  return (
    <Entrada i={i} dur={dur}>
      <Rayos />
      <div style={{textAlign: 'center', fontFamily: FUENTE, position: 'relative'}}>
        <div style={{fontWeight: 900, fontSize: 280, color: C.amarillo, lineHeight: 1, transform: `scale(${k})`, ...contorno(22)}}>
          {v.toLocaleString('es', {minimumFractionDigits: decimales, maximumFractionDigits: decimales})}
          {unidad ? <span style={{fontSize: 120, color: C.blanco, ...contorno(14)}}> {unidad}</span> : null}
        </div>
        <div style={{marginTop: 40}}>
          <Rotulo texto={etiqueta} size={64} />
        </div>
      </div>
    </Entrada>
  );
};

const EscenaComparacion: React.FC<{a: {nombre: string; valor: number; texto: string}; b: {nombre: string; valor: number; texto: string}; i: number; dur: number}> = ({a, b, i, dur}) => {
  const frame = useCurrentFrame();
  const max = Math.max(a.valor, b.valor) || 1;
  const crece = (retraso: number) => interpolate(frame, [8 + retraso, 38 + retraso], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.6))});
  const barra = (x: typeof a, color: string, retraso: number) => {
    const c = crece(retraso);
    return (
      <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', width: 420}}>
        <div style={{fontFamily: FUENTE, fontWeight: 900, fontSize: 72, color: C.blanco, marginBottom: 18, opacity: Math.min(1, c * 2), ...contorno(10)}}>{x.texto}</div>
        <div style={{height: 580, display: 'flex', alignItems: 'flex-end'}}>
          <div style={{width: 250, height: Math.max(0, 580 * (x.valor / max) * c), background: `linear-gradient(180deg, ${C.blanco} 0%, ${color} 22%)`, borderRadius: '28px 28px 0 0', border: `8px solid ${C.tinta}`, boxShadow: `10px 0 0 ${C.tinta}`}} />
        </div>
        <div style={{marginTop: 20}}>
          <Rotulo texto={x.nombre} size={52} />
        </div>
      </div>
    );
  };
  return (
    <Entrada i={i} dur={dur}>
      <div style={{display: 'flex', gap: 40, alignItems: 'flex-end'}}>
        {barra(a, C.turquesa, 0)}
        {barra(b, C.amarillo, 8)}
      </div>
    </Entrada>
  );
};

const EscenaLista: React.FC<{titulo: string; items: string[]; i: number; dur: number}> = ({titulo, items, i, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <Entrada i={i} dur={dur}>
      <div style={{fontFamily: FUENTE, width: 940}}>
        <div style={{marginBottom: 34, textAlign: 'left'}}>
          <Rotulo texto={titulo} size={66} />
        </div>
        {items.map((it, k) => {
          const s = spring({frame: frame - 6 - k * 10, fps, config: {damping: 12, stiffness: 170}});
          return (
            <div key={k} style={{opacity: s, transform: `translateX(${(1 - s) * -120}px) scale(${interpolate(s, [0, 1], [0.8, 1])})`, display: 'flex', alignItems: 'center', gap: 24, marginBottom: 22, background: C.blanco, border: `7px solid ${C.tinta}`, boxShadow: `0 10px 0 ${C.tinta}`, borderRadius: 30, padding: '14px 22px'}}>
              <div style={{flex: 'none', width: 78, height: 78, borderRadius: 39, background: C.amarillo, border: `6px solid ${C.tinta}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 900, fontSize: 42, color: C.tinta, transform: `rotate(${(1 - s) * -180}deg)`}}>{k + 1}</div>
              <div style={{fontWeight: 900, fontSize: 52, color: C.tinta, lineHeight: 1.05}}>{it}</div>
            </div>
          );
        })}
      </div>
    </Entrada>
  );
};

const Confeti: React.FC<{tema: Tema}> = ({tema}) => {
  const frame = useCurrentFrame();
  const colores = [C.amarillo, C.blanco, tema.brillo, C.turquesa, C.magenta];
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {Array.from({length: 46}).map((_, k) => {
        const ang = random(`ca${k}`) * Math.PI * 2;
        const vel = 18 + random(`cv${k}`) * 26;
        const t = frame;
        const x = 540 + Math.cos(ang) * vel * t * 0.9;
        const y = 900 + Math.sin(ang) * vel * t * 0.9 + 0.9 * t * t;
        const o = interpolate(frame, [0, 4, 40, 55], [0, 1, 1, 0], clamp);
        return <div key={k} style={{position: 'absolute', left: x, top: y, width: 22, height: 12 + (k % 3) * 8, background: colores[k % colores.length], border: `3px solid ${C.tinta}`, borderRadius: 4, opacity: o, transform: `rotate(${t * (8 + k)}deg)`}} />;
      })}
    </AbsoluteFill>
  );
};

const EscenaCierre: React.FC<{fuente: string; evidencia: string; tema: Tema}> = ({fuente, evidencia, tema}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const golpe = spring({frame, fps, config: {damping: 8, stiffness: 200}});
  // pequeño temblor de cámara en el impacto del sello
  const temblor = interpolate(frame, [6, 16], [1, 0], clamp);
  const sx = Math.sin(frame * 2.7) * 14 * temblor;
  const sy = Math.cos(frame * 3.1) * 14 * temblor;
  const info = spring({frame: frame - 14, fps, config: {damping: 14, stiffness: 140}});
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', fontFamily: FUENTE, transform: `translate(${sx}px, ${sy}px)`}}>
      <Rayos size={1500} opacidad={0.25 * golpe} />
      <div style={{position: 'relative', transform: `rotate(-8deg) scale(${interpolate(golpe, [0, 1], [2.6, 1])})`, opacity: golpe, background: C.blanco, border: `16px solid ${C.tinta}`, boxShadow: `0 20px 0 ${C.tinta}`, borderRadius: 36, padding: '34px 56px', color: tema.a, fontWeight: 900, fontSize: 128, textAlign: 'center', lineHeight: 1}}>
        RARO<br />PERO<br />
        <span style={{color: C.tinta, background: C.amarillo, padding: '0 14px', borderRadius: 14}}>CIERTO</span>
      </div>
      <div style={{position: 'relative', marginTop: 80, opacity: info, transform: `translateY(${(1 - info) * 60}px)`, background: C.tinta, color: C.blanco, borderRadius: 20, padding: '18px 30px', fontWeight: 800, fontSize: 34, maxWidth: 940, textAlign: 'center'}}>
        {evidencia.toUpperCase()} · {fuente}
      </div>
      <div style={{position: 'relative', marginTop: 40, opacity: info, fontWeight: 900, fontSize: 52, color: C.blanco, ...contorno(8)}}>UN DATO RARO CADA DÍA</div>
      <Confeti tema={tema} />
    </AbsoluteFill>
  );
};

const RenderEscena: React.FC<{e: Escena; p: DatoProps; i: number; dur: number; tema: Tema}> = ({e, p, i, dur, tema}) => {
  switch (e.tipo) {
    case 'svg':
      return <EscenaSvg svg={e.svg} etiqueta={e.etiqueta} i={i} dur={dur} />;
    case 'numero':
      return <EscenaNumero valor={e.valor} decimales={e.decimales} unidad={e.unidad} etiqueta={e.etiqueta} i={i} dur={dur} />;
    case 'comparacion':
      return <EscenaComparacion a={e.a} b={e.b} i={i} dur={dur} />;
    case 'lista':
      return <EscenaLista titulo={e.titulo} items={e.items} i={i} dur={dur} />;
    case 'cierre':
      return <EscenaCierre fuente={p.fuente} evidencia={p.evidencia} tema={tema} />;
  }
};

/* ---------- composiciones ---------- */

export const Dato: React.FC<DatoProps> = (p) => {
  const frame = useCurrentFrame();
  const t = sec(frame);
  const tema = temaDe(p.tema);
  const enCierre = p.escenas.some((e) => e.tipo === 'cierre' && t >= e.inicio);
  return (
    <AbsoluteFill>
      <Fondo tema={tema} />
      <Chispas />
      <Cabecera tema={p.tema} />
      {p.escenas.map((e, i) => {
        const desde = Math.round(e.inicio * FPS);
        const dur = Math.max(1, Math.round((e.fin - e.inicio) * FPS));
        // mientras el gancho es protagonista, la primera escena espera a que el título se encoja
        const retraso = i === 0 ? Math.max(0, Math.round(GANCHO * FPS) - desde) : 0;
        return (
          <Sequence key={i} from={desde + retraso} durationInFrames={Math.max(1, dur - retraso)}>
            <RenderEscena e={e} p={p} i={i} dur={Math.max(1, dur - retraso)} tema={tema} />
          </Sequence>
        );
      })}
      {p.escenas.slice(1).map((e, i) => (
        <Sequence key={`b${i}`} from={Math.max(0, Math.round(e.inicio * FPS) - 5)} durationInFrames={16}>
          <Barrido tema={tema} />
        </Sequence>
      ))}
      {!enCierre ? <Titulo titulo={p.titulo} acento={p.tituloAcento} /> : null}
      {!enCierre ? <Subtitulos palabras={p.palabras} /> : null}
      <Progreso />
      <Audio src={staticFile(p.audio)} />
      {p.musica ? <Audio src={staticFile(p.musica)} volume={0.08} /> : null}
    </AbsoluteFill>
  );
};

export const Portada: React.FC<DatoProps> = (p) => (
  <AbsoluteFill>
    <Fondo tema={temaDe(p.tema)} />
    <Cabecera tema={p.tema} />
    <Sequence from={-60}>
      <Titulo titulo={p.titulo} acento={p.tituloAcento} grande />
    </Sequence>
  </AbsoluteFill>
);

export const ejemplo: DatoProps = {
  id: 'ejemplo',
  tema: 'Cuerpo',
  titulo: 'Tu estómago',
  tituloAcento: 'no se digiere',
  duracion: 5,
  audio: 'actual/voz.wav',
  escenas: [{tipo: 'numero', inicio: 0, fin: 5, valor: 1.5, decimales: 1, unidad: 'pH', etiqueta: 'acidez de tu estómago'}],
  palabras: [],
  fuente: 'Ejemplo',
  evidencia: 'Ejemplo',
};
