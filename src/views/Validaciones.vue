<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Grafica from '../components/Grafica.vue'
import { csv, decimal, fecha, json, numero } from '../lib/datos.js'

const MINIMO = 200 // validaciones promedio en día hábil para listar un punto como estación
const TIPOS = [
  { id: 'habil', nombre: 'Día hábil' },
  { id: 'sabado', nombre: 'Sábado' },
  { id: 'domingo_festivo', nombre: 'Domingo o festivo' },
]
const NOMBRE_TIPO = Object.fromEntries(TIPOS.map((t) => [t.id, t.nombre]))

const route = useRoute()
const router = useRouter()

const cargando = ref(true)
const error = ref('')
const meta = ref(null)
const estaciones = ref([])
const dias = ref([])
const horas = ref([])
const tarjetas = ref([])

const busqueda = ref('')
const orden = ref({ campo: 'val_promedio_habil', desc: true })

onMounted(async () => {
  try {
    const [m, e, d, h, t] = await Promise.all([
      json('validaciones/meta.json'),
      csv('validaciones/estaciones.csv'),
      csv('validaciones/estacion_dia.csv'),
      csv('validaciones/perfil_hora.csv'),
      csv('validaciones/perfil_tarjeta.csv'),
    ])
    meta.value = m
    estaciones.value = e
    dias.value = d
    horas.value = h
    tarjetas.value = t
  } catch (e) {
    error.value = e.message
  } finally {
    cargando.value = false
  }
})

const listadas = computed(() => estaciones.value.filter((e) => (e.val_promedio_habil ?? 0) >= MINIMO))
const ocultas = computed(() => estaciones.value.length - listadas.value.length)
const porNombre = computed(() => [...listadas.value].sort((a, b) => a.estacion.localeCompare(b.estacion, 'es')))

const codigo = computed({
  get: () => route.query.estacion || listadas.value[0]?.estacion_cod,
  set: (v) => router.replace({ query: { ...route.query, estacion: v } }),
})
const actual = computed(() => estaciones.value.find((e) => e.estacion_cod === codigo.value))

// ---------------------------------------------------------------- serie diaria
const serieDiaria = computed(() => {
  if (!meta.value || !actual.value) return []
  const mapa = new Map(dias.value.filter((d) => d.estacion_cod === codigo.value).map((d) => [d.fecha, d]))
  const puntos = []
  for (let t = Date.parse(`${meta.value.desde}T00:00:00Z`); t <= Date.parse(`${meta.value.hasta}T00:00:00Z`); t += 864e5) {
    const iso = new Date(t).toISOString().slice(0, 10)
    const d = mapa.get(iso)
    puntos.push({ x: t, y: d ? d.validaciones : null, tipo: d ? NOMBRE_TIPO[d.tipo_dia] : 'Sin datos' })
  }
  return puntos
})

const opcionesDiaria = computed(() => ({
  chart: { type: 'line', zooming: { type: 'x' } },
  legend: { enabled: false },
  xAxis: { type: 'datetime', crosshair: true },
  yAxis: { title: { text: null }, min: 0 },
  tooltip: {
    xDateFormat: '%A %e de %B de %Y',
    pointFormatter() {
      return `<b>${numero(this.y)}</b> validaciones<br/><span style="opacity:.75">${this.tipo}</span>`
    },
  },
  plotOptions: { series: { lineWidth: 2, marker: { enabled: false, radius: 4 }, connectNulls: false } },
  series: [{ name: 'Validaciones', data: serieDiaria.value }],
}))

// ---------------------------------------------------------------- perfil horario
const opcionesHora = computed(() => {
  const filas = horas.value.filter((h) => h.estacion_cod === codigo.value)
  const series = TIPOS.map((t) => {
    const m = new Map(filas.filter((f) => f.tipo_dia === t.id).map((f) => [f.hora, f.validaciones_promedio]))
    return { name: t.nombre, data: Array.from({ length: 24 }, (_, h) => [h, m.get(h) ?? 0]) }
  })
  return {
    chart: { type: 'line' },
    xAxis: { min: 0, max: 23, tickInterval: 2, labels: { format: '{value}:00' }, crosshair: true, title: { text: 'Hora de inicio' } },
    yAxis: { title: { text: null }, min: 0 },
    tooltip: { shared: true, valueDecimals: 0, headerFormat: '<b>{point.x}:00 a {point.x}:59</b><br/>' },
    plotOptions: { series: { lineWidth: 2, marker: { enabled: false, radius: 4, symbol: 'circle' } } },
    legend: { align: 'left', verticalAlign: 'top' },
    series,
  }
})

// ---------------------------------------------------------------- perfil de tarjeta
const opcionesTarjeta = computed(() => {
  const filas = tarjetas.value.filter((t) => t.estacion_cod === codigo.value)
  return {
    chart: { type: 'bar' },
    legend: { enabled: false },
    xAxis: { categories: filas.map((f) => f.perfil), title: { text: null } },
    yAxis: { title: { text: null }, labels: { format: '{value} %' }, min: 0 },
    tooltip: {
      pointFormatter() {
        return `<b>${decimal(this.y)} %</b> (${numero(filas[this.index].validaciones)} validaciones)`
      },
    },
    plotOptions: {
      bar: {
        borderRadius: 4,
        borderWidth: 0,
        pointPadding: 0.08,
        groupPadding: 0.08,
        dataLabels: { enabled: true, format: '{y:.1f} %', style: { textOutline: 'none', fontWeight: '500' } },
      },
    },
    series: [{ name: 'Porcentaje', data: filas.map((f) => f.porcentaje) }],
  }
})

// ---------------------------------------------------------------- tabla
const COLUMNAS = [
  { campo: 'estacion', nombre: 'Estación' },
  { campo: 'linea', nombre: 'Troncal' },
  { campo: 'val_promedio_habil', nombre: 'Validaciones (día hábil)', num: true },
  { campo: 'tarjetas_promedio_habil', nombre: 'Tarjetas distintas (día hábil)', num: true },
  { campo: 'dias_con_datos', nombre: 'Días con datos', num: true },
]
const filasTabla = computed(() => {
  const q = busqueda.value.trim().toLocaleLowerCase('es')
  const f = q
    ? listadas.value.filter((e) => `${e.estacion} ${e.linea}`.toLocaleLowerCase('es').includes(q))
    : [...listadas.value]
  const { campo, desc } = orden.value
  return f.sort((a, b) => {
    const r = typeof a[campo] === 'string' ? a[campo].localeCompare(b[campo], 'es') : (a[campo] ?? 0) - (b[campo] ?? 0)
    return desc ? -r : r
  })
})
function ordenar(campo) {
  orden.value = { campo, desc: orden.value.campo === campo ? !orden.value.desc : campo !== 'estacion' && campo !== 'linea' }
}
const ariaOrden = (campo) =>
  orden.value.campo === campo ? (orden.value.desc ? 'descending' : 'ascending') : 'none'

watch(codigo, () => window.scrollTo({ top: 0, behavior: 'smooth' }))
</script>

<template>
  <h1>Validaciones por estación</h1>
  <p class="entradilla">
    Cuántas veces se pasa una tarjeta por el lector en cada estación del componente troncal, por día, por hora y por
    perfil de tarjeta.
    <template v-if="meta">Periodo: {{ fecha(meta.desde) }} a {{ fecha(meta.hasta) }}.</template>
  </p>

  <div v-if="cargando" class="estado" role="status">Cargando los datos…</div>
  <div v-else-if="error" class="estado estado--error" role="alert">
    No se pudieron cargar los datos: {{ error }}
  </div>

  <template v-else-if="actual">
    <div class="filtros">
      <label>
        Estación
        <select v-model="codigo">
          <option v-for="e in porNombre" :key="e.estacion_cod" :value="e.estacion_cod">{{ e.estacion }}</option>
        </select>
      </label>
      <span class="nota">{{ actual.linea }} · código {{ actual.estacion_cod }}</span>
    </div>

    <div class="rejilla rejilla--3">
      <div class="tarjeta">
        <div class="cifra__valor">{{ numero(actual.val_promedio_habil) }}</div>
        <div class="cifra__etiqueta">validaciones en un día hábil promedio</div>
      </div>
      <div class="tarjeta">
        <div class="cifra__valor">{{ numero(actual.tarjetas_promedio_habil) }}</div>
        <div class="cifra__etiqueta">tarjetas distintas en un día hábil promedio</div>
      </div>
      <div class="tarjeta">
        <div class="cifra__valor">{{ actual.dias_con_datos }} de {{ serieDiaria.length }}</div>
        <div class="cifra__etiqueta">días con datos en el periodo</div>
      </div>
    </div>

    <section class="tarjeta" style="margin-top: 1rem">
      <h2>Validaciones por día, {{ actual.estacion }}</h2>
      <p class="nota">Arrastre sobre la gráfica para acercar un periodo. Los huecos son días sin archivo publicado.</p>
      <Grafica
        :opciones="opcionesDiaria"
        :descripcion="`Serie diaria de validaciones en ${actual.estacion}`"
      />
    </section>

    <div class="rejilla rejilla--2" style="margin-top: 1rem">
      <section class="tarjeta">
        <h2>Validaciones promedio por hora</h2>
        <p class="nota">Promedio por día de cada tipo. La hora es la de inicio de la franja de 60 minutos.</p>
        <Grafica
          :opciones="opcionesHora"
          :descripcion="`Validaciones promedio por hora en ${actual.estacion}, por tipo de día`"
        />
      </section>
      <section class="tarjeta">
        <h2>Validaciones por perfil de tarjeta</h2>
        <p class="nota">Porcentaje del total del periodo, según el perfil que registra el archivo.</p>
        <Grafica
          :opciones="opcionesTarjeta"
          :descripcion="`Porcentaje de validaciones por perfil de tarjeta en ${actual.estacion}`"
        />
      </section>
    </div>

    <section class="tarjeta" style="margin-top: 1rem">
      <h2>Todas las estaciones</h2>
      <div class="filtros">
        <label>
          Buscar
          <input v-model="busqueda" type="search" placeholder="Nombre de estación o troncal" />
        </label>
        <span class="nota">{{ filasTabla.length }} estaciones. Seleccione una fila para verla arriba.</span>
      </div>
      <div class="tabla-envoltura">
        <table>
          <thead>
            <tr>
              <th v-for="c in COLUMNAS" :key="c.campo" :class="{ num: c.num }" :aria-sort="ariaOrden(c.campo)">
                <button type="button" @click="ordenar(c.campo)">
                  {{ c.nombre }}<span v-if="orden.campo === c.campo" aria-hidden="true">{{ orden.desc ? ' ↓' : ' ↑' }}</span>
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="e in filasTabla"
              :key="e.estacion_cod"
              :class="{ activa: e.estacion_cod === codigo }"
              tabindex="0"
              @click="codigo = e.estacion_cod"
              @keydown.enter="codigo = e.estacion_cod"
            >
              <td>{{ e.estacion }}</td>
              <td>{{ e.linea }}</td>
              <td class="num">{{ numero(e.val_promedio_habil) }}</td>
              <td class="num">{{ numero(e.tarjetas_promedio_habil) }}</td>
              <td class="num">{{ e.dias_con_datos }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="nota" style="margin-top: 1.5rem">
      <h2>Sobre los datos</h2>
      <p>
        Fuente: <a :href="meta.fuente" rel="noopener">portal de validaciones de TransMilenio</a> (datos abiertos),
        componente troncal. Cada archivo diario trae una fila por validación; aquí solo se publican conteos por
        estación, sin códigos de tarjeta ni saldos.
      </p>
      <p>
        «Tarjetas distintas» cuenta las tarjetas que validaron al menos una vez en la estación ese día. Los días
        hábiles excluyen sábados, domingos y festivos.
        <template v-if="meta.dias_faltantes.length">
          Días sin archivo en el periodo: {{ meta.dias_faltantes.map(fecha).join('; ') }}.
        </template>
        No se listan {{ ocultas }} puntos con menos de {{ MINIMO }} validaciones en un día hábil promedio
        (bicicleteros, corrales y otros).
      </p>
      <p>Datos generados el {{ fecha(meta.generado.slice(0, 10)) }}.</p>
    </section>
  </template>
</template>
