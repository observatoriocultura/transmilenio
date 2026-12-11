<script setup>
// Encuesta 2025 (ficha 137) en las 20 estaciones priorizadas.
// El cruce con las validaciones se quitó el 2026-12-11 (Daniel: hay que pensarlo mejor).
import { computed, onMounted, ref, shallowRef } from 'vue'
import Grafica from '../components/Grafica.vue'
import MarcoTablero from '../components/MarcoTablero.vue'
import Segmentador from '../components/Segmentador.vue'
import { cargarEncuesta, cargarExplorador } from '../lib/explorador.js'
import { decimal, numero } from '../lib/datos.js'
import { useSegmentos } from '../lib/segmentos.js'

const { sel, poner, alternar, limpiar, route } = useSegmentos(['sexo', 'edad', 'nse'])

const datos = shallowRef(null)
const encuesta = shallowRef(null)
const error = ref('')
onMounted(async () => {
  try {
    const [d, e] = await Promise.all([cargarExplorador(), cargarEncuesta()])
    datos.value = d
    encuesta.value = e
  } catch (e) {
    error.value = e.message
  }
})

// ------------------------------------------------------------------ pregunta e indicador
// Respuestas que cuenta el indicador de cada pregunta de categorías.
const POSITIVAS = {
  p02_confianza_demas: ['Sí'],
  p07_experiencia_viaje: ['Excelente', 'Buena'],
  p08_justifica_evasion: ['De acuerdo'],
  p09_orgullo_tm_medio_transporte: ['Muy orgulloso', 'Orgulloso'],
  p10_orgullo_tm_patrimonio: ['Muy orgulloso', 'Orgulloso'],
  p11_tm_es_cultura_bogota: ['Sí'],
  '12a_colados': ['Le incomoda'],
  '12b_entran_rapido': ['Le incomoda'],
  '12c_danan_infraestructura': ['Le incomoda'],
  '12d_ventas': ['Le incomoda'],
  '12e_elementos_grandes': ['Le incomoda'],
}
const preguntas = computed(() => (datos.value?.meta.encuesta.variables ?? []).filter((v) => v.bloque !== 'Sociodemográficas'))
const bloques = computed(() => {
  const m = new Map()
  for (const v of preguntas.value) {
    if (!m.has(v.bloque)) m.set(v.bloque, [])
    m.get(v.bloque).push(v)
  }
  return [...m.entries()]
})
const opPreguntas = computed(() => preguntas.value.map((v) => ({ valor: v.id, etiqueta: v.etiqueta, grupo: v.bloque })))
const pregunta = computed(() => preguntas.value.find((v) => v.id === route.query.var) ?? preguntas.value.find((v) => v.id === 'p05_confianza_empresa_tm'))
const conjuncion = (siguiente) => (/^[«"]?[oO]/.test(siguiente) || /^[«"]?[hH]o/.test(siguiente) ? 'u' : 'o')
const indicador = computed(() => {
  const v = pregunta.value
  if (v.tipo === 'escala') return { nombre: 'Promedio de 1 a 10', formato: (x) => decimal(x, 1) }
  if (v.tipo === 'binaria') return { nombre: '% que la menciona', formato: (x) => `${decimal(x, 0)} %` }
  const p = POSITIVAS[v.id] ?? v.categorias.slice(0, 1)
  const partes = p.map((c) => `«${c}»`)
  const texto = partes.length === 2 ? `${partes[0]} ${conjuncion(partes[1])} ${partes[1]}` : partes[0]
  return { nombre: `% que responde ${texto}`, formato: (x) => `${decimal(x, 0)} %`, positivas: new Set(p) }
})
const fmt = (x) => (x == null ? '—' : indicador.value.formato(x))

// ------------------------------------------------------------------ filtros de personas
const SOCIO = [
  { q: 'sexo', id: 'd2_sexo', nombre: 'Sexo', tipo: 'botones', columnas: 2 },
  { q: 'edad', id: 'edad', nombre: 'Edad', tipo: 'lista' },
  { q: 'nse', id: 'd3_nivel_socioeconomico', nombre: 'Nivel socioeconómico', tipo: 'lista' },
]
const opcionesSocio = (id) => (datos.value.meta.encuesta.variables.find((v) => v.id === id)?.categorias ?? []).map((c) => ({ valor: c, etiqueta: c }))
const valoresSocio = (q) => new Set(route.query[q] ? String(route.query[q]).split('|') : [])
const hayFiltros = computed(() => ['sexo', 'edad', 'nse', 'e'].some((k) => route.query[k]))

const filas = computed(() => {
  if (!encuesta.value) return []
  const activos = SOCIO.map((s) => ({ ...s, v: valoresSocio(s.q) })).filter((s) => s.v.size)
  return activos.length ? encuesta.value.filter((r) => activos.every((s) => s.v.has(r[s.id]))) : encuesta.value
})

function resumir(lista) {
  const v = pregunta.value
  let n = 0
  let suma = 0
  for (const fila of lista) {
    const x = fila[v.id]
    if (v.tipo === 'escala') {
      if (x === '' || x == null) continue
      n++
      suma += Number(x)
    } else if (v.tipo === 'binaria') {
      n++
      suma += Number(x) === 1 ? 1 : 0
    } else {
      n++
      suma += indicador.value.positivas.has(x) ? 1 : 0
    }
  }
  return { n, valor: n ? (v.tipo === 'escala' ? suma / n : (100 * suma) / n) : null }
}

const estacionesEnc = computed(() => {
  if (!datos.value || !encuesta.value) return []
  return [...new Set(encuesta.value.map((r) => r.e))].map((i) => datos.value.estaciones[i])
})
const porEstacion = computed(() => {
  const grupos = new Map(estacionesEnc.value.map((e) => [e.i, []]))
  for (const f of filas.value) grupos.get(f.e)?.push(f)
  return estacionesEnc.value.map((e) => ({ est: e, ...resumir(grupos.get(e.i)) })).sort((a, b) => (b.valor ?? -1) - (a.valor ?? -1))
})
const total = computed(() => {
  const s = sel.value.e
  return resumir(s.size ? filas.value.filter((f) => s.has(f.e)) : filas.value)
})

// ------------------------------------------------------------------ gráficas
const css = getComputedStyle(document.documentElement)
const color = (n) => css.getPropertyValue(n).trim()
const MINIMO_N = 30
const activo = (i) => !sel.value.e.size || sel.value.e.has(i)

const opcionesEstaciones = computed(() => {
  const filasOrden = porEstacion.value
  const t = total.value.valor
  return {
    chart: { type: 'bar' },
    xAxis: { categories: filasOrden.map((r) => r.est.nombre_corto), labels: { style: { fontSize: '12px' } } },
    yAxis: {
      title: { text: null },
      min: 0,
      max: pregunta.value.tipo === 'escala' ? 10 : 100,
      endOnTick: false,
      labels: { enabled: false },
      gridLineWidth: 0,
      plotLines: t == null ? [] : [{ value: t, color: color('--tm-rojo'), width: 2, zIndex: 3, dashStyle: 'Dash' }],
    },
    legend: { enabled: false },
    tooltip: { headerFormat: '', pointFormatter() { return `<b>${this.category}</b><br/>${fmt(this.y)} · ${numero(this.custom.n)} respuestas` } },
    plotOptions: {
      series: {
        cursor: 'pointer',
        borderRadius: 3,
        borderWidth: 0,
        pointPadding: 0.1,
        groupPadding: 0.04,
        dataLabels: { enabled: true, formatter() { return fmt(this.y) }, backgroundColor: 'rgba(255, 255, 255, 0.9)', padding: 2, zIndex: 6, style: { textOutline: 'none', fontWeight: '500', fontSize: '11px', color: '#5f5f5a' } },
        point: { events: { click() { alternar('e', this.custom.i) } } },
      },
    },
    series: [
      {
        name: indicador.value.nombre,
        data: filasOrden.map((r) => ({
          y: r.valor,
          custom: { i: r.est.i, n: r.n },
          color: activo(r.est.i) ? color('--serie-1') : color('--seq-100'),
          opacity: r.n < MINIMO_N ? 0.5 : 1,
        })),
      },
    ],
  }
})

</script>

<template>
  <div v-if="error" class="estado estado--error" role="alert">No se pudieron cargar los datos: {{ error }}</div>
  <div v-else-if="!encuesta" class="estado" role="status">Cargando los datos…</div>

  <MarcoTablero v-else titulo="Validaciones en TransMilenio" :hay-filtros="hayFiltros" @limpiar="limpiar">
    <template #filtros>
      <Segmentador
        titulo="Pregunta"
        unica
        :opciones="opPreguntas"
        :seleccion="new Set([pregunta.id])"
        @cambiar="(v) => poner('var', [...v][0])"
      />
      <Segmentador
        v-for="s in SOCIO"
        :key="s.q"
        :titulo="s.nombre"
        :tipo="s.tipo"
        :columnas="s.columnas ?? 0"
        :opciones="opcionesSocio(s.id)"
        :seleccion="valoresSocio(s.q)"
        todas="Todas las personas"
        @cambiar="(v) => poner(s.q, [...v].join('|'))"
      />
    </template>

    <p class="aviso">
      Encuesta del {{ datos.meta.encuesta.campo }} en las 20 estaciones priorizadas, sin ponderar.
    </p>

    <div class="cifra-grande panel">
      <div class="cifra-grande__valor">{{ fmt(total.valor) }}</div>
      <div class="cifra-grande__etiqueta">{{ pregunta.etiqueta }} · {{ indicador.nombre.charAt(0).toLowerCase() + indicador.nombre.slice(1) }}</div>
      <div class="cifra-grande__contexto">
        {{ numero(total.n) }} respuestas{{ sel.e.size ? ` en ${sel.e.size} ${sel.e.size === 1 ? 'estación' : 'estaciones'}` : '' }}
      </div>
    </div>

    <div class="grilla">
      <section class="panel c-12">
        <h2>Por estación</h2>
        <p class="nota">La línea roja es el total. Más claras, las estaciones con menos de {{ MINIMO_N }} respuestas.</p>
        <Grafica :opciones="opcionesEstaciones" :alto="70 + 24 * porEstacion.length" :descripcion="`${pregunta.etiqueta} en cada estación`" />
      </section>
    </div>

    <template #datos>
      <p>
        Encuesta: {{ datos.meta.encuesta.fuente }}, {{ numero(datos.meta.encuesta.encuestas) }} encuestas sin ponderar.
        Fechas de campo según la hora de inicio en Kobo. El porcentaje se calcula sobre todas las respuestas, incluidas
        Ns/Nr.
      </p>
    </template>
  </MarcoTablero>
</template>
