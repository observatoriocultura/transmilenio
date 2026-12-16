<script setup>
// Tablero exploratorio de escucha social (actividad 4.3). Datos agregados por
// redes/exportar_tablero.py: solo conteos, sin usuarios ni textos de particulares.
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import CampoMensajes from '../components/CampoMensajes.vue'
import Grafica from '../components/Grafica.vue'
import LogoRed from '../components/LogoRed.vue'
import { decimal, fecha, json, numero } from '../lib/datos.js'
import { ARGUMENTO } from '../lib/argumentos.js'
import { rotuloRed } from '../lib/redes.js'

// Paletas validadas con el validador de dataviz (2026-12-11), colores de TransMilenio.
const C = { azul: '#00608e', rojo: '#df2b36', amarillo: '#d99a00', aqua: '#2a9d8f', violeta: '#7a4fd0', gris: '#b9b9b3', vino: '#8f1d24' }
const COLOR_RED = { X: C.azul, Instagram: C.rojo, TikTok: C.amarillo }
const REDES = ['X', 'Instagram', 'TikTok']
const SENT = [
  { id: 'negativo', nombre: 'Negativo', color: C.rojo },
  { id: 'neutro', nombre: 'Neutro', color: C.gris },
  { id: 'positivo', nombre: 'Positivo', color: C.azul },
]
const POSTURAS = [
  { id: 'rechaza', nombre: 'Rechaza colarse', color: C.azul },
  { id: 'pide_control', nombre: 'Pide control o sanción', color: C.rojo },
  { id: 'justifica', nombre: 'Lo justifica', color: C.amarillo },
  { id: 'burla', nombre: 'Se burla', color: C.violeta },
  { id: 'narra_informa', nombre: 'Lo narra o informa', color: C.aqua },
]
const NOMBRE_POSTURA = Object.fromEntries(POSTURAS.map((p) => [p.id, p.nombre]))
// Emociones agrupadas para las gráficas: miedo y tristeza son pocas y van juntas.
// Orden validado con el validador de dataviz (2026-12-11).
const EMO_GRUPOS = [
  { id: 'ira', ids: ['ira'], nombre: 'Ira', color: C.rojo },
  { id: 'frustracion', ids: ['frustracion'], nombre: 'Frustración', color: C.amarillo },
  { id: 'miedo_tristeza', ids: ['miedo', 'tristeza'], nombre: 'Miedo o tristeza', color: C.azul },
  { id: 'humor', ids: ['humor'], nombre: 'Humor', color: C.violeta },
  { id: 'alegria_orgullo', ids: ['alegria_orgullo'], nombre: 'Alegría u orgullo', color: C.aqua },
  { id: 'ninguna', ids: ['ninguna'], nombre: 'Sin emoción clara', color: C.gris },
]
const EMOCIONES = { ira: 'Ira', frustracion: 'Frustración', miedo: 'Miedo', tristeza: 'Tristeza', alegria_orgullo: 'Alegría u orgullo', humor: 'Humor', ninguna: 'Ninguna' }
// Los cinco temas con color; el resto va en gris como «Otros temas».
const TEMAS_COLOR = [
  { id: 'evasion', color: C.rojo },
  { id: 'seguridad', color: C.azul },
  { id: 'convivencia', color: C.amarillo },
  { id: 'servicio_operacion', color: C.aqua },
  { id: 'gestion_politica', color: C.violeta },
]
const PESTANAS = [
  { id: 'tiempo', nombre: 'Línea de tiempo' },
  { id: 'voces', nombre: 'Lo que dice y lo que le dicen' },
  { id: 'colarse', nombre: 'Colarse' },
  { id: 'ficha', nombre: 'Ficha técnica' },
]

const route = useRoute()
const router = useRouter()
const cargando = ref(true)
const error = ref('')
const D = ref(null)

onMounted(async () => {
  try {
    D.value = await json('redes/redes.json')
  } catch (e) {
    error.value = e.message
  } finally {
    cargando.value = false
  }
})

const pestana = computed({
  get: () => (PESTANAS.some((p) => p.id === route.query.vista) ? route.query.vista : 'tiempo'),
  set: (v) => router.replace({ query: { ...route.query, vista: v } }),
})
const red = computed({
  get: () => (REDES.includes(route.query.red) ? route.query.red : 'todas'),
  set: (v) => router.replace({ query: { ...route.query, red: v === 'todas' ? undefined : v } }),
})
const hitoSel = ref('cuchillo')

function teclaPestana(e, i) {
  const n = PESTANAS.length
  const j = e.key === 'ArrowRight' ? (i + 1) % n : e.key === 'ArrowLeft' ? (i + n - 1) % n : null
  if (j == null) return
  pestana.value = PESTANAS[j].id
  document.getElementById(`tab-${PESTANAS[j].id}`)?.focus()
}

// ------------------------------------------------------------------ utilidades
const meta = computed(() => D.value?.meta)
const temaNombre = (t) => meta.value?.temas[t] ?? t
const corta = (iso) => fecha(iso).replace(' de 2026', '').replace('noviembre', 'nov').replace('diciembre', 'dic')
const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0)
const ts = (iso) => Date.parse(`${iso}T00:00:00Z`)
const enRed = (r) => red.value === 'todas' || r.red === red.value
const suma = (filas) => filas.reduce((s, r) => s + r.n, 0)

const dias = computed(() => {
  if (!meta.value) return []
  const out = []
  for (let t = ts(meta.value.desde); t <= ts(meta.value.hasta); t += 864e5) out.push(new Date(t).toISOString().slice(0, 10))
  return out
})
const diario = computed(() => (D.value?.diario ?? []).filter(enRed))
const leDicen = computed(() => diario.value.filter((r) => r.voz === 'le_dicen'))
const relevantes = computed(() => leDicen.value.filter((r) => r.tema !== 'no_relevante'))
const colarse = computed(() => (D.value?.colarse ?? []).filter(enRed))
const hitos = computed(() => (D.value?.hitos ?? []).filter((h) => red.value === 'todas' || h.redes.includes(red.value)))
const hito = computed(() => hitos.value.find((h) => h.id === hitoSel.value) ?? hitos.value.at(-1))
const numHito = (id) => (D.value?.hitos ?? []).findIndex((h) => h.id === id) + 1

const porDia = (filas) => {
  const m = new Map()
  for (const r of filas) m.set(r.dia, (m.get(r.dia) ?? 0) + r.n)
  return m
}
const totalDia = computed(() => porDia(leDicen.value))

const bandasSaturadas = computed(() =>
  (meta.value?.saturados ?? []).map((d) => ({
    from: ts(d) - 432e5, to: ts(d) + 432e5, color: 'rgba(25,25,25,0.06)',
    label: { text: 'tope', style: { color: '#5f5f5a', fontSize: '10px' }, y: 12 },
  })),
)

// Marcas de hitos sobre una serie diaria: círculos numerados que se pueden pulsar.
function serieHitos(totales) {
  // Altura en unidades del eje: cada marca va un poco encima de la columna y, si dos
  // hitos caen el mismo día, la segunda va encima de la primera.
  const paso = Math.max(...totales.values(), 1) * 0.075
  return {
    type: 'scatter', name: 'Hitos', color: '#191919', zIndex: 5, showInLegend: false, stickyTracking: false,
    marker: { symbol: 'circle', radius: 11, fillColor: '#191919', lineColor: '#fff', lineWidth: 2 },
    dataLabels: { enabled: true, format: '{point.num}', verticalAlign: 'middle', y: 0, style: { color: '#fff', textOutline: 'none', fontSize: '11px', fontWeight: '700' } },
    cursor: 'pointer',
    tooltip: { pointFormat: '<b>{point.titulo}</b><br/>Pulse para ver el hito' },
    point: { events: { click() { hitoSel.value = this.hid } } },
    data: hitos.value.map((h, i, arr) => {
      const previos = arr.slice(0, i).filter((o) => o.fecha === h.fecha).length
      return { x: ts(h.fecha), y: (totales.get(h.fecha) ?? 0) + paso * (0.9 + previos * 1.2), num: numHito(h.id), titulo: h.titulo, hid: h.id }
    }),
  }
}

// ------------------------------------------------------------------ 1. línea de tiempo
const cifras = computed(() => {
  const n = suma(leDicen.value)
  const rel = suma(relevantes.value)
  const neg = suma(relevantes.value.filter((r) => r.sent === 'negativo'))
  const nov = suma(leDicen.value.filter((r) => r.dia < '2026-12-01'))
  const dic = suma(leDicen.value.filter((r) => r.dia >= '2026-12-01'))
  const nNov = dias.value.filter((d) => d < '2026-12-01').length
  const nDic = dias.value.length - nNov
  return { n, rel, neg, porDiaNov: nov / nNov, porDiaDic: dic / nDic, tm: suma(diario.value.filter((r) => r.voz === 'tm')) }
})

const opcionesTiempo = computed(() => ({
  chart: { type: 'column' },
  xAxis: { type: 'datetime', plotBands: bandasSaturadas.value, crosshair: true },
  yAxis: { title: { text: null }, min: 0, stackLabels: { enabled: false } },
  legend: { align: 'left', verticalAlign: 'top', useHTML: true, labelFormatter() { return rotuloRed(this.name) } },
  tooltip: { shared: true, xDateFormat: '%A %e de %B' },
  plotOptions: { column: { stacking: 'normal', borderWidth: 0, borderRadius: 2, pointPadding: 0.04, groupPadding: 0.04 } },
  series: [
    ...REDES.filter((r) => red.value === 'todas' || r === red.value).map((r) => {
      const m = porDia(leDicen.value.filter((x) => x.red === r))
      return { name: r, color: COLOR_RED[r], data: dias.value.map((d) => [ts(d), m.get(d) ?? 0]) }
    }),
    serieHitos(totalDia.value),
  ],
}))

const opcionesTemasDia = computed(() => {
  const ids = TEMAS_COLOR.map((t) => t.id)
  const series = TEMAS_COLOR.map((t) => {
    const m = porDia(relevantes.value.filter((r) => r.tema === t.id))
    return { name: temaNombre(t.id), color: t.color, data: dias.value.map((d) => [ts(d), m.get(d) ?? 0]) }
  })
  const otros = porDia(relevantes.value.filter((r) => !ids.includes(r.tema)))
  series.push({ name: 'Otros temas', color: C.gris, data: dias.value.map((d) => [ts(d), otros.get(d) ?? 0]) })
  return {
    chart: { type: 'column' },
    xAxis: { type: 'datetime', plotBands: bandasSaturadas.value },
    yAxis: { title: { text: null }, max: 100, labels: { format: '{value} %' } },
    legend: { align: 'left', verticalAlign: 'top' },
    tooltip: { shared: true, xDateFormat: '%A %e de %B', pointFormat: '<span style="color:{series.color}">●</span> {series.name}: <b>{point.percentage:.0f} %</b> ({point.y})<br/>' },
    plotOptions: { column: { stacking: 'percent', borderWidth: 0, pointPadding: 0.04, groupPadding: 0.04 } },
    series,
  }
})

const opcionesEmocionesDia = computed(() => ({
  chart: { type: 'column' },
  xAxis: { type: 'datetime', plotBands: bandasSaturadas.value },
  yAxis: { title: { text: null }, max: 100, labels: { format: '{value} %' } },
  legend: { align: 'left', verticalAlign: 'top' },
  tooltip: { shared: true, xDateFormat: '%A %e de %B', pointFormat: '<span style="color:{series.color}">●</span> {series.name}: <b>{point.percentage:.0f} %</b> ({point.y})<br/>' },
  plotOptions: { column: { stacking: 'percent', borderWidth: 0, pointPadding: 0.04, groupPadding: 0.04 } },
  series: EMO_GRUPOS.map((g) => {
    const m = porDia(relevantes.value.filter((r) => g.ids.includes(r.emo)))
    return { name: g.nombre, color: g.color, data: dias.value.map((d) => [ts(d), m.get(d) ?? 0]) }
  }),
}))

const emo = computed(() => {
  const n = (filas, ids) => suma(filas.filter((r) => ids.includes(r.emo)))
  const nov = relevantes.value.filter((r) => r.dia < '2026-12-01')
  const dic = relevantes.value.filter((r) => r.dia >= '2026-12-01')
  return {
    iraNov: pct(n(nov, ['ira']), suma(nov)), iraDic: pct(n(dic, ['ira']), suma(dic)),
    fruNov: pct(n(nov, ['frustracion']), suma(nov)), fruDic: pct(n(dic, ['frustracion']), suma(dic)),
  }
})

// Mini gráficas del hito seleccionado
const topEmociones = (conteos, k = 4) => {
  const tot = Object.values(conteos).reduce((a, b) => a + b, 0)
  return EMO_GRUPOS.map((g) => ({ ...g, n: g.ids.reduce((s, i) => s + (conteos[i] ?? 0), 0) }))
    .filter((g) => g.n)
    .sort((a, b) => b.n - a.n)
    .slice(0, k)
    .map((g) => ({ ...g, p: pct(g.n, tot) }))
}
const barraSent = (conteos) => {
  const total = SENT.reduce((s, x) => s + (conteos[x.id] ?? 0), 0)
  return SENT.map((x) => ({ ...x, n: conteos[x.id] ?? 0, p: pct(conteos[x.id] ?? 0, total) }))
}
const topTemas = (conteos, k = 4) => {
  const tot = Object.values(conteos).reduce((a, b) => a + b, 0)
  return Object.entries(conteos).slice(0, k).map(([t, n]) => ({ t: temaNombre(t), n, p: pct(n, tot) }))
}

// ------------------------------------------------------------------ 2. voces
const opcionesVoces = computed(() => {
  const tm = diario.value.filter((r) => r.voz === 'tm' && r.tema !== 'no_relevante' && r.tema !== 'otro')
  const le = relevantes.value.filter((r) => r.tema !== 'otro')
  const nTm = suma(tm)
  const nLe = suma(le)
  const temas = Object.keys(meta.value?.temas ?? {}).filter((t) => t !== 'otro')
  const filas = temas
    .map((t) => ({ t, a: pct(suma(tm.filter((r) => r.tema === t)), nTm), b: pct(suma(le.filter((r) => r.tema === t)), nLe) }))
    .filter((f) => f.a || f.b)
    .sort((x, y) => y.b - x.b)
  const tope = Math.ceil((Math.max(...filas.map((f) => Math.max(f.a, f.b))) + 8) / 10) * 10
  return {
    chart: { type: 'bar' },
    xAxis: [{ categories: filas.map((f) => temaNombre(f.t)), reversed: true, labels: { step: 1 } }],
    yAxis: { title: { text: null }, min: -tope, max: tope, labels: { formatter() { return `${Math.abs(this.value)} %` } }, plotLines: [{ value: 0, width: 1, color: '#191919', zIndex: 4 }] },
    legend: { align: 'left', verticalAlign: 'top', reversed: false },
    tooltip: { formatter() { return `<b>${this.key}</b><br/>${this.series.name}: <b>${Math.abs(this.y)} %</b>` } },
    plotOptions: {
      bar: { stacking: undefined, grouping: false, borderWidth: 0, borderRadius: 3, pointPadding: 0.08, groupPadding: 0.06,
        dataLabels: { enabled: true, inside: false, crop: false, overflow: 'allow', formatter() { return this.y ? `${Math.abs(this.y)} %` : '' }, style: { fontWeight: '600', textOutline: 'none', color: '#191919' } } },
    },
    series: [
      { name: `Lo que publica TransMilenio (${numero(nTm)})`, color: C.amarillo, data: filas.map((f) => -f.a) },
      { name: `Lo que le dicen (${numero(nLe)})`, color: C.azul, data: filas.map((f) => f.b) },
    ],
  }
})

const brechas = computed(() => {
  // Mismo denominador que las barras enfrentadas: sin «otro».
  const tm = diario.value.filter((r) => r.voz === 'tm' && r.tema !== 'no_relevante' && r.tema !== 'otro')
  const le = relevantes.value.filter((r) => r.tema !== 'otro')
  const nTm = suma(tm)
  const nLe = suma(le)
  const s = (t) => pct(suma(tm.filter((r) => r.tema === t)), nTm)
  const l = (t) => pct(suma(le.filter((r) => r.tema === t)), nLe)
  return { servTm: s('servicio_operacion'), servLe: l('servicio_operacion'), segTm: s('seguridad') + s('convivencia'), segLe: l('seguridad') + l('convivencia'), evaTm: s('evasion'), evaLe: l('evasion') }
})

const postsTop = computed(() => (D.value?.posts ?? []).filter((p) => p.red !== 'X' && enRed(p)).slice(0, 10))
const opcionesPosts = computed(() => ({
  chart: { type: 'bar' },
  xAxis: { categories: postsTop.value.map((p) => `${corta(p.dia)} · ${p.red}`), reversed: true, labels: { useHTML: true, formatter() { const p = postsTop.value[this.pos]; return p ? rotuloRed(p.red, corta(p.dia)) : this.value } } },
  yAxis: { title: { text: 'Comentarios que reporta la plataforma' }, min: 0 },
  legend: { enabled: false },
  tooltip: { useHTML: true, formatter() { const p = postsTop.value[this.index]; return `<div style="max-width:280px;white-space:normal"><b>${numero(p.comentarios)} comentarios</b><br/>${p.texto}…</div>` } },
  plotOptions: { bar: { borderWidth: 0, borderRadius: 3, dataLabels: { enabled: true, style: { textOutline: 'none', fontWeight: '500' }, formatter() { const p = postsTop.value[this.index]; return p.hito ? `${numero(this.y)} · hito ${numHito(p.hito)}` : numero(this.y) } } } },
  series: [{ name: 'Comentarios', data: postsTop.value.map((p) => ({ y: p.comentarios, color: COLOR_RED[p.red] })) }],
}))

const opcionesSentTema = computed(() => {
  const temas = TEMAS_COLOR.map((t) => t.id).concat(['infraestructura_cuidado', 'informacion_canales', 'tarifa', 'validacion_pago'])
  const filas = temas
    .map((t) => {
      const x = relevantes.value.filter((r) => r.tema === t)
      const n = suma(x)
      return { t, n, v: Object.fromEntries(SENT.map((s) => [s.id, suma(x.filter((r) => r.sent === s.id))])) }
    })
    .filter((f) => f.n >= 10)
    .sort((a, b) => b.v.negativo / b.n - a.v.negativo / a.n)
  return {
    chart: { type: 'bar' },
    xAxis: { categories: filas.map((f) => `${temaNombre(f.t)} (${f.n})`), reversed: true },
    yAxis: { title: { text: null }, max: 100, labels: { format: '{value} %' } },
    legend: { align: 'left', verticalAlign: 'top' },
    tooltip: { pointFormat: '<span style="color:{series.color}">●</span> {series.name}: <b>{point.percentage:.0f} %</b> ({point.y})' },
    plotOptions: { bar: { stacking: 'percent', borderWidth: 1, borderColor: '#fff', pointPadding: 0.06, groupPadding: 0.04 } },
    series: SENT.map((s) => ({ name: s.nombre, color: s.color, data: filas.map((f) => f.v[s.id]) })),
  }
})

// ------------------------------------------------------------------ 3. colarse
const col = computed(() => {
  const n = suma(colarse.value)
  const viol = suma(colarse.value.filter((r) => r.violencia))
  const por = Object.fromEntries(POSTURAS.map((p) => [p.id, suma(colarse.value.filter((r) => r.postura === p.id))]))
  const dic = suma(colarse.value.filter((r) => r.dia >= '2026-12-01'))
  const hitoN = (id) => suma(colarse.value.filter((r) => r.hito === id))
  return { n, viol, por, dic, rel: suma(relevantes.value), cuchillo: hitoN('cuchillo'), polemica: hitoN('polemica') }
})

const opcionesColarseDia = computed(() => {
  const tot = porDia(colarse.value)
  const marcas = serieHitos(tot)
  marcas.data = marcas.data.filter((p) => suma(colarse.value.filter((r) => r.hito === p.hid)) > 0)
  return {
    chart: { type: 'column' },
    xAxis: { type: 'datetime', plotBands: bandasSaturadas.value, crosshair: true },
    yAxis: { title: { text: null }, min: 0 },
    legend: { align: 'left', verticalAlign: 'top' },
    tooltip: { shared: true, xDateFormat: '%A %e de %B' },
    plotOptions: { column: { stacking: 'normal', borderWidth: 0, borderRadius: 2, pointPadding: 0.04, groupPadding: 0.04 } },
    series: [
      ...POSTURAS.map((p) => {
        const m = porDia(colarse.value.filter((r) => r.postura === p.id))
        return { name: p.nombre, color: p.color, data: dias.value.map((d) => [ts(d), m.get(d) ?? 0]) }
      }),
      marcas,
    ],
  }
})

const emociones = computed(() => {
  const ems = Object.keys(EMOCIONES)
  const filas = POSTURAS.map((p) => {
    const x = colarse.value.filter((r) => r.postura === p.id)
    const n = suma(x)
    return { ...p, n, celdas: ems.map((e) => { const k = suma(x.filter((r) => r.emocion === e)); return { e, k, p: pct(k, n) } }) }
  }).filter((f) => f.n)
  return { ems, filas }
})
const fondoCelda = (p) => `color-mix(in srgb, ${C.azul} ${Math.round(p * 0.9)}%, white)`

// De la publicación que abrió la discusión al argumento de la respuesta. Los hitos con pocos
// mensajes van juntos, y los mensajes sin un argumento claro quedan por fuera.
const COLOR_FLUJO = { cuchillo: C.rojo, polemica: C.azul, centro_memoria: C.amarillo }
const opcionesFlujo = computed(() => {
  const filas = colarse.value.filter((r) => ARGUMENTO[r.argumento].familia !== 'sin')
  const m = new Map()
  filas.forEach((r) => {
    const h = COLOR_FLUJO[r.hito] ? r.hito : 'resto'
    const k = `${h}|${r.argumento}`
    m.set(k, (m.get(k) ?? 0) + r.n)
  })
  const titulo = (h) => (h === 'resto' ? 'Todo lo demás' : `${numHito(h)}. ${D.value.hitos.find((x) => x.id === h).titulo}`)
  const hs = [...Object.keys(COLOR_FLUJO), 'resto'].filter((h) => filas.some((r) => (COLOR_FLUJO[r.hito] ? r.hito : 'resto') === h))
  const args = Object.values(ARGUMENTO).map((a) => a.id).filter((a) => filas.some((r) => r.argumento === a))
  return {
    chart: { type: 'sankey', spacing: [8, 4, 8, 4], marginRight: 215 },
    tooltip: { pointFormat: '{point.fromNode.name} → {point.toNode.name}: <b>{point.weight}</b>', nodeFormat: '{point.name}: <b>{point.sum}</b> mensajes', headerFormat: '' },
    plotOptions: { sankey: { nodeWidth: 14, nodePadding: 12, linkOpacity: 0.45, borderRadius: 2, dataLabels: { allowOverlap: true, crop: false, overflow: 'allow', style: { textOutline: 'none', fontSize: '12px', fontWeight: '500', color: '#191919' }, nodeFormat: '{point.name} · {point.sum}', format: '' } } },
    series: [{
      name: 'Mensajes',
      data: hs.flatMap((h) => args.filter((a) => m.get(`${h}|${a}`)).map((a) => ({ from: h, to: a, weight: m.get(`${h}|${a}`), color: COLOR_FLUJO[h] ?? C.gris }))),
      nodes: [
        ...hs.map((h) => ({ id: h, name: titulo(h), color: COLOR_FLUJO[h] ?? C.gris, dataLabels: { align: 'left', x: 18 } })),
        ...args.map((a) => ({ id: a, name: ARGUMENTO[a].nombre, color: '#191919', dataLabels: { align: 'left', x: 18 } })),
      ],
    }],
  }
})

const norma = computed(() => {
  const n = (v) => suma(colarse.value.filter((r) => r.norma_descriptiva === v))
  return { incumple: n('mayoria_incumple'), cumple: n('mayoria_cumple') }
})

// ------------------------------------------------------------------ 4. ficha
const embudo = computed(() => D.value?.embudo ?? [])
const totalEmbudo = computed(() =>
  ['capturado', 'en_ventana', 'analisis', 'relevantes'].reduce((o, k) => ({ ...o, [k]: embudo.value.reduce((s, r) => s + r[k], 0) }), {}),
)
// «5, 7 y 8 de diciembre»
const listaDias = (isos) => {
  const n = isos.map((d) => Number(d.slice(8, 10)))
  return `${n.slice(0, -1).join(', ')} y ${n.at(-1)} de diciembre`
}
const VOZ = { tm: 'Publica TransMilenio', le_dicen: 'Le dicen', otros: 'Otros videos' }
</script>

<template>
  <h1>Qué se dice en redes sobre TransMilenio</h1>
  <p class="entradilla">Escucha social exploratoria</p>
  <p class="aviso aviso--alcance" role="note">
    Este ejercicio resume publicaciones y comentarios públicos de X, Instagram y TikTok, del 10 de noviembre al 8 de
    diciembre de 2026. Muestra lo que se conversa en redes: no representa la opinión de todas las personas usuarias ni la
    posición de las entidades del convenio. Los mensajes de particulares se presentan resumidos y sin identificar a quienes
    los escribieron.
  </p>

  <div v-if="cargando" class="estado" role="status">Cargando los datos…</div>
  <div v-else-if="error" class="estado estado--error" role="alert">No se pudieron cargar los datos: {{ error }}</div>

  <template v-else-if="D">
    <div class="barra">
      <div class="pestanas" role="tablist" aria-label="Vistas del tablero">
        <button
          v-for="(p, i) in PESTANAS" :id="`tab-${p.id}`" :key="p.id" role="tab" class="pestana"
          :aria-selected="pestana === p.id" :tabindex="pestana === p.id ? 0 : -1" :aria-controls="`panel-${p.id}`"
          @click="pestana = p.id" @keydown="teclaPestana($event, i)"
        >{{ p.nombre }}</button>
      </div>
      <label v-if="pestana !== 'ficha'" class="filtro-red">
        <span>Red</span>
        <select v-model="red">
          <option value="todas">Todas</option>
          <option v-for="r in REDES" :key="r" :value="r">{{ r }}</option>
        </select>
      </label>
    </div>

    <!-- ============================================================ 1. LÍNEA DE TIEMPO -->
    <section v-if="pestana === 'tiempo'" id="panel-tiempo" role="tabpanel" aria-labelledby="tab-tiempo">
      <div class="cifras">
        <div class="cifra"><div class="cifra__valor">{{ numero(cifras.n) }}</div><div class="cifra__etiqueta">mensajes dirigidos a TransMilenio o sobre su contenido, en {{ dias.length }} días</div></div>
        <div class="cifra"><div class="cifra__valor">{{ pct(cifras.neg, cifras.rel) }} %</div><div class="cifra__etiqueta">de los que hablan del sistema son negativos hacia él</div></div>
        <div class="cifra cifra--acento">
          <div class="cifra__valor">{{ numero(cifras.porDiaNov) }} → {{ numero(cifras.porDiaDic) }}</div>
          <div class="cifra__etiqueta">mensajes por día en noviembre y en diciembre</div>
        </div>
        <div class="cifra"><div class="cifra__valor">{{ hitos.length }}</div><div class="cifra__etiqueta">hitos que movieron la conversación</div></div>
      </div>

      <div class="tarjeta bloque">
        <h2>Mensajes por día y red, con los hitos</h2>
        <p class="nota">
          Respuestas, menciones y comentarios. Los círculos numerados son los hitos: pulse uno para verlo. Las franjas
          grises marcan los días en que X llegó al tope de la captura ({{ meta.tope_x_menciones_dia }} trinos), así que
          ahí la cifra es un piso.
        </p>
        <Grafica :opciones="opcionesTiempo" :alto="360" descripcion="Columnas apiladas por red con el volumen diario de mensajes y marcas numeradas en las fechas de los hitos." />
      </div>

      <div class="hitos" role="list" aria-label="Hitos">
        <button
          v-for="h in hitos" :key="h.id" role="listitem" class="hito-chip" :class="{ activo: hito?.id === h.id }"
          :aria-pressed="hito?.id === h.id" @click="hitoSel = h.id"
        >
          <span class="hito-chip__num">{{ numHito(h.id) }}</span>
          <span class="hito-chip__txt"><span class="hito-chip__fecha">{{ fecha(h.fecha).replace(' de 2026', '') }}<LogoRed v-for="r in h.redes" :key="r" :red="r" /></span>{{ h.titulo }}</span>
        </button>
      </div>

      <article v-if="hito" class="tarjeta hito" aria-live="polite">
        <div class="hito__cabeza">
          <span class="hito__num">{{ numHito(hito.id) }}</span>
          <div>
            <div class="hito__meta">{{ fecha(hito.fecha) }} · <template v-for="(r, i) in hito.redes" :key="r">{{ i ? ' ' : '' }}<LogoRed :red="r" /></template> · {{ hito.quien }}</div>
            <h2 class="hito__titulo">{{ hito.titulo }}</h2>
          </div>
        </div>
        <blockquote v-if="hito.cita" class="hito__cita">«{{ hito.cita }}»</blockquote>
        <p>{{ hito.resumen }}</p>
        <div class="hito__datos">
          <div>
            <div class="cifra__valor">{{ numero(hito.n) }}</div>
            <div class="cifra__etiqueta">
              respuestas o comentarios capturados<template v-if="hito.comentarios_plataforma">, de {{ numero(hito.comentarios_plataforma) }} que reporta la plataforma</template>
            </div>
          </div>
          <div>
            <div class="mini__titulo">Sentimiento hacia el sistema</div>
            <div class="barra100" role="img" :aria-label="barraSent(hito.sentimiento).map((s) => `${s.nombre} ${s.p} %`).join(', ')">
              <span v-for="s in barraSent(hito.sentimiento)" v-show="s.n" :key="s.id" :style="{ flexGrow: s.n, background: s.color }" :title="`${s.nombre}: ${s.n}`" />
            </div>
            <div class="leyenda-mini">
              <span v-for="s in barraSent(hito.sentimiento)" :key="s.id"><i :style="{ background: s.color }" />{{ s.nombre }} {{ s.p }} %</span>
            </div>
          </div>
          <div>
            <div class="mini__titulo">De qué hablan</div>
            <div v-for="t in topTemas(hito.temas)" :key="t.t" class="mini-barra">
              <span class="mini-barra__nombre">{{ t.t }}</span>
              <span class="mini-barra__pista"><span :style="{ width: `${t.p}%` }" /></span>
              <span class="mini-barra__valor">{{ t.p }} %</span>
            </div>
          </div>
          <div>
            <div class="mini__titulo">Qué emoción expresan</div>
            <div v-for="e in topEmociones(hito.emociones)" :key="e.id" class="mini-barra">
              <span class="mini-barra__nombre">{{ e.nombre }}</span>
              <span class="mini-barra__pista"><span :style="{ width: `${e.p}%`, background: e.color }" /></span>
              <span class="mini-barra__valor">{{ e.p }} %</span>
            </div>
          </div>
          <div v-if="Object.keys(hito.posturas).length">
            <div class="mini__titulo">Postura frente a colarse</div>
            <div v-for="(n, p) in hito.posturas" :key="p" class="mini-barra">
              <span class="mini-barra__nombre">{{ NOMBRE_POSTURA[p] }}</span>
              <span class="mini-barra__pista"><span :style="{ width: `${pct(n, hito.n)}%`, background: POSTURAS.find((x) => x.id === p).color }" /></span>
              <span class="mini-barra__valor">{{ n }}</span>
            </div>
            <p v-if="hito.violencia" class="nota" style="margin-top: 0.4rem"><b>{{ hito.violencia }}</b> piden o celebran violencia contra quien se cuela.</p>
          </div>
        </div>
      </article>

      <div class="tarjeta bloque">
        <h2>De qué se habla cada día</h2>
        <p class="nota">Porcentaje de los mensajes que hablan del sistema, por tema principal. Los cinco temas más frecuentes van en color.</p>
        <Grafica :opciones="opcionesTemasDia" :alto="320" descripcion="Columnas apiladas al 100 % con la participación diaria de cada tema." />
      </div>

      <div class="tarjeta bloque">
        <h2>Qué emoción se expresa cada día</h2>
        <p class="nota">
          Porcentaje de los mensajes que hablan del sistema, según la emoción que expresan. La ira pasa del
          {{ emo.iraNov }} % en noviembre al {{ emo.iraDic }} % en diciembre; la frustración, del {{ emo.fruNov }} % al
          {{ emo.fruDic }} %.
        </p>
        <Grafica :opciones="opcionesEmocionesDia" :alto="320" descripcion="Columnas apiladas al 100 % con la participación diaria de cada emoción." />
      </div>
    </section>

    <!-- ============================================================ 2. VOCES -->
    <section v-else-if="pestana === 'voces'" id="panel-voces" role="tabpanel" aria-labelledby="tab-voces">
      <div class="cifras">
        <div class="cifra"><div class="cifra__valor">{{ brechas.servTm }} % · {{ brechas.servLe }} %</div><div class="cifra__etiqueta">de lo que publica TransMilenio y de lo que le dicen es sobre el servicio y la operación</div></div>
        <div class="cifra cifra--acento"><div class="cifra__valor">{{ brechas.segTm }} % · {{ brechas.segLe }} %</div><div class="cifra__etiqueta">es sobre seguridad o convivencia</div></div>
        <div class="cifra"><div class="cifra__valor">{{ brechas.evaTm }} % · {{ brechas.evaLe }} %</div><div class="cifra__etiqueta">es sobre colarse</div></div>
      </div>

      <div class="tarjeta bloque">
        <h2>Temas de lo que publica TransMilenio y de lo que le dicen</h2>
        <p class="nota">Porcentaje de cada voz por tema principal. A la izquierda, las publicaciones de las cuentas oficiales; a la derecha, respuestas, menciones y comentarios que hablan del sistema.</p>
        <Grafica :opciones="opcionesVoces" :alto="420" descripcion="Barras enfrentadas: participación de cada tema en lo que publica TransMilenio y en lo que le dicen." />
      </div>

      <div class="rejilla rejilla--2 bloque">
        <div class="tarjeta">
          <h2>Publicaciones oficiales con más comentarios</h2>
          <p class="nota">Instagram y TikTok, según el conteo de la plataforma. Pase el cursor para leer el texto.</p>
          <Grafica :opciones="opcionesPosts" :alto="380" descripcion="Barras con los comentarios de las diez publicaciones oficiales más comentadas." />
        </div>
        <div class="tarjeta">
          <h2>Sentimiento hacia el sistema por tema</h2>
          <p class="nota">Lo que le dicen, en temas con al menos 10 mensajes, de más a menos negativo.</p>
          <Grafica :opciones="opcionesSentTema" :alto="380" descripcion="Barras al 100 % con negativo, neutro y positivo por tema." />
        </div>
      </div>
    </section>

    <!-- ============================================================ 3. COLARSE -->
    <section v-else-if="pestana === 'colarse'" id="panel-colarse" role="tabpanel" aria-labelledby="tab-colarse">
      <div class="cifras">
        <div class="cifra"><div class="cifra__valor">{{ numero(col.n) }}</div><div class="cifra__etiqueta">mensajes toman postura frente a colarse ({{ pct(col.n, col.rel) }} % de los que hablan del sistema)</div></div>
        <div class="cifra"><div class="cifra__valor">{{ pct(col.dic, col.n) }} %</div><div class="cifra__etiqueta">son de diciembre</div></div>
        <div class="cifra cifra--acento"><div class="cifra__valor">{{ numero(col.viol) }}</div><div class="cifra__etiqueta">piden o celebran violencia contra quien se cuela ({{ pct(col.viol, col.n) }} %)</div></div>
        <div class="cifra"><div class="cifra__valor">{{ numero(col.por.justifica) }}</div><div class="cifra__etiqueta">lo justifican ({{ pct(col.por.justifica, col.n) }} %)</div></div>
      </div>

      <div class="tarjeta bloque">
        <h2>Qué dice la gente cuando habla de colarse</h2>
        <p class="nota">Cada punto es un mensaje. Cambie la agrupación para ver cómo se reacomodan y haga clic en un grupo para ver qué dicen.</p>
        <CampoMensajes :filas="colarse" :posturas="POSTURAS" :hitos="D.hitos" :fecha="corta" />
      </div>

      <div class="tarjeta bloque">
        <h2>De la publicación al argumento</h2>
        <p class="nota">A la izquierda, la publicación que abrió la discusión; a la derecha, lo que la gente argumentó. No incluye los mensajes sin un argumento claro.</p>
        <Grafica :opciones="opcionesFlujo" :alto="520" descripcion="Flujo de mensajes desde cada publicación hasta el argumento de las respuestas." />
      </div>

      <div class="tarjeta bloque">
        <h2>Postura frente a colarse, día a día</h2>
        <p class="nota">Los círculos son los hitos que generaron conversación sobre colarse.</p>
        <Grafica :opciones="opcionesColarseDia" :alto="320" descripcion="Columnas apiladas por postura con el volumen diario." />
      </div>

      <div class="tarjeta bloque">
        <h2>Emoción según la postura</h2>
        <p class="nota">Porcentaje de los mensajes de cada postura. Más oscuro, más frecuente.</p>
        <div class="tabla-envoltura">
          <table class="calor">
            <thead><tr><th>Postura</th><th v-for="e in emociones.ems" :key="e" class="num">{{ EMOCIONES[e] }}</th></tr></thead>
            <tbody>
              <tr v-for="f in emociones.filas" :key="f.id">
                <th scope="row"><i class="punto" :style="{ background: f.color }" />{{ f.nombre }} <span class="nota">({{ f.n }})</span></th>
                <td v-for="c in f.celdas" :key="c.e" class="num" :style="{ background: fondoCelda(c.p), color: c.p > 55 ? '#fff' : 'inherit' }">{{ c.k ? `${c.p} %` : '' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="nota" style="margin-top: 0.75rem">
          <b>¿Todo el mundo se cuela?</b> Solo {{ norma.incumple + norma.cumple }} de {{ numero(col.n) }} mensajes dicen qué
          hace la mayoría: {{ norma.incumple }} que la mayoría se cuela y {{ norma.cumple }} que la mayoría paga. La
          conversación juzga a quien se cuela, pero casi nunca describe la norma.
        </p>
      </div>
    </section>

    <!-- ============================================================ 4. FICHA -->
    <section v-else id="panel-ficha" role="tabpanel" aria-labelledby="tab-ficha">
      <div class="tarjeta bloque">
        <h2>De dónde salen los mensajes</h2>
        <p class="nota">
          Se bajaron mensajes de X, Instagram y TikTok y se leyeron los publicados entre el {{ fecha(meta.desde) }} y el
          {{ fecha(meta.hasta) }}. Quedaron por fuera los que solo traen emojis, enlaces o menciones, los que están en otro
          idioma y los repetidos. La última columna, los que hablan de TransMilenio, es la base de las gráficas.
        </p>
        <div class="tabla-envoltura">
          <table>
            <thead><tr><th>Mensajes</th><th>Red</th><th>Quién habla</th><th class="num">Bajados</th><th class="num">Leídos</th><th class="num">Hablan de TransMilenio</th></tr></thead>
            <tbody>
              <tr v-for="e in embudo" :key="e.poblacion">
                <td>{{ e.nombre }}</td><td><LogoRed :red="e.red" /></td><td>{{ VOZ[e.voz] }}</td>
                <td class="num">{{ numero(e.capturado) }}</td>
                <td class="num">{{ numero(e.analisis) }}</td><td class="num">{{ numero(e.relevantes) }}</td>
              </tr>
              <tr class="total"><td colspan="3">Total</td><td class="num">{{ numero(totalEmbudo.capturado) }}</td><td class="num">{{ numero(totalEmbudo.analisis) }}</td><td class="num">{{ numero(totalEmbudo.relevantes) }}</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="rejilla rejilla--2 bloque">
        <div class="tarjeta">
          <h2>Cómo se clasificó</h2>
          <ul class="lista">
            <li><b>Cada mensaje lo leyeron dos programas de inteligencia artificial, cada uno por su cuenta</b> (dos versiones de Gemini, de Google). Los dos le pusieron las mismas etiquetas, escogidas de una lista fija: de qué habla, qué opina de colarse, si habla bien o mal del sistema y qué emoción expresa.</li>
            <li><b>Casi siempre coincidieron.</b> En {{ Math.round(meta.concordancia.postura) }} de cada 100 mensajes dijeron lo mismo sobre colarse, y en {{ Math.round(meta.concordancia.sentimiento) }} de cada 100, lo mismo sobre si el mensaje habla bien o mal del sistema. En los {{ numero(meta.arbitradas) }} mensajes en que no coincidieron, un tercer programa ({{ meta.modelos.arbitro }}) los leyó y decidió.</li>
            <li><b>La emoción es la etiqueta menos segura.</b> Los dos programas coincidieron en {{ Math.round(meta.concordancia.emocion) }} de cada 100 mensajes, y ahí no hubo tercer programa: vale la del primero. Sirve para ver tendencias, no para cifras finas.</li>
            <li><b>Las respuestas se leyeron junto con el mensaje al que responden</b>, porque muchas solo se entienden con ese contexto.</li>
            <li><b>Los argumentos sobre colarse se sacaron leyendo los {{ numero(col.n) }} mensajes uno por uno</b> con un programa de inteligencia artificial ({{ meta.modelos.arbitro }}). Cada mensaje quedó con un solo argumento, el que más pesa, y no hubo una segunda lectura: sirven para ver qué se dice, no para cifras finas.</li>
            <li><b>El tablero no muestra quién escribió cada mensaje.</b> Solo se citan textualmente TransMilenio, los medios y los cargos públicos; lo demás va resumido.</li>
          </ul>
        </div>
        <div class="tarjeta">
          <h2>Qué no puede responder</h2>
          <ul class="lista">
            <li><b>No es la opinión de todos los usuarios.</b> Muestra lo que se escribe en redes sobre TransMilenio, y quien escribe en redes no representa a todos los que viajan.</li>
            <li><b>Algunos días faltan mensajes de X.</b> Se bajaron como máximo {{ meta.tope_x_menciones_dia }} por día, y el {{ listaDias(meta.saturados) }} se llegó a ese límite: esos días hubo más mensajes de los que se ven.</li>
            <li><b>En Instagram y TikTok se leyeron unos {{ meta.tope_comentarios_post }} comentarios por publicación.</b> En las publicaciones con muchos comentarios eso es solo una parte. El total que reporta cada red está en «Publicaciones oficiales con más comentarios».</li>
            <li><b>Diciembre no es un mes típico.</b> Unas pocas publicaciones de otras cuentas, sobre convivencia y sobre colarse, recibieron muchas respuestas y pesan mucho en lo que se ve.</li>
            <li><b>Las cifras son aproximadas.</b> Las etiquetas las puso un programa y pueden fallar en mensajes sueltos: sirven para comparar proporciones, no para contar mensajes exactos.</li>
            <li><b>No dice por qué pasan las cosas.</b> Que dos cosas pasen el mismo día no quiere decir que una cause la otra.</li>
          </ul>
        </div>
      </div>
      <p class="nota">Datos bajados el {{ fecha(meta.corte) }}. Mensajes publicados entre el {{ fecha(meta.desde) }} y el {{ fecha(meta.hasta) }}.</p>
    </section>
  </template>
</template>

<style scoped>
.barra { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 0.75rem; margin: 1.25rem 0 1rem; border-bottom: 2px solid var(--borde); }
.pestanas { display: flex; flex-wrap: wrap; gap: 0.25rem; }
.pestana { font: inherit; font-weight: 600; background: none; border: 0; border-bottom: 3px solid transparent; padding: 0.6rem 0.9rem; margin-bottom: -2px; color: var(--texto-2); cursor: pointer; }
.pestana[aria-selected='true'] { color: var(--texto); border-bottom-color: var(--tm-rojo); }
.pestana:hover { color: var(--texto); }
.filtro-red { display: flex; align-items: center; gap: 0.5rem; font-size: 0.85rem; color: var(--texto-2); padding-bottom: 0.5rem; }
.filtro-red select { min-width: 140px; }
.bloque { margin-top: 1rem; }
.aviso--alcance { margin: 0.75rem 0 0; font-size: 0.95rem; color: var(--texto); }

.cifras { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr)); gap: 1rem; }
.cifra { border-top: 4px solid var(--texto); padding-top: 0.5rem; }
.cifra--acento { border-top-color: var(--tm-rojo); }
.cifra .cifra__valor { font-size: 2.1rem; line-height: 1.1; }

.hitos { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(190px, 100%), 1fr)); gap: 0.5rem; padding: 1rem 0 0.5rem; }
.hito-chip { all: unset; box-sizing: border-box; scroll-snap-align: start; display: flex; gap: 0.5rem; align-items: flex-start; padding: 0.6rem 0.7rem; border: 1px solid var(--borde); border-radius: var(--radio); cursor: pointer; background: var(--superficie); font-size: 0.85rem; line-height: 1.3; }
.hito-chip:hover { border-color: var(--texto-2); }
.hito-chip:focus-visible { outline: 2px solid var(--acento); outline-offset: 2px; }
.hito-chip.activo { border-color: var(--tm-rojo); box-shadow: inset 0 0 0 1px var(--tm-rojo); }
.hito-chip__num, .hito__num { flex: none; display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: #191919; color: #fff; font-weight: 700; font-size: 0.8rem; }
.hito-chip.activo .hito-chip__num { background: var(--tm-rojo); }
.hito-chip__fecha { display: flex; align-items: center; gap: 0.35rem; color: var(--texto-2); font-size: 0.75rem; }

.hito { margin-top: 0.5rem; border-left: 5px solid var(--tm-rojo); }
.hito__cabeza { display: flex; gap: 0.75rem; align-items: center; }
.hito__num { width: 36px; height: 36px; font-size: 1rem; background: var(--tm-rojo); }
.hito__meta { color: var(--texto-2); font-size: 0.85rem; }
.hito__titulo { font-size: 1.35rem; margin: 0; }
.hito__cita { margin: 0.9rem 0; padding: 0.2rem 0 0.2rem 1rem; border-left: 3px solid var(--tm-amarillo); font-size: 1.1rem; font-style: italic; }
.hito__datos { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(210px, 100%), 1fr)); gap: 1.25rem; margin-top: 1rem; }
.mini__titulo { font-size: 0.8rem; font-weight: 600; color: var(--texto-2); margin-bottom: 0.4rem; text-transform: uppercase; letter-spacing: 0.03em; }
.barra100 { display: flex; height: 16px; border-radius: 4px; overflow: hidden; gap: 2px; }
.barra100 span { min-width: 2px; }
.leyenda-mini { display: flex; flex-wrap: wrap; gap: 0.6rem; font-size: 0.8rem; margin-top: 0.35rem; color: var(--texto-2); }
.leyenda-mini i, .punto { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 4px; vertical-align: -1px; }
.mini-barra { display: grid; grid-template-columns: 9.5rem 1fr 2.6rem; align-items: center; gap: 0.4rem; font-size: 0.82rem; margin-bottom: 0.25rem; }
.mini-barra__nombre { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mini-barra__pista { height: 10px; background: var(--rejilla); border-radius: 3px; overflow: hidden; }
.mini-barra__pista span { display: block; height: 100%; background: var(--tm-azul); border-radius: 3px; }
.mini-barra__valor { text-align: right; font-variant-numeric: tabular-nums; color: var(--texto-2); }

.calor th, .calor td { font-size: 0.82rem; }
.calor tbody tr { cursor: default; }
.calor td { border: 2px solid #fff; text-align: center; min-width: 4.5rem; white-space: nowrap; }
.calor th[scope='row'] { white-space: nowrap; }
.lista { padding-left: 1.1rem; margin: 0.5rem 0 0; }
.lista li { margin-bottom: 0.5rem; }
tr.total td { font-weight: 700; }
.estado { padding: 2rem 0; color: var(--texto-2); }
.estado--error { color: var(--tm-rojo); }
</style>
