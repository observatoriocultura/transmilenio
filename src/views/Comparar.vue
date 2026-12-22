<script setup>
// Comparar estaciones: hasta cinco estaciones en los mismos ejes.
// Con «Día específico» (?dia=AAAA-MM-DD) se ve un día suelto: sus validaciones hora por hora, frente al promedio
// de los mismos días de la semana de ese mes y en la serie diaria del mes.
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import Grafica from '../components/Grafica.vue'
import MarcoTablero from '../components/MarcoTablero.vue'
import Segmentador from '../components/Segmentador.vue'
import { agregarGrupos, cargarExplorador, cargarFechas, cargarPorFecha, diasEntre, diasSeleccion, horasDelDia, totalesPorDia } from '../lib/explorador.js'
import { compacto, decimal, fecha, mesCorto, numero } from '../lib/datos.js'
import { COL, FUENTE, filtrosPanel, hojaDetalle, hojaFiltros, nombreArchivo, periodo, porDia, uno } from '../lib/hojas.js'
import { FRANJAS, TIPOS_DIA, franjaDeHora, useSegmentos } from '../lib/segmentos.js'

const MAXIMO = 5
const { sel, filtros, poner, limpiar, hayFiltros, route } = useSegmentos(['ver', 'dia'])

const datos = shallowRef(null)
const error = ref('')
const fechas = shallowRef(null)
const errorFechas = ref('')
onMounted(async () => {
  cargarFechas()
    .then((r) => (fechas.value = { ...r, set: new Set(r.fechas) }))
    .catch((e) => (errorFechas.value = e.message))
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
const pasaHora = (h) => filtros.value.h.size === 0 || filtros.value.h.has(h)
const suma = (a) => a.reduce((x, y) => x + y, 0)

// ------------------------------------------------------------------ un día suelto
const MESES_LARGOS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
const DIAS_SEMANA = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
const DIAS_PLURAL = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábados', 'domingos', 'festivos']
const DIAS_CORTOS = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom']

const diaPedido = computed(() => (typeof route.query.dia === 'string' ? route.query.dia : ''))
/** El día escogido, solo si tiene datos. */
const dia = computed(() => (fechas.value?.set.has(diaPedido.value) ? diaPedido.value : ''))
const diaSinDatos = computed(() => Boolean(diaPedido.value && fechas.value && !dia.value))
const modoDia = computed(() => Boolean(dia.value && datos.value))

/** Calendario de una fecha ISO: día de la semana (0 lunes), festivo, mes en el cubo. */
function calendario(iso) {
  const d = new Date(`${iso}T00:00:00Z`)
  const sem = (d.getUTCDay() + 6) % 7
  const festivo = datos.value.meta.festivos.includes(iso)
  return { sem, festivo, di: festivo ? 7 : sem, mi: datos.value.meta.meses.indexOf(iso.slice(0, 7)), mes: d.getUTCMonth(), n: d.getUTCDate() }
}
const cal = computed(() => (modoDia.value ? calendario(dia.value) : null))
const fDia = computed(() => (modoDia.value ? diasEntre(fechas.value.desde, dia.value) : -1))
/** «lunes 21 de septiembre» */
const diaCorto = computed(() => cal.value && `${DIAS_SEMANA[cal.value.sem]} ${cal.value.n} de ${MESES_LARGOS[cal.value.mes]}`)
const diaLargo = computed(() => cal.value && `${diaCorto.value} de ${dia.value.slice(0, 4)}${cal.value.festivo ? ' (festivo)' : ''}`)
/** «los lunes de septiembre» o «los festivos de octubre» */
const grupoTipico = computed(() => cal.value && `los ${DIAS_PLURAL[cal.value.di]} de ${MESES_LARGOS[cal.value.mes]}`)
/** «el único lunes de septiembre» */
const unicoTipico = computed(() => cal.value && `el único ${cal.value.di === 7 ? 'festivo' : DIAS_SEMANA[cal.value.di]} de ${MESES_LARGOS[cal.value.mes]}`)
const fechaLegible = (iso) => (/^\d{4}-\d{2}-\d{2}$/.test(iso) && !Number.isNaN(Date.parse(iso)) ? fecha(iso) : iso)

// Archivos por estación: se bajan solo los de las estaciones elegidas, cuando hay un día escogido.
const cubos = shallowRef(new Map())
const cargandoDia = ref(false)
const errorDia = ref('')
async function bajarDia() {
  if (!modoDia.value) return
  const faltan = elegidas.value.filter((e) => !cubos.value.has(e.i))
  if (!faltan.length) return
  cargandoDia.value = true
  errorDia.value = ''
  try {
    const listos = await Promise.all(faltan.map((e) => cargarPorFecha(e.i).then((c) => [e.i, c])))
    const m = new Map(cubos.value)
    listos.forEach(([i, c]) => m.set(i, c))
    cubos.value = m
  } catch (e) {
    errorDia.value = e.message
  } finally {
    cargandoDia.value = false
  }
}
watch(() => [modoDia.value, datos.value ? [...sel.value.e].join('.') : ''], bajarDia, { immediate: true })
const listoDia = computed(() => modoDia.value && elegidas.value.every((e) => cubos.value.has(e.i)))

const horasDia = computed(() => (listoDia.value ? elegidas.value.map((e) => horasDelDia(cubos.value.get(e.i), fDia.value)) : []))
/** Validaciones de cada estación ese día, en las horas de la franja. */
const totalDia = computed(() => horasDia.value.map((h) => Array.from(h).reduce((a, v, hora) => a + (pasaHora(hora) ? v : 0), 0)))

/** Promedio de los mismos días de la semana del mes (el día escogido incluido), en las horas de la franja. */
const tipico = computed(() => {
  if (!listoDia.value) return null
  const { mi, di } = cal.value
  const n = datos.value.dias[mi]?.[di] ?? 0
  const f = { m: new Set([mi]), d: new Set([di]), h: filtros.value.h, p: new Set() }
  const g = agregarGrupos(datos.value, f, elegidas.value.map((e) => [e.i]))
  return { n, prom: g.map((o) => (n ? o.v / n : 0)) }
})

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
  tooltip: { headerFormat: '', pointFormatter() { return `<b>${this.category}</b><br/>${numero(this.y)} ${modoDia.value ? `validaciones el ${diaCorto.value}` : 'validaciones por día'}` } },
  plotOptions: { series: { borderRadius: 3, borderWidth: 0, pointPadding: 0.12, groupPadding: 0.04, dataLabels: { enabled: true, crop: false, overflow: 'allow', inside: false, formatter() { return compacto(this.y) }, style: { textOutline: 'none', fontWeight: '500', fontSize: '12px' } } } },
  series: [{
    name: 'Validaciones por día',
    data: elegidas.value.map((e, k) => ({ y: modoDia.value ? totalDia.value[k] ?? 0 : nDias.value ? ag.value[k].v / nDias.value : 0, color: colorDe(k) })),
  }],
}))

const opcionesHora = computed(() => {
  const pct = enPorcentaje.value
  const o = lineas(
    [...Array(24).keys()].map((h) => `${h}`),
    (k) => {
      const h = modoDia.value ? horasDia.value[k] ?? new Float64Array(24) : ag.value[k].h
      const div = modoDia.value ? 1 : nDias.value
      const t = suma(h)
      return Array.from(h, (v) => (pct ? (t ? (100 * v) / t : 0) : div ? v / div : 0))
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

const opcionesTipico = computed(() => {
  const t = tipico.value
  return {
    chart: { type: 'column' },
    xAxis: { categories: elegidas.value.map((e) => e.nombre_corto) },
    yAxis: { title: { text: null }, min: 0, labels: { formatter() { return compacto(this.value) } } },
    legend: { enabled: false },
    tooltip: {
      shared: true,
      formatter() {
        const [d, p] = this.points
        const dif = p?.y ? (100 * (d.y - p.y)) / p.y : null
        const signo = dif > 0 ? '+' : ''
        return `<b>${this.x}</b><br/>El ${diaCorto.value}: <b>${numero(d.y)}</b><br/>Promedio de ${grupoTipico.value}: <b>${numero(p?.y)}</b>` +
          (dif == null ? '' : `<br/>Diferencia: <b>${signo}${decimal(dif, 1)} %</b>`)
      },
    },
    plotOptions: { series: { borderRadius: 3, borderWidth: 0, groupPadding: 0.14, pointPadding: 0.04 } },
    series: [
      { name: diaCorto.value, data: elegidas.value.map((e, k) => ({ y: totalDia.value[k] ?? 0, color: colorDe(k) })) },
      { name: `Promedio de ${grupoTipico.value}`, color: color('--promedio'), data: t ? t.prom : [] },
    ],
  }
})

/** Validaciones de cada día del mes escogido; un clic en un punto cambia el día. */
const opcionesDiaADia = computed(() => {
  const { mes } = cal.value
  const ym = dia.value.slice(0, 7)
  const nMes = new Date(Date.UTC(Number(ym.slice(0, 4)), mes + 1, 0)).getUTCDate()
  const f0 = diasEntre(fechas.value.desde, `${ym}-01`)
  const nTotal = diasEntre(fechas.value.desde, fechas.value.hasta) + 1
  const isoDe = (d) => `${ym}-${String(d + 1).padStart(2, '0')}`
  const totales = elegidas.value.map((e) => totalesPorDia(cubos.value.get(e.i), nTotal, filtros.value.h))
  const categorias = Array.from({ length: nMes }, (_, d) => `${DIAS_CORTOS[(new Date(`${isoDe(d)}T00:00:00Z`).getUTCDay() + 6) % 7]} ${d + 1}`)
  const o = lineas(
    categorias,
    (k) => Array.from({ length: nMes }, (_, d) => (fechas.value.set.has(isoDe(d)) ? totales[k][f0 + d] : null)),
    (v, largo) => (largo ? numero(v) : compacto(v)),
  )
  o.xAxis.plotLines = [{ value: cal.value.n - 1, color: color('--texto-2'), width: 1, dashStyle: 'Dash', zIndex: 3 }]
  o.xAxis.labels = { step: 7 }
  o.plotOptions.series.cursor = 'pointer'
  o.plotOptions.series.point = { events: { click() { poner('dia', isoDe(this.index)) } } }
  return o
})

// ------------------------------------------------------------------ datos de la vista para el Excel
const hayDatos = computed(() => elegidas.value.length > 0 && (!diaPedido.value || listoDia.value || diaSinDatos.value))
const COL_PCT = { titulo: '% del día', ancho: 11, formato: 'decimal' }
const horasFiltro = () => [...Array(24).keys()].filter(pasaHora)

function libroPromedios() {
  const d = datos.value
  const f = filtros.value
  const n = nDias.value
  const est = elegidas.value
  const ids = new Set(est.map((e) => e.i))
  const porGrupo = (fila) => est.flatMap((e, k) => fila(e, ag.value[k]))
  return {
    nombre: nombreArchivo('comparar'),
    hojas: [
      hojaFiltros('Comparar estaciones', [
        ['Estaciones que se comparan', est.map((e) => e.nombre_corto).join(', ')],
        ...filtrosPanel(d, sel.value, { estacion: false }),
        periodo(d.meta),
      ], [
        '«Validaciones por día» es el total de validaciones dividido entre los días que entran en los filtros de mes y tipo de día (columna «Días»).',
        '«% del día» es la parte de las validaciones de la estación en las 24 horas que ocurre en esa hora, aunque haya una franja escogida.',
        'Los festivos van con los domingos. La hora 8 va de 8:00 a 8:59.',
        FUENTE,
      ]),
      {
        nombre: 'Por estación',
        columnas: [COL.codigo, COL.estacion, COL.troncal, COL.validaciones, COL.dias, COL.porDia],
        filas: porGrupo((e, g) => [[e.estacion_cod, e.nombre_corto, e.troncal, g.v, n, porDia(g.v, n)]]),
      },
      {
        nombre: 'Por hora',
        columnas: [COL.estacion, COL.hora, COL.franja, COL.validaciones, COL.dias, COL.porDia, COL_PCT],
        filas: porGrupo((e, g) => {
          const t = suma(g.h)
          return horasFiltro().map((h) => [e.nombre_corto, h, franjaDeHora(h).nombre, g.h[h], n, porDia(g.h[h], n), t ? uno((100 * g.h[h]) / t) : null])
        }),
      },
      {
        nombre: 'Por tipo de día',
        columnas: [COL.estacion, COL.tipoDia, COL.validaciones, COL.dias, COL.porDia],
        filas: porGrupo((e, g) =>
          TIPOS_DIA.filter((t) => !sel.value.td.size || sel.value.td.has(t.id)).map((t) => {
            const v = suma(t.dias.map((x) => g.d[x]))
            const k = suma(t.dias.map((x) => diasSeleccion(d, f, { d: x })))
            return [e.nombre_corto, t.nombre, v, k, porDia(v, k)]
          }),
        ),
      },
      {
        nombre: 'Por mes',
        columnas: [COL.estacion, COL.mes, COL.validaciones, COL.dias, COL.porDia],
        filas: porGrupo((e, g) =>
          d.meta.meses.flatMap((m, mi) => {
            const k = diasSeleccion(d, f, { m: mi })
            return !f.m.size || f.m.has(mi) ? [[e.nombre_corto, m, g.m[mi], k, porDia(g.m[mi], k)]] : []
          }),
        ),
      },
      hojaDetalle(d, f, (e) => ids.has(e.i)),
    ],
  }
}

/** Con un día escogido: ese día por estación y por hora, y todos los días de su mes. */
function libroDia() {
  const est = elegidas.value
  const t = tipico.value
  const conPromedio = t && t.n > 1
  const franja = filtrosPanel(datos.value, sel.value, { estacion: false }).find(([k]) => k === 'Franja')
  const ym = dia.value.slice(0, 7)
  const nTotal = diasEntre(fechas.value.desde, fechas.value.hasta) + 1
  const delMes = fechas.value.fechas.filter((x) => x.startsWith(ym))
  return {
    nombre: nombreArchivo(`comparar_dia_${dia.value}`),
    hojas: [
      hojaFiltros('Comparar estaciones, día específico', [
        ['Estaciones que se comparan', est.map((e) => e.nombre_corto).join(', ')],
        ['Día específico', diaLargo.value],
        franja,
      ], [
        'Son las validaciones de ese día, no promedios, y suman todos los perfiles de tarjeta. Los filtros de mes, tipo de día y perfil no aplican.',
        conPromedio
          ? `La hoja «Por estación» compara con el promedio de ${grupoTipico.value} (${t.n} días, este incluido).`
          : `Es ${unicoTipico.value} con datos: no hay promedio con qué compararlo.`,
        '«% del día» es la parte de las validaciones de la estación en las 24 horas que ocurre en esa hora, aunque haya una franja escogida.',
        'La hora 8 va de 8:00 a 8:59.',
        FUENTE,
      ]),
      {
        nombre: 'Por estación',
        columnas: [
          COL.codigo, COL.estacion, COL.troncal, COL.validaciones,
          ...(conPromedio ? [{ titulo: `Promedio de ${grupoTipico.value}`, ancho: 36, formato: 'decimal' }, { titulo: 'Diferencia (%)', ancho: 15, formato: 'decimal' }] : []),
        ],
        filas: est.map((e, k) => {
          const v = totalDia.value[k]
          const p = t?.prom[k]
          return [e.estacion_cod, e.nombre_corto, e.troncal, v, ...(conPromedio ? [uno(p), p ? uno((100 * (v - p)) / p) : null] : [])]
        }),
      },
      {
        nombre: 'Por hora',
        columnas: [COL.estacion, COL.hora, COL.franja, COL.validaciones, COL_PCT],
        filas: est.flatMap((e, k) => {
          const horas = horasDia.value[k]
          const total = suma(horas)
          return horasFiltro().map((h) => [e.nombre_corto, h, franjaDeHora(h).nombre, horas[h], total ? uno((100 * horas[h]) / total) : null])
        }),
      },
      {
        nombre: 'Día a día',
        columnas: [COL.estacion, { titulo: 'Fecha', ancho: 12 }, { titulo: 'Día', ancho: 20 }, COL.validaciones],
        filas: est.flatMap((e) => {
          const totales = totalesPorDia(cubos.value.get(e.i), nTotal, filtros.value.h)
          return delMes.map((x) => {
            const c = calendario(x)
            return [e.nombre_corto, x, `${DIAS_SEMANA[c.sem]}${c.festivo ? ' (festivo)' : ''}`, totales[diasEntre(fechas.value.desde, x)]]
          })
        }),
      },
    ],
  }
}
const libro = () => (modoDia.value ? libroDia() : libroPromedios())

const cinco = () => poner('e', [0, 1, 2, 3, 4])
const cambiarDia = (ev) => poner('dia', ev.target.value)
</script>

<template>
  <div v-if="error" class="estado estado--error" role="alert">No se pudieron cargar los datos: {{ error }}</div>
  <div v-else-if="!datos" class="estado" role="status">Cargando los datos…</div>

  <MarcoTablero v-else titulo="Validaciones en TransMilenio" :hay-filtros="hayFiltros" :libro="libro" :hay-datos="hayDatos" @limpiar="limpiar">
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
      <div class="seg">
        <label class="seg__titulo" for="comparar-dia">Día específico</label>
        <input
          id="comparar-dia"
          type="date"
          class="seg__fecha"
          :min="fechas?.desde"
          :max="fechas?.hasta"
          :value="diaPedido"
          :disabled="!fechas"
          aria-describedby="comparar-dia-nota"
          @change="cambiarDia"
        />
        <p id="comparar-dia-nota" class="seg__nota" :role="diaSinDatos || errorFechas ? 'alert' : undefined">
          <template v-if="errorFechas">No se pudieron cargar las fechas: {{ errorFechas }}</template>
          <template v-else-if="!fechas">Cargando las fechas…</template>
          <template v-else-if="diaSinDatos">No hay datos del {{ fechaLegible(diaPedido) }}. Escoja un día entre el {{ fecha(fechas.desde) }} y el {{ fecha(fechas.hasta) }}.</template>
          <template v-else-if="modoDia">{{ diaLargo }}</template>
          <template v-else>Opcional. Sin día, las cifras son promedios de los días del filtro.</template>
        </p>
        <button v-if="diaPedido" type="button" class="seg__quitar" @click="poner('dia', '')">Quitar el día</button>
      </div>
      <template v-if="!modoDia">
        <Segmentador titulo="Mes" tipo="botones" :columnas="5" :opciones="opMeses" :seleccion="sel.m" @cambiar="(s) => poner('m', s)" />
        <Segmentador titulo="Tipo de día" tipo="botones" :columnas="3" :opciones="opTipos" :seleccion="sel.td" @cambiar="(s) => poner('td', s)" />
      </template>
      <Segmentador titulo="Franja" tipo="botones" :columnas="2" :opciones="opFranjas" :seleccion="sel.fr" @cambiar="(s) => poner('fr', s)" />
      <Segmentador v-if="!modoDia" titulo="Perfil de tarjeta" :opciones="opPerfiles" :seleccion="sel.p" todas="Todos" @cambiar="(s) => poner('p', s)" />
      <p v-else class="seg__nota">Con un día escogido no aplican los filtros de mes, tipo de día ni perfil de tarjeta.</p>
    </template>

    <div v-if="!elegidas.length" class="panel vacio">
      <h2>Escoja las estaciones que quiere comparar</h2>
      <p class="nota">Use «Estaciones que se comparan», en el panel de la izquierda.</p>
      <button type="button" class="boton" @click="cinco">Ver las 5 estaciones con más validaciones</button>
    </div>

    <div v-else-if="modoDia && errorDia" class="panel" role="alert">
      <h2>No se pudieron cargar los datos del {{ diaCorto }}</h2>
      <p class="nota">{{ errorDia }}</p>
      <button type="button" class="boton" @click="bajarDia">Intentar de nuevo</button>
    </div>
    <div v-else-if="modoDia && !listoDia" class="panel estado" role="status" aria-busy="true">Cargando los datos del {{ diaCorto }}…</div>

    <template v-else>
      <ul class="leyenda" aria-label="Estaciones">
        <li v-for="(e, k) in elegidas" :key="e.i"><span class="punto" :style="{ background: colorDe(k) }" aria-hidden="true" />{{ e.nombre_corto }}</li>
      </ul>
      <div class="grilla">
        <section class="panel c-4">
          <h2>{{ modoDia ? `Validaciones el ${diaCorto}` : 'Validaciones por día' }}</h2>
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
        <template v-if="modoDia">
          <section class="panel c-6">
            <h2>Frente a {{ grupoTipico }}</h2>
            <template v-if="tipico && tipico.n > 1">
              <p class="nota">
                Barra de color: el {{ diaCorto }}. Barra gris: promedio de {{ grupoTipico }} ({{ tipico.n }} días, este incluido).
              </p>
              <Grafica :opciones="opcionesTipico" :alto="250" :descripcion="`Validaciones del ${diaCorto} frente al promedio de ${grupoTipico}`" />
            </template>
            <p v-else class="nota">Es {{ unicoTipico }} con datos: no hay con qué compararlo.</p>
          </section>
          <section class="panel c-6">
            <h2>Día a día en {{ MESES_LARGOS[cal.mes] }}</h2>
            <p class="nota">La línea punteada marca el {{ diaCorto }}. Con un clic en un punto se cambia el día.</p>
            <Grafica :opciones="opcionesDiaADia" :alto="250" :descripcion="`Validaciones de cada día de ${MESES_LARGOS[cal.mes]} por estación`" />
          </section>
        </template>
        <template v-else>
        <section class="panel c-6">
          <h2>Por tipo de día</h2>
          <Grafica :opciones="opcionesTipoDia" :alto="250" descripcion="Validaciones por día de cada estación según el tipo de día" />
        </section>
        <section class="panel c-6">
          <h2>Por mes</h2>
          <Grafica :opciones="opcionesMes" :alto="250" descripcion="Validaciones por día de cada estación en cada mes" />
        </section>
        </template>
      </div>
    </template>

    <template #datos>
      <p>
        Fuente: portal de validaciones de TransMilenio (datos abiertos), componente troncal. «Validaciones por día» es el
        total dividido entre los días que entran en los filtros de mes y tipo de día. «% del día» es la parte de las
        validaciones de cada estación que ocurre en cada hora: sirve para comparar la forma del día de estaciones de
        tamaños distintos.
      </p>
      <p>
        Con «Día específico» las cifras no son promedios: son las validaciones de ese día, hora por hora, sumando todos
        los perfiles de tarjeta. La franja sí aplica. «Frente a…» compara el total del día con el promedio de los mismos
        días de la semana de ese mes (los festivos se cuentan aparte), con el día escogido incluido en el promedio.
        Las horas son la hora del reloj en que se validó: «8» va de 8:00 a 8:59.
      </p>
    </template>
  </MarcoTablero>
</template>
