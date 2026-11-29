// Guía visual de Raro Pero Cierto. Cambiar aquí cambia todos los videos.
export const C = {
  papel: '#F3ECDF',
  papelOscuro: '#E6DCC9',
  tinta: '#1D1A2B',
  amarillo: '#FFC531',
  magenta: '#E5426F',
  turquesa: '#1FA3A0',
  blanco: '#FFFFFF',
};
export const FUENTE = 'Montserrat, sans-serif';

// Cada pilar tiene su propio degradado vibrante: el espectador reconoce el tema
// por el color antes de leer nada. `a` y `b` son los extremos del degradado,
// `brillo` es el color de las manchas de luz que se mueven por detrás.
export type Tema = {a: string; b: string; brillo: string};
export const TEMAS: Record<string, Tema> = {
  CUERPO: {a: '#FF4D6D', b: '#FF9E2C', brillo: '#FFD166'},
  ANIMALES: {a: '#00B894', b: '#0A6FB8', brillo: '#9BE3C4'},
  ESPACIO: {a: '#4B2BFF', b: '#D6246E', brillo: '#8EC5FF'},
  HISTORIA: {a: '#FF7A00', b: '#B5179E', brillo: '#FFC531'},
  CIENCIA: {a: '#00A6FB', b: '#7B2FF7', brillo: '#7CF9E8'},
  MENTE: {a: '#9D4EDD', b: '#FF4D9D', brillo: '#FFB3E6'},
  MITO: {a: '#F72C25', b: '#FFB400', brillo: '#FFF07A'},
};
export const temaDe = (t: string): Tema => TEMAS[t.toUpperCase()] ?? TEMAS.CIENCIA;

// Texto "pegatina": relleno blanco o amarillo con contorno grueso de tinta y
// sombra dura. Se lee sobre cualquier fondo y sin sonido.
export const contorno = (px: number) => ({
  WebkitTextStroke: `${px}px ${C.tinta}`,
  paintOrder: 'stroke fill' as const,
  textShadow: `0 ${Math.round(px * 0.8)}px 0 ${C.tinta}`,
});
