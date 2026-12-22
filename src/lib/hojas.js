// Piezas comunes de las hojas de Excel que descarga cada página del tablero (el libro lo arma excel.js).
import { diasSeleccion } from './explorador.js'
import { fecha } from './datos.js'
import { FRANJAS, TIPOS_DIA, franjaDeHora } from './segmentos.js'

const redondo = (x) => Math.round(x * 10) / 10
export const porDia = (v, n) => (n ? redondo(v / n) : null)
export const uno = (x) => (x == null || Number.isNaN(x) ? null : redondo(x))

export const COL = {
  codigo: { titulo: 'Código', ancho: 9 },
  estacion: { titulo: 'Estación', ancho: 34 },
  troncal: { titulo: 'Troncal', ancho: 18 },
  tipo: { titulo: 'Tipo de estación', ancho: 20 },
  priorizada: { titulo: 'Priorizada', ancho: 11 },
  mes: { titulo: 'Mes', ancho: 10 },
  tipoDia: { titulo: 'Tipo de día', ancho: 20 },
  franja: { titulo: 'Franja', ancho: 20 },
  hora: { titulo: 'Hora', ancho: 7 },
  perfil: { titulo: 'Perfil de tarjeta', ancho: 28 },
  validaciones: { titulo: 'Validaciones', ancho: 15, formato: 'entero' },
  dias: { titulo: 'Días', ancho: 7 },
  porDia: { titulo: 'Validaciones por día', ancho: 20, formato: 'decimal' },
}

const lista = (valores, todos) => (valores.length ? valores.join(', ') : todos)

/** Los filtros del panel de validaciones, como pares [filtro, valor]. */
export function filtrosPanel(datos, sel, { estacion = true } = {}) {
  const { meta, estaciones } = datos
  const pares = [
    ['Mes', lista([...sel.m].map((i) => meta.meses[i]), 'Todos')],
    ['Tipo de día', lista(TIPOS_DIA.filter((t) => sel.td.has(t.id)).map((t) => t.nombre), 'Todos')],
    ['Franja', lista(FRANJAS.filter((f) => sel.fr.has(f.id)).map((f) => `${f.nombre} (${f.horario})`), 'Todas')],
    ['Perfil de tarjeta', lista([...sel.p].map((i) => meta.perfiles[i]), 'Todos')],
  ]
  if (!estacion) return pares
  return [
    ['Estación', lista([...sel.e].map((i) => estaciones[i].nombre_corto), 'Todas')],
    ['Troncal', lista([...sel.troncal], 'Todas')],
    ['Solo las 20 priorizadas', sel.prio ? 'Sí' : 'No'],
    ...pares,
  ]
}

/** Primera hoja del libro: qué página es, con qué filtros se bajó y cómo se leen las cifras. */
export function hojaFiltros(pagina, pares, notas) {
  return {
    nombre: 'Filtros',
    columnas: [{ titulo: 'Campo', ancho: 26 }, { titulo: 'Valor', ancho: 110 }],
    filas: [
      ['Página', `Validaciones en TransMilenio: ${pagina}`],
      ...pares,
      ...notas.map((n) => ['Nota', n]),
      ['Enlace a esta vista', window.location.href],
      ['Descargado el', fecha(hoy())],
    ],
  }
}

/** Fecha local en ISO (AAAA-MM-DD). */
function hoy() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
export const nombreArchivo = (pagina) => `validaciones_${pagina}_${hoy()}.xlsx`

export const periodo = (meta) => ['Periodo de los datos', `${fecha(meta.desde)} a ${fecha(meta.hasta)}`]
export const FUENTE = 'Fuente: portal de validaciones de TransMilenio (datos abiertos), componente troncal. Solo conteos agregados.'

/**
 * Detalle filtrado: una fila por estación, mes, tipo de día, hora y perfil con validaciones.
 * `entra(estación)` dice qué estaciones van; mes, día, hora y perfil salen de los filtros `f`.
 */
export function hojaDetalle(datos, f, entra) {
  const { val, estaciones, meta } = datos
  const nP = meta.perfiles.length
  const nT = TIPOS_DIA.length
  const nM = meta.meses.length
  const pasa = (set, v) => set.size === 0 || set.has(v)
  const tipoDe = Array.from({ length: 8 }, (_, d) => TIPOS_DIA.findIndex((t) => t.dias.includes(d)))
  const van = estaciones.map((e) => entra(e))
  const pos = (e, m, t, h, p) => (((e * nM + m) * nT + t) * 24 + h) * nP + p
  const suma = new Float64Array(estaciones.length * nM * nT * 24 * nP)
  for (let i = 0; i < val.filas; i++) {
    const e = val.e[i]
    if (!van[e] || !pasa(f.m, val.m[i]) || !pasa(f.d, val.d[i]) || !pasa(f.h, val.h[i]) || !pasa(f.p, val.p[i])) continue
    suma[pos(e, val.m[i], tipoDe[val.d[i]], val.h[i], val.p[i])] += val.v[i]
  }
  const filas = []
  for (const est of estaciones) {
    if (!van[est.i]) continue
    for (let m = 0; m < nM; m++) {
      for (let t = 0; t < nT; t++) {
        const dias = TIPOS_DIA[t].dias.reduce((a, d) => a + diasSeleccion(datos, f, { m, d }), 0)
        for (let h = 0; h < 24; h++) {
          for (let p = 0; p < nP; p++) {
            const v = suma[pos(est.i, m, t, h, p)]
            if (v) filas.push([est.estacion_cod, est.nombre_corto, est.troncal, meta.meses[m], TIPOS_DIA[t].nombre, franjaDeHora(h).nombre, h, meta.perfiles[p], v, dias, porDia(v, dias)])
          }
        }
      }
    }
  }
  return {
    nombre: 'Detalle',
    columnas: [COL.codigo, COL.estacion, COL.troncal, COL.mes, COL.tipoDia, COL.franja, COL.hora, COL.perfil, COL.validaciones, COL.dias, COL.porDia],
    filas,
  }
}
