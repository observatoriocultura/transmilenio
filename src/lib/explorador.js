// Datos y motor de filtros cruzados del explorador de validaciones.
//
// Los cubos vienen de scripts/validaciones/exportar_explorador.py con índices enteros:
//   e = estación (fila de estaciones.csv), m = mes (meta.meses), d = día (0 lunes … 6 domingo, 7 festivo),
//   h = hora (0–23), p = perfil (meta.perfiles).
// Todo se agrega en una sola pasada por el cubo: cada gráfica recibe las filas que pasan todos los
// filtros menos el de su propia dimensión, como en Power BI.
import Papa from 'papaparse'

const BASE = `${import.meta.env.BASE_URL}datos/explorador/`
let promesa = null

/** Lee un CSV numérico compacto (encabezado + enteros) a arreglos tipados por columna. */
async function cuboNumerico(ruta, tipos) {
  const r = await fetch(BASE + ruta)
  if (!r.ok) throw new Error(`No se pudo leer ${ruta} (${r.status})`)
  const texto = await r.text()
  const finEnc = texto.indexOf('\n')
  const cols = texto.slice(0, finEnc).trim().split(',')
  let n = 0
  for (let i = finEnc + 1; i < texto.length; i++) if (texto.charCodeAt(i) === 10) n++
  if (texto.charCodeAt(texto.length - 1) !== 10) n++
  // `filas` y no `n`: el cubo de tarjetas tiene una columna llamada n (días con datos).
  const salida = { filas: n }
  cols.forEach((c) => (salida[c] = new (tipos[c] || Uint32Array)(n)))
  const arr = cols.map((c) => salida[c])
  let fila = 0
  let col = 0
  let valor = 0
  for (let i = finEnc + 1; i < texto.length; i++) {
    const c = texto.charCodeAt(i)
    if (c >= 48 && c <= 57) valor = valor * 10 + (c - 48)
    else if (c === 44) {
      arr[col][fila] = valor
      valor = 0
      col++
    } else if (c === 10) {
      arr[col][fila] = valor
      valor = 0
      col = 0
      fila++
    }
  }
  if (col > 0) arr[col][fila] = valor
  return salida
}

const PEQ = { e: Uint16Array, m: Uint8Array, d: Uint8Array, h: Uint8Array, p: Uint8Array, n: Uint16Array }

/** Carga una sola vez todos los datos del explorador. */
export function cargarExplorador() {
  if (!promesa) {
    promesa = Promise.all([
      fetch(BASE + 'meta.json').then((r) => r.json()),
      fetch(BASE + 'estaciones.csv')
        .then((r) => r.text())
        .then((t) => Papa.parse(t, { header: true, skipEmptyLines: true, dynamicTyping: (c) => c !== 'estacion_cod' }).data),
      cuboNumerico('cubo_validaciones.csv', PEQ),
    ]).then(([meta, estaciones, val]) => {
      const dias = Array.from({ length: meta.meses.length }, () => new Array(8).fill(0))
      for (const [m, d, n] of meta.dias) dias[m][d] = n
      const troncales = [...new Set(estaciones.map((e) => e.troncal))].sort((a, b) => a.localeCompare(b, 'es'))
      const tipos = ['Portal', 'Intermedia', 'Intercambio', 'Sencilla', 'Sin dato en la capa'].filter((t) =>
        estaciones.some((e) => e.tipo === t),
      )
      return { meta, estaciones, val, dias, troncales, tipos }
    })
  }
  return promesa
}

let promesaEnc = null
export function cargarEncuesta() {
  if (!promesaEnc) {
    promesaEnc = fetch(BASE + 'encuesta_2025.csv')
      .then((r) => r.text())
      .then((t) => Papa.parse(t, { header: true, skipEmptyLines: true, dynamicTyping: true }).data)
  }
  return promesaEnc
}

// ------------------------------------------------------------------ filtros
// Un filtro vacío (Set sin elementos) no filtra. La URL la maneja segmentos.js.

export function filtrosVacios() {
  return { e: new Set(), troncal: new Set(), tipo: new Set(), m: new Set(), d: new Set(), h: new Set(), p: new Set(), prio: false }
}

/** Qué estaciones pasa cada filtro de estación, como arreglos de 0/1 por índice de estación. */
function pasesEstacion(datos, f) {
  const n = datos.estaciones.length
  const E = new Uint8Array(n)
  const T = new Uint8Array(n)
  const Y = new Uint8Array(n)
  const P = new Uint8Array(n)
  for (const est of datos.estaciones) {
    const i = est.i
    E[i] = f.e.size === 0 || f.e.has(i) ? 1 : 0
    T[i] = f.troncal.size === 0 || f.troncal.has(est.troncal) ? 1 : 0
    Y[i] = f.tipo.size === 0 || f.tipo.has(est.tipo) ? 1 : 0
    P[i] = !f.prio || est.priorizada === 1 ? 1 : 0
  }
  return { E, T, Y, P }
}

const pasa = (set, v) => set.size === 0 || set.has(v)

/** Días con datos en la selección de meses × días (para promedios por día). */
export function diasSeleccion(datos, f, { m = null, d = null } = {}) {
  let n = 0
  datos.dias.forEach((fila, mi) => {
    if (m != null ? mi !== m : !pasa(f.m, mi)) return
    fila.forEach((k, di) => {
      if (d != null ? di !== d : !pasa(f.d, di)) return
      n += k
    })
  })
  return n
}

/**
 * Agrega el cubo de validaciones con filtros cruzados.
 * Devuelve totales (v = validaciones, z = con valor 0) por dimensión; cada dimensión ignora su propio filtro.
 */
export function agregar(datos, f) {
  const { val, estaciones, meta, troncales, tipos } = datos
  const nE = estaciones.length
  const nM = meta.meses.length
  const nP = meta.perfiles.length
  const { E, T, Y, P } = pasesEstacion(datos, f)
  const tIdx = new Uint8Array(nE)
  const yIdx = new Uint8Array(nE)
  for (const est of estaciones) {
    tIdx[est.i] = troncales.indexOf(est.troncal)
    yIdx[est.i] = tipos.indexOf(est.tipo)
  }
  const pm = new Uint8Array(nM).map((_, i) => (pasa(f.m, i) ? 1 : 0))
  const pd = new Uint8Array(8).map((_, i) => (pasa(f.d, i) ? 1 : 0))
  const ph = new Uint8Array(24).map((_, i) => (pasa(f.h, i) ? 1 : 0))
  const pp = new Uint8Array(nP).map((_, i) => (pasa(f.p, i) ? 1 : 0))

  const r = {
    v: 0,
    z: 0,
    e: new Float64Array(nE),
    ez: new Float64Array(nE),
    troncal: new Float64Array(troncales.length),
    tipo: new Float64Array(tipos.length),
    m: new Float64Array(nM),
    d: new Float64Array(8),
    h: new Float64Array(24),
    p: new Float64Array(nP),
    dh: new Float64Array(8 * 24),
  }
  const { e: ce, m: cm, d: cd, h: ch, p: cp, v: cv, z: cz } = val
  for (let i = 0; i < val.filas; i++) {
    const e = ce[i]
    if (!P[e]) continue
    let mask = 0
    if (!E[e]) mask |= 1
    if (!T[e]) mask |= 2
    if (!Y[e]) mask |= 4
    if (!pm[cm[i]]) mask |= 8
    if (!pd[cd[i]]) mask |= 16
    if (!ph[ch[i]]) mask |= 32
    if (!pp[cp[i]]) mask |= 64
    const v = cv[i]
    if (mask === 0) {
      r.v += v
      r.z += cz[i]
      r.e[e] += v
      r.ez[e] += cz[i]
      r.troncal[tIdx[e]] += v
      r.tipo[yIdx[e]] += v
      r.m[cm[i]] += v
      r.d[cd[i]] += v
      r.h[ch[i]] += v
      r.p[cp[i]] += v
      r.dh[cd[i] * 24 + ch[i]] += v
      continue
    }
    switch (mask) {
      case 1:
        r.e[e] += v
        r.ez[e] += cz[i]
        break
      case 2:
        r.troncal[tIdx[e]] += v
        break
      case 4:
        r.tipo[yIdx[e]] += v
        break
      case 8:
        r.m[cm[i]] += v
        break
      case 16:
        r.d[cd[i]] += v
        r.dh[cd[i] * 24 + ch[i]] += v
        break
      case 32:
        r.h[ch[i]] += v
        r.dh[cd[i] * 24 + ch[i]] += v
        break
      case 48:
        r.dh[cd[i] * 24 + ch[i]] += v
        break
      case 64:
        r.p[cp[i]] += v
        break
    }
  }
  return r
}

/**
 * Agrega el cubo por grupos de estaciones: cada grupo es una serie del comparador.
 * `grupos` es un arreglo de listas de índices de estación (una estación no puede estar en dos grupos).
 * Los filtros de estación, troncal, tipo y prioridad no aplican: los grupos dicen qué estaciones entran.
 * Mes, día, hora y perfil sí aplican, y cada uno se ignora en su propia gráfica.
 */
export function agregarGrupos(datos, f, grupos) {
  const { val, estaciones, meta } = datos
  const nM = meta.meses.length
  const nP = meta.perfiles.length
  const g = new Int16Array(estaciones.length).fill(-1)
  grupos.forEach((lista, k) => lista.forEach((i) => (g[i] = k)))
  const pm = new Uint8Array(nM).map((_, i) => (pasa(f.m, i) ? 1 : 0))
  const pd = new Uint8Array(8).map((_, i) => (pasa(f.d, i) ? 1 : 0))
  const ph = new Uint8Array(24).map((_, i) => (pasa(f.h, i) ? 1 : 0))
  const pp = new Uint8Array(nP).map((_, i) => (pasa(f.p, i) ? 1 : 0))
  const r = grupos.map(() => ({
    v: 0,
    z: 0,
    m: new Float64Array(nM),
    d: new Float64Array(8),
    h: new Float64Array(24),
    p: new Float64Array(nP),
  }))
  const { e: ce, m: cm, d: cd, h: ch, p: cp, v: cv, z: cz } = val
  for (let i = 0; i < val.filas; i++) {
    const k = g[ce[i]]
    if (k < 0) continue
    let mask = 0
    if (!pm[cm[i]]) mask |= 1
    if (!pd[cd[i]]) mask |= 2
    if (!ph[ch[i]]) mask |= 4
    if (!pp[cp[i]]) mask |= 8
    const v = cv[i]
    const o = r[k]
    if (mask === 0) {
      o.v += v
      o.z += cz[i]
      o.m[cm[i]] += v
      o.d[cd[i]] += v
      o.h[ch[i]] += v
      o.p[cp[i]] += v
    } else if (mask === 1) o.m[cm[i]] += v
    else if (mask === 2) o.d[cd[i]] += v
    else if (mask === 4) o.h[ch[i]] += v
    else if (mask === 8) o.p[cp[i]] += v
  }
  return r
}

let promesaCtx = null
/** Contexto de validaciones de las 20 estaciones de la encuesta (scripts/validaciones/exportar_contexto_encuesta.py). */
export function cargarContextoEncuesta() {
  if (!promesaCtx) {
    promesaCtx = fetch(BASE + 'encuesta_contexto.json').then((r) => {
      if (!r.ok) throw new Error(`No se pudo leer encuesta_contexto.json (${r.status})`)
      return r.json()
    })
  }
  return promesaCtx
}

// ------------------------------------------------------------------ un día suelto (scripts/validaciones/exportar_por_fecha.py)
// Un archivo por estación con las validaciones de cada fecha y hora (f = días desde `desde`, h, v).
// Se bajan solo los de las estaciones que se comparan.

let promesaFechas = null
/** Rango y fechas con datos: { desde, hasta, fechas: ['2026-07-01', …] }. */
export function cargarFechas() {
  if (!promesaFechas) {
    promesaFechas = fetch(BASE + 'por_fecha/fechas.json').then((r) => {
      if (!r.ok) throw new Error(`No se pudo leer por_fecha/fechas.json (${r.status})`)
      return r.json()
    })
    promesaFechas.catch(() => (promesaFechas = null))
  }
  return promesaFechas
}

const porFecha = new Map()
/** Validaciones de una estación por fecha y hora. */
export function cargarPorFecha(i) {
  if (!porFecha.has(i)) {
    const p = cuboNumerico(`por_fecha/${i}.csv`, { f: Uint16Array, h: Uint8Array })
    p.catch(() => porFecha.delete(i))
    porFecha.set(i, p)
  }
  return porFecha.get(i)
}

/** Días entre dos fechas ISO (AAAA-MM-DD). */
export const diasEntre = (a, b) => Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 864e5)

/** Validaciones por hora (24 valores) de una estación en el día `f`. */
export function horasDelDia(cubo, f) {
  const r = new Float64Array(24)
  for (let i = 0; i < cubo.filas; i++) if (cubo.f[i] === f) r[cubo.h[i]] += cubo.v[i]
  return r
}

/** Validaciones de cada día (índice f) contando solo las horas que pasan el filtro `h` (Set vacío = todas). */
export function totalesPorDia(cubo, nDias, h) {
  const r = new Float64Array(nDias)
  for (let i = 0; i < cubo.filas; i++) if (pasa(h, cubo.h[i]) && cubo.f[i] < nDias) r[cubo.f[i]] += cubo.v[i]
  return r
}
