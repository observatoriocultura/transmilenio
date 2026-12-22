<script setup>
// Encuesta 2025 (ficha 137) en las 20 estaciones priorizadas.
// El cruce por estación con las validaciones se quitó el 2026-12-11 para pensarlo mejor. Volvió el 2026-12-14
// como contexto, sin correlaciones: a qué hora se encuestó frente a cuándo se valida, y una tabla por estación.
import { computed, onMounted, ref, shallowRef } from 'vue'
import Grafica from '../components/Grafica.vue'
import MarcoTablero from '../components/MarcoTablero.vue'
import Segmentador from '../components/Segmentador.vue'
import { cargarContextoEncuesta, cargarEncuesta, cargarExplorador } from '../lib/explorador.js'
import { decimal, numero } from '../lib/datos.js'
import { COL, hojaFiltros, nombreArchivo, uno } from '../lib/hojas.js'
import { useSegmentos } from '../lib/segmentos.js'

const { sel, poner, alternar, limpiar, route } = useSegmentos(['sexo', 'edad', 'nse'])

const datos = shallowRef(null)
const encuesta = shallowRef(null)
const contexto = shallowRef(null)
const error = ref('')
onMounted(async () => {
  try {
    const [d, e, c] = await Promise.all([cargarExplorador(), cargarEncuesta(), cargarContextoEncuesta()])
    datos.value = d
    encuesta.value = e
    contexto.value = c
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

// ------------------------------------------------------------------ contexto de validaciones
const HORAS = [...Array(24).keys()]
const enJornada = (h) => contexto.value.jornadas.some((j) => h >= j.desde && h < j.hasta)
const PICO_MANANA = [5, 6, 7, 8]
const suma = (a) => a.reduce((x, y) => x + y, 0)
const ctxDe = (i) => contexto.value.estaciones[String(i)]

// Estaciones que entran en la gráfica de horas: las seleccionadas o las 20.
const horario = computed(() => {
  const ids = sel.value.e.size ? [...sel.value.e] : estacionesEnc.value.map((e) => e.i)
  const val = HORAS.map((h) => suma(ids.map((i) => ctxDe(i)?.val_hora[h] ?? 0)))
  const enc = HORAS.map((h) => suma(ids.map((i) => ctxDe(i)?.enc_hora[h] ?? 0)))
  const tv = suma(val)
  const te = suma(enc)
  return {
    n: ids.length,
    val: val.map((v) => (tv ? (100 * v) / tv : 0)),
    enc: enc.map((v) => (te ? (100 * v) / te : 0)),
    encuestas: te,
    cubre: tv ? (100 * suma(HORAS.filter(enJornada).map((h) => val[h]))) / tv : null,
    picoManana: tv ? (100 * suma(PICO_MANANA.map((h) => val[h]))) / tv : null,
    encPicoManana: suma(PICO_MANANA.map((h) => enc[h])),
  }
})

const opcionesHoras = computed(() => {
  const r = horario.value
  return {
    chart: { type: 'column' },
    xAxis: {
      categories: HORAS.map((h) => `${h}`),
      title: { text: 'hora del día', style: { fontSize: '11px' } },
      labels: { style: { fontSize: '11px' } },
      plotBands: [
        ...contexto.value.jornadas.map((j) => ({
          from: j.desde - 0.5,
          to: j.hasta - 0.5,
          color: 'rgba(248, 192, 38, 0.22)',
          label: { text: j.nombre, y: 14, style: { color: color('--texto-2'), fontSize: '11px' } },
        })),
        { from: 4.5, to: 8.5, color: 'rgba(0, 0, 0, 0.035)', label: { text: 'Pico de la mañana', y: 14, style: { color: color('--texto-2'), fontSize: '11px' } } },
      ],
    },
    yAxis: { title: { text: null }, min: 0, maxPadding: 0.12, labels: { formatter() { return `${this.value} %` } } },
    legend: { enabled: true, align: 'left', verticalAlign: 'top', itemStyle: { fontWeight: '400' } },
    tooltip: {
      shared: true,
      headerFormat: '<b>{point.key}:00 a {point.key}:59</b><br/>',
      pointFormatter() { return `${this.series.name}: ${decimal(this.y, 1)} %<br/>` },
    },
    plotOptions: { column: { borderRadius: 2, borderWidth: 0, pointPadding: 0.04, groupPadding: 0.02 }, line: { marker: { radius: 2.5 } } },
    series: [
      { type: 'column', name: 'Encuestas que empezaron en esa hora', data: r.enc, color: color('--serie-1') },
      { type: 'line', name: 'Validaciones de un día hábil', data: r.val, color: color('--tm-rojo'), lineWidth: 2 },
    ],
  }
})

// Tabla de contexto: una fila por estación, con el indicador de la pregunta elegida.
const tablaCtx = computed(() =>
  porEstacion.value
    .map((r) => {
      const c = ctxDe(r.est.i)
      return {
        i: r.est.i,
        nombre: r.est.nombre_corto,
        valor: r.valor,
        n: r.n,
        val_dia: c?.val_dia,
        pct_pico: c?.pct_pico,
        pct_jornadas: c ? (100 * suma(HORAS.filter(enJornada).map((h) => c.val_hora[h]))) / suma(c.val_hora) : null,
        pct_anonima: c?.pct_anonima,
        pct_subsidio: c?.pct_subsidio,
      }
    })
    .sort((a, b) => (b.val_dia ?? 0) - (a.val_dia ?? 0)),
)
const pct1 = (x) => (x == null || Number.isNaN(x) ? '—' : `${decimal(x, 1)} %`)

/** Datos de la vista para el Excel: la pregunta escogida, con las personas y estaciones que pasan los filtros. */
function libro() {
  const v = pregunta.value
  const h = horario.value
  const enc = datos.value.meta.encuesta
  const estacion = (i) => datos.value.estaciones[i]
  const indicadorCol = { titulo: indicador.value.nombre, ancho: 34, formato: 'decimal' }
  const pctCol = (titulo) => ({ titulo, ancho: 26, formato: 'decimal' })
  return {
    nombre: nombreArchivo('encuesta_2025'),
    hojas: [
      hojaFiltros('Encuesta 2025', [
        ['Pregunta', v.etiqueta],
        ['Indicador', indicador.value.nombre],
        ['Estación', sel.value.e.size ? [...sel.value.e].map((i) => estacion(i).nombre_corto).join(', ') : 'Las 20 priorizadas'],
        ...SOCIO.map((s) => [s.nombre, [...valoresSocio(s.q)].join(', ') || 'Todas las personas']),
        ['Fechas de campo', enc.campo],
        ['Total del indicador', uno(total.value.valor)],
        ['Respuestas', total.value.n],
      ], [
        `Encuesta: ${enc.fuente}, sin ponderar. Con menos de ${MINIMO_N} respuestas, la cifra de una estación es poco estable.`,
        `Validaciones: datos abiertos de TransMilenio, ${contexto.value.periodo_validaciones}. Perfiles de tarjeta: ${contexto.value.periodo_perfil}.`,
        'La hoja «Por hora» no cambia con los filtros de personas, solo con los de estación.',
        'La encuesta no se puede unir persona a persona con las validaciones.',
      ]),
      {
        nombre: 'Por estación',
        columnas: [
          COL.codigo, COL.estacion, COL.troncal, indicadorCol, { titulo: 'Respuestas', ancho: 12, formato: 'entero' },
          { titulo: 'Validaciones en un día hábil (2025)', ancho: 34, formato: 'entero' },
          pctCol('% en hora pico'), pctCol('% en las horas de la encuesta'), pctCol('% tarjetas anónimas (2026)'), pctCol('% tarjetas con subsidio (2026)'),
        ],
        filas: tablaCtx.value
          .filter((f) => activo(f.i))
          .map((f) => [estacion(f.i).estacion_cod, f.nombre, estacion(f.i).troncal, uno(f.valor), f.n, f.val_dia, uno(f.pct_pico), uno(f.pct_jornadas), uno(f.pct_anonima), uno(f.pct_subsidio)]),
      },
      {
        nombre: 'Por hora',
        columnas: [COL.hora, pctCol('% de las encuestas'), pctCol('% de las validaciones')],
        filas: HORAS.map((x) => [x, uno(h.enc[x]), uno(h.val[x])]),
      },
      {
        nombre: 'Respuestas',
        columnas: [COL.codigo, COL.estacion, ...SOCIO.map((s) => ({ titulo: s.nombre, ancho: 24 })), { titulo: v.etiqueta, ancho: 50 }],
        filas: filas.value.filter((f) => activo(f.e)).map((f) => [estacion(f.e).estacion_cod, estacion(f.e).nombre_corto, ...SOCIO.map((s) => f[s.id]), f[v.id]]),
      },
    ],
  }
}
</script>

<template>
  <div v-if="error" class="estado estado--error" role="alert">No se pudieron cargar los datos: {{ error }}</div>
  <div v-else-if="!encuesta || !contexto" class="estado" role="status">Cargando los datos…</div>

  <MarcoTablero v-else titulo="Validaciones en TransMilenio" :hay-filtros="hayFiltros" :libro="libro" @limpiar="limpiar">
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

      <section class="panel c-12">
        <h2>¿A qué hora se encuestó?</h2>
        <p class="destacado">
          Las jornadas de la encuesta cubren las horas en que pasa el <b>{{ pct1(horario.cubre) }}</b> de las validaciones
          de un día hábil{{ sel.e.size ? ` en ${sel.e.size === 1 ? 'la estación elegida' : 'las estaciones elegidas'}` : ' en las 20 estaciones' }}.
          En el pico de la mañana (5:00 a 8:59) pasa el <b>{{ pct1(horario.picoManana) }}</b>, y en esa franja {{ horario.encPicoManana === 0 ? 'no empezó ninguna encuesta' : horario.encPicoManana === 1 ? 'empezó 1 encuesta' : `empezaron ${numero(horario.encPicoManana)} encuestas` }}.
        </p>
        <p class="nota">
          Barras: reparto de las {{ numero(horario.encuestas) }} encuestas según su hora de inicio. Línea: reparto de las
          validaciones de un día hábil, {{ contexto.periodo_validaciones.replace('días hábiles de ', '') }}. Cada serie suma
          100 %. Esta gráfica no cambia con los filtros de personas.
        </p>
        <Grafica :opciones="opcionesHoras" :alto="320" descripcion="Reparto por hora de las encuestas y de las validaciones de un día hábil" />
      </section>

      <section class="panel c-12">
        <h2>Contexto de cada estación</h2>
        <p class="nota">
          La encuesta al lado de las validaciones de la estación, para leerla con contexto. Con 20 estaciones y sin
          ponderar no sirve para sacar relaciones. Seleccione una fila para filtrar la página.
        </p>
        <div class="tabla-envoltura">
          <table>
            <thead>
              <tr>
                <th>Estación</th>
                <th class="num">{{ indicador.nombre }}</th>
                <th class="num">Encuestas</th>
                <th class="num">Validaciones en un día hábil (2025)</th>
                <th class="num">En hora pico</th>
                <th class="num">En las horas de la encuesta</th>
                <th class="num">Tarjetas anónimas (2026)</th>
                <th class="num">Tarjetas con subsidio (2026)</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="f in tablaCtx"
                :key="f.i"
                :class="{ activa: sel.e.has(f.i) }"
                tabindex="0"
                @click="alternar('e', f.i)"
                @keydown.enter="alternar('e', f.i)"
              >
                <td>{{ f.nombre }}</td>
                <td class="num">{{ fmt(f.valor) }}</td>
                <td class="num">{{ numero(f.n) }}</td>
                <td class="num">{{ f.val_dia == null ? '—' : numero(f.val_dia) }}</td>
                <td class="num">{{ pct1(f.pct_pico) }}</td>
                <td class="num">{{ pct1(f.pct_jornadas) }}</td>
                <td class="num">{{ pct1(f.pct_anonima) }}</td>
                <td class="num">{{ pct1(f.pct_subsidio) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>

    <template #datos>
      <p>
        Encuesta: {{ datos.meta.encuesta.fuente }}, {{ numero(datos.meta.encuesta.encuestas) }} encuestas sin ponderar.
        Fechas de campo según la hora de inicio en Kobo. El porcentaje se calcula sobre todas las respuestas, incluidas
        Ns/Nr.
      </p>
      <p>
        Validaciones: resúmenes mensuales del portal de validaciones de TransMilenio (datos abiertos), {{ contexto.periodo_validaciones }},
        sumando todos los accesos de la estación. Hora pico: 5:00 a 8:59 y 16:00 a 18:59. Horas de la encuesta: 9:00 a 11:59 y
        14:00 a 16:59, según la hora de inicio en Kobo ({{ numero(contexto.encuestas_con_hora) }} encuestas con hora). Tarjetas
        anónimas y con subsidio (Apoyo Ciudadano, Adulto Mayor y Discapacidad): {{ contexto.periodo_perfil }}, porque los
        resúmenes mensuales no traen el perfil. Ninguna fuente mide evasión, y la encuesta no se puede unir persona a persona
        con las validaciones.
      </p>
    </template>
  </MarcoTablero>
</template>

<style scoped>
.destacado { font-size: 0.95rem; max-width: 95ch; margin: 0 0 0.5rem; }
th { white-space: normal; vertical-align: bottom; }
</style>
