// Filtros del tablero de validaciones (panel lateral), guardados en la URL para que el enlace reproduzca la vista.
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

export const TIPOS_DIA = [
  { id: 'h', nombre: 'Día hábil', dias: [0, 1, 2, 3, 4] },
  { id: 's', nombre: 'Sábado', dias: [5] },
  { id: 'f', nombre: 'Domingo o festivo', dias: [6, 7] },
]

// Propuesta del 2026-12-11, por validar con Daniel: con el perfil de un día hábil (julio a noviembre de 2026),
// los picos son las horas con más del 6 % de las validaciones del día.
const rango = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i)
export const FRANJAS = [
  { id: 'am', nombre: 'Pico de la mañana', horario: '5:00 a 8:59', horas: rango(5, 8) },
  { id: 'va', nombre: 'Valle', horario: '9:00 a 15:59', horas: rango(9, 15) },
  { id: 'pm', nombre: 'Pico de la tarde', horario: '16:00 a 18:59', horas: rango(16, 18) },
  { id: 'no', nombre: 'Noche y madrugada', horario: '19:00 a 4:59', horas: [...rango(19, 23), ...rango(0, 4)] },
]
export const franjaDeHora = (h) => FRANJAS.find((f) => f.horas.includes(h))

// Claves de la URL: numéricas (índices) separadas por punto; de texto, por barra vertical.
const NUMERICAS = ['e', 'm', 'p']
const TEXTO = ['troncal', 'td', 'fr']
/** Filtros que viajan entre las páginas del tablero. */
export const COMUNES = [...NUMERICAS, ...TEXTO, 'prio']

function leer(q, k) {
  const v = q[k]
  if (v == null || v === '') return new Set()
  return NUMERICAS.includes(k) ? new Set(String(v).split('.').filter(Boolean).map(Number)) : new Set(String(v).split('|').filter(Boolean))
}

export function useSegmentos(propias = []) {
  const route = useRoute()
  const router = useRouter()

  /** Lo que muestra el panel. */
  const sel = computed(() => {
    const q = route.query
    return Object.fromEntries([...NUMERICAS, ...TEXTO].map((k) => [k, leer(q, k)]).concat([['prio', q.prio === '1']]))
  })

  /** El filtro que entiende el motor (explorador.js): día de la semana y hora salen del tipo de día y la franja. */
  const filtros = computed(() => {
    const s = sel.value
    return {
      e: s.e,
      troncal: s.troncal,
      tipo: new Set(),
      m: s.m,
      d: new Set(TIPOS_DIA.filter((t) => s.td.has(t.id)).flatMap((t) => t.dias)),
      h: new Set(FRANJAS.filter((f) => s.fr.has(f.id)).flatMap((f) => f.horas)),
      p: s.p,
      prio: s.prio,
    }
  })

  /** Cambia un filtro: un Set o arreglo de valores, true/false o un texto; vacío lo quita. */
  function poner(k, valor) {
    const q = { ...route.query }
    if (valor instanceof Set || Array.isArray(valor)) {
      const a = [...valor]
      if (NUMERICAS.includes(k)) a.sort((x, y) => x - y)
      if (a.length) q[k] = a.join(NUMERICAS.includes(k) ? '.' : '|')
      else delete q[k]
    } else if (valor == null || valor === false || valor === '') delete q[k]
    else q[k] = valor === true ? '1' : String(valor)
    router.replace({ query: q })
  }
  function alternar(k, v) {
    const s = new Set(sel.value[k])
    s.has(v) ? s.delete(v) : s.add(v)
    poner(k, s)
  }
  function limpiar() {
    const q = { ...route.query }
    for (const k of [...COMUNES, ...propias]) delete q[k]
    router.replace({ query: q })
  }
  const hayFiltros = computed(() => [...COMUNES, ...propias].some((k) => route.query[k] != null && route.query[k] !== ''))

  return { sel, filtros, poner, alternar, limpiar, hayFiltros, route }
}
