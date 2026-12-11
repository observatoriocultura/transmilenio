<script setup>
// Comparar estaciones: hasta cinco estaciones en los mismos ejes.
import { computed, onMounted, ref, shallowRef } from 'vue'
import Grafica from '../components/Grafica.vue'
import MarcoTablero from '../components/MarcoTablero.vue'
import Segmentador from '../components/Segmentador.vue'
import { agregarGrupos, cargarExplorador, diasSeleccion } from '../lib/explorador.js'
import { compacto, decimal, mesCorto, numero } from '../lib/datos.js'
import { FRANJAS, TIPOS_DIA, useSegmentos } from '../lib/segmentos.js'

const MAXIMO = 5
const { sel, filtros, poner, limpiar, hayFiltros, route } = useSegmentos(['ver'])

const datos = shallowRef(null)
const error = ref('')
onMounted(async () => {
  try {
    datos.value = await cargarExplorador()
  } catch (e) {
    error.value = e.message
  }
})

const opEstaciones = computed(() =>
  datos.value.estaciones
    .map((e) => ({ valor: e.i, etiqueta: e.nombre_corto, detalle: e.troncal }))
    .sort((a, b) => a.etiqueta.localeCompare(b.etiqueta, 'es')),
)
const opMeses = computed(() => datos.value.meta.meses.map((m, i) => ({ valor: i, etiqueta: mesCorto(m).slice(0, 3) })))
const opTipos = TIPOS_DIA.map((t) => ({ valor: t.id, etiqueta: t.nombre }))
const opFranjas = FRANJAS.map((f) => ({ valor: f.id, etiqueta: f.nombre, detalle: f.horario }))
const opPerfiles = computed(() => datos.value.meta.perfiles.map((p, i) => ({ valor: i, etiqueta: p })))

// ------------------------------------------------------------------ series
const css = getComputedStyle(document.documentElement)
const color = (n) => css.getPropertyValue(n).trim()
const elegidas = computed(() => [...sel.value.e].slice(0, MAXIMO).map((i) => datos.value.estaciones[i]))
const colorDe = (k) => color(`--serie-${k + 1}`)
const ag = computed(() => datos.value && agregarGrupos(datos.value, filtros.value, elegidas.value.map((e) => [e.i])))
const nDias = computed(() => datos.value && diasSeleccion(datos.value, filtros.value))
const enPorcentaje = computed(() => route.query.ver === 'pct')

function lineas(categorias, valores, formato) {
  return {
    chart: { type: 'line' },
    xAxis: { categories: categorias },
    yAxis: { title: { text: null }, min: 0, labels: { formatter() { return formato(this.value) } } },
    legend: { enabled: false },
    tooltip: { shared: true, pointFormatter() { return `<span style="color:${this.color}">●</span> ${this.series.name}: <b>${formato(this.y, true)}</b><br/>` } },
    plotOptions: { series: { marker: { radius: 3 }, lineWidth: 2.5 } },
    series: elegidas.value.map((e, k) => ({ name: e.nombre_corto, color: colorDe(k), data: valores(k) })),
  }
}

const opcionesTotal = computed(() => ({
  chart: { type: 'bar' },
  xAxis: { categories: elegidas.value.map((e) => e.nombre_corto), labels: { style: { fontSize: '12px' } } },
  yAxis: { title: { text: null }, min: 0, maxPadding: 0.25, endOnTick: false, labels: { enabled: false }, gridLineWidth: 0 },
  legend: { enabled: false },
  tooltip: { headerFormat: '', pointFormatter() { return `<b>${this.category}</b><br/>${numero(this.y)} validaciones por día` } },
  plotOptions: { series: { borderRadius: 3, borderWidth: 0, pointPadding: 0.12, groupPadding: 0.04, dataLabels: { enabled: true, crop: false, overflow: 'allow', inside: false, formatter() { return compacto(this.y) }, style: { textOutline: 'none', fontWeight: '500', fontSize: '12px' } } } },
  series: [{ name: 'Validaciones por día', data: elegidas.value.map((e, k) => ({ y: nDias.value ? ag.value[k].v / nDias.value : 0, color: colorDe(k) })) }],
}))

const opcionesHora = computed(() => {
  const pct = enPorcentaje.value
  const o = lineas(
    [...Array(24).keys()].map((h) => `${h}`),
    (k) => {
      const h = ag.value[k].h
      const t = h.reduce((a, b) => a + b, 0)
      return Array.from(h, (v) => (pct ? (t ? (100 * v) / t : 0) : nDias.value ? v / nDias.value : 0))
    },
    pct ? (v, largo) => `${decimal(v, largo ? 1 : 0)} %` : (v, largo) => (largo ? numero(v) : compacto(v)),
  )
  o.xAxis.title = { text: 'hora del día', style: { fontSize: '11px' } }
  o.xAxis.plotBands = FRANJAS.filter((f) => f.id !== 'no').map((f, k) => ({
    from: Math.min(...f.horas) - 0.5,
    to: Math.max(...f.horas) + 0.5,
    color: k % 2 ? 'transparent' : 'rgba(0, 0, 0, 0.025)',
    label: { text: f.nombre, y: 14, style: { color: color('--texto-2'), fontSize: '11px' } },
  }))
  o.yAxis.maxPadding = 0.12
  o.tooltip.headerFormat = '<b>{point.key}:00</b><br/>'
  return o
})

const opcionesMes = computed(() => {
  const f = filtros.value
  const meses = datos.value.meta.meses
  const dias = meses.map((_, mi) => diasSeleccion(datos.value, f, { m: mi }))
  return lineas(meses.map(mesCorto), (k) => dias.map((n, mi) => (n ? ag.value[k].m[mi] / n : 0)), (v, largo) => (largo ? numero(v) : compacto(v)))
})

const opcionesTipoDia = computed(() => {
  const f = filtros.value
  const dias = Array.from({ length: 8 }, (_, d) => diasSeleccion(datos.value, f, { d }))
  return {
    chart: { type: 'column' },
    xAxis: { categories: TIPOS_DIA.map((t) => t.nombre) },
    yAxis: { title: { text: null }, min: 0, labels: { formatter() { return compacto(this.value) } } },
    legend: { enabled: false },
    tooltip: { shared: true, pointFormatter() { return `<span style="color:${this.color}">●</span> ${this.series.name}: <b>${numero(this.y)}</b><br/>` } },
    plotOptions: { series: { borderRadius: 3, borderWidth: 0, groupPadding: 0.12, pointPadding: 0.04 } },
    series: elegidas.value.map((e, k) => ({
      name: e.nombre_corto,
      color: colorDe(k),
      data: TIPOS_DIA.map((t) => {
        const n = t.dias.reduce((a, d) => a + dias[d], 0)
        const v = t.dias.reduce((a, d) => a + ag.value[k].d[d], 0)
        return n ? v / n : 0
      }),
    })),
  }
})

const cinco = () => poner('e', [0, 1, 2, 3, 4])
</script>

<template>
  <div v-if="error" class="estado estado--error" role="alert">No se pudieron cargar los datos: {{ error }}</div>
  <div v-else-if="!datos" class="estado" role="status">Cargando los datos…</div>

  <MarcoTablero v-else titulo="Validaciones en TransMilenio" :hay-filtros="hayFiltros" @limpiar="limpiar">
    <template #filtros>
      <Segmentador
        titulo="Estaciones que se comparan"
        :opciones="opEstaciones"
        :seleccion="sel.e"
        :maximo="MAXIMO"
        todas="Escoja hasta 5"
        buscar
        @cambiar="(s) => poner('e', s)"
      />
      <Segmentador titulo="Mes" tipo="botones" :columnas="5" :opciones="opMeses" :seleccion="sel.m" @cambiar="(s) => poner('m', s)" />
      <Segmentador titulo="Tipo de día" tipo="botones" :columnas="3" :opciones="opTipos" :seleccion="sel.td" @cambiar="(s) => poner('td', s)" />
      <Segmentador titulo="Franja" tipo="botones" :columnas="2" :opciones="opFranjas" :seleccion="sel.fr" @cambiar="(s) => poner('fr', s)" />
      <Segmentador titulo="Perfil de tarjeta" :opciones="opPerfiles" :seleccion="sel.p" todas="Todos" @cambiar="(s) => poner('p', s)" />
    </template>

    <div v-if="!elegidas.length" class="panel vacio">
      <h2>Escoja las estaciones que quiere comparar</h2>
      <p class="nota">Use «Estaciones que se comparan», en el panel de la izquierda.</p>
      <button type="button" class="boton" @click="cinco">Ver las 5 estaciones con más validaciones</button>
    </div>

    <template v-else>
      <ul class="leyenda" aria-label="Estaciones">
        <li v-for="(e, k) in elegidas" :key="e.i"><span class="punto" :style="{ background: colorDe(k) }" aria-hidden="true" />{{ e.nombre_corto }}</li>
      </ul>
      <div class="grilla">
        <section class="panel c-4">
          <h2>Validaciones por día</h2>
          <Grafica :opciones="opcionesTotal" :alto="Math.max(220, 50 + 44 * elegidas.length)" descripcion="Validaciones por día de cada estación" />
        </section>
        <section class="panel c-8">
          <div class="panel__cabeza">
            <h2>Por hora</h2>
            <div class="segmentado" role="group" aria-label="Unidad">
              <button type="button" :aria-pressed="!enPorcentaje" @click="poner('ver', '')">Validaciones</button>
              <button type="button" :aria-pressed="enPorcentaje" @click="poner('ver', 'pct')">% del día</button>
            </div>
          </div>
          <Grafica :opciones="opcionesHora" :alto="Math.max(220, 50 + 44 * elegidas.length)" descripcion="Validaciones de cada estación por hora" />
        </section>
        <section class="panel c-6">
          <h2>Por tipo de día</h2>
          <Grafica :opciones="opcionesTipoDia" :alto="250" descripcion="Validaciones por día de cada estación según el tipo de día" />
        </section>
        <section class="panel c-6">
          <h2>Por mes</h2>
          <Grafica :opciones="opcionesMes" :alto="250" descripcion="Validaciones por día de cada estación en cada mes" />
        </section>
      </div>
    </template>

    <template #datos>
      <p>
        Fuente: portal de validaciones de TransMilenio (datos abiertos), componente troncal. «Validaciones por día» es el
        total dividido entre los días que entran en los filtros de mes y tipo de día. «% del día» es la parte de las
        validaciones de cada estación que ocurre en cada hora: sirve para comparar la forma del día de estaciones de
        tamaños distintos.
      </p>
    </template>
  </MarcoTablero>
</template>
