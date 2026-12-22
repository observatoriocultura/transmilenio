<script setup>
// Resumen de validaciones: una cifra y cuatro gráficas que se filtran entre sí y con el panel lateral.
import { computed, onMounted, ref, shallowRef } from 'vue'
import Grafica from '../components/Grafica.vue'
import Mapa from '../components/Mapa.vue'
import MarcoTablero from '../components/MarcoTablero.vue'
import Segmentador from '../components/Segmentador.vue'
import { agregar, cargarExplorador, diasSeleccion } from '../lib/explorador.js'
import { compacto, decimal, fecha, mesCorto, numero } from '../lib/datos.js'
import { COL, FUENTE, filtrosPanel, hojaDetalle, hojaFiltros, nombreArchivo, periodo, porDia as promedio } from '../lib/hojas.js'
import { FRANJAS, TIPOS_DIA, franjaDeHora, useSegmentos } from '../lib/segmentos.js'

const { sel, filtros, poner, alternar, limpiar, hayFiltros, route } = useSegmentos()

const datos = shallowRef(null)
const error = ref('')
onMounted(async () => {
  try {
    datos.value = await cargarExplorador()
  } catch (e) {
    error.value = e.message
  }
})

// ------------------------------------------------------------------ opciones del panel
const opEstaciones = computed(() => {
  const s = sel.value
  return datos.value.estaciones
    .filter((e) => (!s.troncal.size || s.troncal.has(e.troncal)) && (!s.prio || e.priorizada === 1))
    .map((e) => ({ valor: e.i, etiqueta: e.nombre_corto, detalle: e.troncal }))
    .sort((a, b) => a.etiqueta.localeCompare(b.etiqueta, 'es'))
})
const opTroncales = computed(() => datos.value.troncales.map((t) => ({ valor: t, etiqueta: t })))
const opMeses = computed(() => datos.value.meta.meses.map((m, i) => ({ valor: i, etiqueta: mesCorto(m).slice(0, 3) })))
const opTipos = TIPOS_DIA.map((t) => ({ valor: t.id, etiqueta: t.nombre }))
const opFranjas = FRANJAS.map((f) => ({ valor: f.id, etiqueta: f.nombre, detalle: f.horario }))
const opPerfiles = computed(() => datos.value.meta.perfiles.map((p, i) => ({ valor: i, etiqueta: p })))

// ------------------------------------------------------------------ cálculo
const ag = computed(() => datos.value && agregar(datos.value, filtros.value))
const nDias = computed(() => datos.value && diasSeleccion(datos.value, filtros.value))
const porDia = computed(() => (nDias.value ? ag.value.v / nDias.value : 0))
const nEstaciones = computed(() => {
  const f = filtros.value
  return datos.value.estaciones.filter((e) => ag.value.e[e.i] > 0 && (!f.e.size || f.e.has(e.i))).length
})

const css = getComputedStyle(document.documentElement)
const color = (n) => css.getPropertyValue(n).trim()
const activo = (set, v) => !set.size || set.has(v)
const ETIQUETAS = { enabled: true, crop: false, overflow: 'allow', inside: false, formatter() { return compacto(this.y) }, style: { textOutline: 'none', fontWeight: '500', fontSize: '11px', color: '#5f5f5a' } }

// ------------------------------------------------------------------ gráficas
const opcionesMes = computed(() => {
  const f = filtros.value
  const meses = datos.value.meta.meses
  return {
    chart: { type: 'column' },
    xAxis: { categories: meses.map(mesCorto), labels: { style: { fontSize: '12px' } } },
    yAxis: { title: { text: null }, min: 0, labels: { formatter() { return compacto(this.value) } } },
    legend: { enabled: false },
    tooltip: { headerFormat: '', pointFormatter() { return `<b>${this.category}</b><br/>${numero(this.y)} validaciones por día` } },
    plotOptions: { series: { cursor: 'pointer', borderRadius: 4, borderWidth: 0, pointPadding: 0.12, groupPadding: 0.08, dataLabels: ETIQUETAS, point: { events: { click() { alternar('m', this.index) } } } } },
    series: [
      {
        name: 'Validaciones por día',
        data: meses.map((_, mi) => {
          const n = diasSeleccion(datos.value, f, { m: mi })
          return { y: n ? ag.value.m[mi] / n : 0, color: activo(sel.value.m, mi) ? color('--serie-1') : color('--seq-100') }
        }),
      },
    ],
  }
})

const opcionesHora = computed(() => {
  const fr = sel.value.fr
  const bandas = FRANJAS.filter((f) => f.id !== 'no').map((f, k) => ({
    from: Math.min(...f.horas) - 0.5,
    to: Math.max(...f.horas) + 0.5,
    color: k % 2 ? 'transparent' : 'rgba(0, 0, 0, 0.025)',
    label: { text: f.nombre, y: 14, style: { color: color('--texto-2'), fontSize: '11px' } },
  }))
  return {
    chart: { type: 'column' },
    xAxis: { categories: [...Array(24).keys()].map((h) => `${h}`), plotBands: bandas, labels: { style: { fontSize: '11px' } }, title: { text: 'hora del día', style: { fontSize: '11px' } } },
    yAxis: { title: { text: null }, min: 0, maxPadding: 0.12, labels: { formatter() { return compacto(this.value) } } },
    legend: { enabled: false },
    tooltip: {
      headerFormat: '',
      pointFormatter() {
        return `<b>${this.index}:00 a ${this.index}:59</b> · ${franjaDeHora(this.index).nombre}<br/>${numero(this.y)} validaciones por día`
      },
    },
    plotOptions: { series: { cursor: 'pointer', borderRadius: 2, borderWidth: 0, pointPadding: 0.04, groupPadding: 0.02, point: { events: { click() { alternar('fr', franjaDeHora(this.index).id) } } } } },
    series: [
      {
        name: 'Validaciones por día',
        data: [...Array(24).keys()].map((h) => ({
          y: nDias.value ? ag.value.h[h] / nDias.value : 0,
          color: activo(fr, franjaDeHora(h).id) ? color('--serie-1') : color('--seq-100'),
        })),
      },
    ],
  }
})

const top = computed(() => {
  const s = sel.value.e
  const orden = datos.value.estaciones.filter((e) => ag.value.e[e.i] > 0).sort((a, b) => ag.value.e[b.i] - ag.value.e[a.i])
  const lista = orden.slice(0, 10)
  for (const e of orden.slice(10)) if (s.has(e.i)) lista.push(e)
  return lista
})
const opcionesRanking = computed(() => {
  const s = sel.value.e
  return {
    chart: { type: 'bar' },
    xAxis: { categories: top.value.map((e) => e.nombre_corto), labels: { style: { fontSize: '12px' } } },
    yAxis: { title: { text: null }, min: 0, maxPadding: 0.22, endOnTick: false, labels: { enabled: false }, gridLineWidth: 0 },
    legend: { enabled: false },
    tooltip: { headerFormat: '', pointFormatter() { return `<b>${this.category}</b><br/>${numero(this.y)} validaciones por día` } },
    plotOptions: { series: { cursor: 'pointer', borderRadius: 3, borderWidth: 0, pointPadding: 0.1, groupPadding: 0.04, dataLabels: ETIQUETAS, point: { events: { click() { alternar('e', top.value[this.index].i) } } } } },
    series: [
      {
        name: 'Validaciones por día',
        data: top.value.map((e) => ({ y: nDias.value ? ag.value.e[e.i] / nDias.value : 0, color: activo(s, e.i) ? color('--serie-1') : color('--seq-100') })),
      },
    ],
  }
})
const valoresMapa = computed(() => Array.from(ag.value.e, (v) => (nDias.value ? v / nDias.value : 0)))

function descargar() {
  const filas = datos.value.estaciones
    .filter((e) => ag.value.e[e.i] > 0)
    .sort((a, b) => ag.value.e[b.i] - ag.value.e[a.i])
    .map((e) => [e.estacion_cod, `"${e.estacion.replaceAll('"', '""')}"`, e.troncal, e.tipo, e.priorizada, Math.round(nDias.value ? ag.value.e[e.i] / nDias.value : 0)].join(','))
  const filtrosTexto = new URLSearchParams(route.query).toString() || 'sin filtros'
  const texto = `# Validaciones por día por estación (TransMilenio, datos abiertos), ${filtrosTexto}\nestacion_cod,estacion,troncal,tipo,priorizada,validaciones_por_dia\n${filas.join('\n')}\n`
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([texto], { type: 'text/csv;charset=utf-8' }))
  a.download = 'validaciones_por_estacion.csv'
  a.click()
  URL.revokeObjectURL(a.href)
}

/** Datos de la vista para el Excel: solo lo que pasa todos los filtros, también en las gráficas que muestran el resto atenuado. */
function libro() {
  const d = datos.value
  const f = filtros.value
  const s = sel.value
  const n = nDias.value
  const entra = (e) => activo(s.e, e.i) && activo(s.troncal, e.troncal) && (!s.prio || e.priorizada === 1)
  const estaciones = d.estaciones.filter((e) => entra(e) && ag.value.e[e.i] > 0).sort((a, b) => ag.value.e[b.i] - ag.value.e[a.i])
  return {
    nombre: nombreArchivo('resumen'),
    hojas: [
      hojaFiltros('Resumen', [...filtrosPanel(d, s), periodo(d.meta)], [
        '«Validaciones por día» es el total de validaciones dividido entre los días que entran en los filtros de mes y tipo de día (columna «Días»).',
        'Los festivos van con los domingos. La hora 8 va de 8:00 a 8:59.',
        FUENTE,
      ]),
      {
        nombre: 'Por estación',
        columnas: [COL.codigo, COL.estacion, COL.troncal, COL.tipo, COL.priorizada, COL.validaciones, COL.dias, COL.porDia],
        filas: estaciones.map((e) => [e.estacion_cod, e.nombre_corto, e.troncal, e.tipo, e.priorizada === 1 ? 'Sí' : 'No', ag.value.e[e.i], n, promedio(ag.value.e[e.i], n)]),
      },
      {
        nombre: 'Por mes',
        columnas: [COL.mes, COL.validaciones, COL.dias, COL.porDia],
        filas: d.meta.meses.flatMap((m, mi) => {
          const k = diasSeleccion(d, f, { m: mi })
          return activo(f.m, mi) ? [[m, ag.value.m[mi], k, promedio(ag.value.m[mi], k)]] : []
        }),
      },
      {
        nombre: 'Por hora',
        columnas: [COL.hora, COL.franja, COL.validaciones, COL.dias, COL.porDia],
        filas: [...Array(24).keys()].filter((h) => activo(f.h, h)).map((h) => [h, franjaDeHora(h).nombre, ag.value.h[h], n, promedio(ag.value.h[h], n)]),
      },
      hojaDetalle(d, f, entra),
    ],
  }
}
</script>

<template>
  <div v-if="error" class="estado estado--error" role="alert">No se pudieron cargar los datos: {{ error }}</div>
  <div v-else-if="!datos" class="estado" role="status">Cargando los datos…</div>

  <MarcoTablero v-else titulo="Validaciones en TransMilenio" :hay-filtros="hayFiltros" :libro="libro" @limpiar="limpiar">
    <template #filtros>
      <Segmentador titulo="Estación" :opciones="opEstaciones" :seleccion="sel.e" buscar @cambiar="(s) => poner('e', s)" />
      <Segmentador titulo="Troncal" :opciones="opTroncales" :seleccion="sel.troncal" @cambiar="(s) => poner('troncal', s)" />
      <button type="button" class="interruptor" role="switch" :aria-checked="sel.prio" @click="poner('prio', !sel.prio)">
        <span class="interruptor__pista" aria-hidden="true"><span /></span> Solo las 20 priorizadas
      </button>
      <Segmentador titulo="Mes" tipo="botones" :columnas="5" :opciones="opMeses" :seleccion="sel.m" @cambiar="(s) => poner('m', s)" />
      <Segmentador titulo="Tipo de día" tipo="botones" :columnas="3" :opciones="opTipos" :seleccion="sel.td" @cambiar="(s) => poner('td', s)" />
      <Segmentador titulo="Franja" tipo="botones" :columnas="2" :opciones="opFranjas" :seleccion="sel.fr" @cambiar="(s) => poner('fr', s)" />
      <Segmentador titulo="Perfil de tarjeta" :opciones="opPerfiles" :seleccion="sel.p" todas="Todos" @cambiar="(s) => poner('p', s)" />
    </template>

    <div class="cifra-grande panel">
      <div class="cifra-grande__valor">{{ numero(porDia) }}</div>
      <div class="cifra-grande__etiqueta">validaciones por día</div>
      <div class="cifra-grande__contexto">
        {{ nEstaciones }} {{ nEstaciones === 1 ? 'estación' : 'estaciones' }} · {{ nDias }} días entre el
        {{ fecha(datos.meta.desde) }} y el {{ fecha(datos.meta.hasta) }}
      </div>
    </div>

    <div class="grilla">
      <section class="panel c-5">
        <h2>Por mes</h2>
        <Grafica :opciones="opcionesMes" :alto="250" descripcion="Validaciones por día en cada mes" />
      </section>
      <section class="panel c-7">
        <h2>Por hora</h2>
        <Grafica :opciones="opcionesHora" :alto="250" descripcion="Validaciones por día en cada hora, con las franjas marcadas" />
      </section>
      <section class="panel c-5">
        <div class="panel__cabeza">
          <h2>Estaciones con más validaciones</h2>
          <button type="button" class="enlace-boton" @click="descargar">Descargar todas (CSV)</button>
        </div>
        <Grafica :opciones="opcionesRanking" :alto="40 + 30 * top.length" descripcion="Las diez estaciones con más validaciones por día" />
      </section>
      <section class="panel c-7">
        <h2>Mapa de validaciones por estación</h2>
        <Mapa
          :estaciones="datos.estaciones"
          :valores="valoresMapa"
          :seleccion="sel.e"
          :alto="40 + 30 * top.length"
          :formato="(v) => `${numero(v)} validaciones por día`"
          @clic="(i) => alternar('e', i)"
        />
      </section>
    </div>

    <template #datos>
      <p>
        Fuente: <a :href="datos.meta.fuentes.validaciones" rel="noopener">portal de validaciones de TransMilenio</a> (datos
        abiertos), componente troncal. Solo hay conteos agregados por estación, mes, día, hora y perfil; ningún código de
        tarjeta ni saldo.
      </p>
      <p>
        «Validaciones por día» es el total de validaciones dividido entre los días que entran en los filtros de mes y tipo
        de día. Los festivos van con los domingos, caigan el día que caigan. Las franjas salen del perfil de un día hábil: los picos son las horas con
        más del 6 % de las validaciones del día. Se cuentan como estación los puntos con al menos
        {{ datos.meta.minimo_habil }} validaciones en un día hábil promedio; los que no están en la capa de estaciones de
        TransMilenio, como las temporales, no salen en el mapa.
      </p>
      <p>Haga clic en una barra, una hora o una estación del mapa para filtrar; el panel de la izquierda muestra lo que está filtrado.</p>
    </template>
  </MarcoTablero>
</template>
