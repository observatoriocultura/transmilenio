import Papa from 'papaparse'

const BASE = `${import.meta.env.BASE_URL}datos/`
const cache = new Map()

async function bajar(ruta) {
  const r = await fetch(BASE + ruta)
  if (!r.ok) throw new Error(`No se pudo leer ${ruta} (${r.status})`)
  return r
}

/** Lee un CSV de public/datos/ y lo devuelve como arreglo de objetos (con tipos). */
export function csv(ruta) {
  if (!cache.has(ruta)) {
    cache.set(
      ruta,
      bajar(ruta)
        .then((r) => r.text())
        .then((texto) => Papa.parse(texto, { header: true, dynamicTyping: (c) => c !== 'estacion_cod', skipEmptyLines: true }).data),
    )
  }
  return cache.get(ruta)
}

export function json(ruta) {
  if (!cache.has(ruta)) cache.set(ruta, bajar(ruta).then((r) => r.json()))
  return cache.get(ruta)
}

const fmt = new Intl.NumberFormat('es-CO')
export const numero = (n) => (n == null || Number.isNaN(n) ? '—' : fmt.format(Math.round(n)))
export const decimal = (n, d = 1) =>
  n == null ? '—' : n.toLocaleString('es-CO', { minimumFractionDigits: d, maximumFractionDigits: d })

const fmtFecha = new Intl.DateTimeFormat('es-CO', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })
export const fecha = (iso) => fmtFecha.format(new Date(`${iso}T00:00:00Z`))
