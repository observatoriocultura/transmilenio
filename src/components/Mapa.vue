<script setup>
// Mapa de estaciones: el área de cada círculo es proporcional al valor; clic para filtrar.
// Se encuadra en todo el sistema, rotula las estaciones más grandes y trae una leyenda de tamaños.
import { Map as MapaGL, NavigationControl, Popup, setWorkerUrl } from 'maplibre-gl'
// maplibre 6 busca su worker junto al bundle; con Vite hay que darle la dirección del archivo empaquetado.
import urlWorker from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import 'maplibre-gl/dist/maplibre-gl.css'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { compacto } from '../lib/datos.js'

setWorkerUrl(urlWorker)

const props = defineProps({
  estaciones: { type: Array, required: true },
  valores: { type: Object, required: true }, // arreglo por índice de estación
  seleccion: { type: Object, default: () => new Set() },
  formato: { type: Function, required: true },
  alto: { type: Number, default: 420 },
  rotulos: { type: Number, default: 5 }, // cuántas estaciones grandes llevan nombre
  unidad: { type: String, default: 'validaciones por día' },
})
const emit = defineEmits(['clic'])

const el = ref(null)
let mapa = null
let listo = false
let observador = null
const ESTILO = 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json'
const R_MIN = 2.5
const R_MAX = 13

const conUbicacion = computed(() => props.estaciones.filter((e) => e.latitud != null && e.longitud != null))
const maximo = computed(() => Math.max(1, ...conUbicacion.value.map((e) => props.valores[e.i] || 0)))
const radio = (v) => (v > 0 ? R_MIN + (R_MAX - R_MIN) * Math.sqrt(v / maximo.value) : 2)

/** Tres círculos de referencia con cifras redondas. */
const leyenda = computed(() => {
  const redondo = (x) => {
    const p = 10 ** Math.floor(Math.log10(x))
    return Math.max(1, Math.floor(x / p) * p)
  }
  const m = maximo.value
  return [...new Set([redondo(m), redondo(m / 4), redondo(m / 16)])].filter((v) => v > 0).map((v) => ({ v, r: radio(v) }))
})

function geojson() {
  const sel = props.seleccion
  const grandes = new Set(
    [...conUbicacion.value]
      .filter((e) => (props.valores[e.i] || 0) > 0)
      .sort((a, b) => (props.valores[b.i] || 0) - (props.valores[a.i] || 0))
      .slice(0, props.rotulos)
      .map((e) => e.i),
  )
  return {
    type: 'FeatureCollection',
    features: conUbicacion.value
      .map((e) => {
        const v = props.valores[e.i] || 0
        return {
          type: 'Feature',
          id: e.i,
          geometry: { type: 'Point', coordinates: [e.longitud, e.latitud] },
          properties: {
            i: e.i,
            nombre: e.nombre_corto,
            texto: props.formato(v),
            v,
            r: radio(v),
            sel: sel.has(e.i) ? 1 : 0,
            atenuada: (sel.size > 0 && !sel.has(e.i)) || v === 0 ? 1 : 0,
            rotulo: sel.has(e.i) || (sel.size === 0 && grandes.has(e.i)) ? e.nombre_corto : '',
          },
        }
      })
      // los grandes se dibujan debajo para que no tapen a los pequeños
      .sort((a, b) => b.properties.v - a.properties.v),
  }
}

function encuadre() {
  const lon = conUbicacion.value.map((e) => e.longitud)
  const lat = conUbicacion.value.map((e) => e.latitud)
  return [
    [Math.min(...lon), Math.min(...lat)],
    [Math.max(...lon), Math.max(...lat)],
  ]
}

onMounted(() => {
  const css = getComputedStyle(document.documentElement)
  const c = (n) => css.getPropertyValue(n).trim()
  mapa = new MapaGL({
    container: el.value,
    style: ESTILO,
    bounds: encuadre(),
    fitBoundsOptions: { padding: 24 },
    attributionControl: { compact: true },
    cooperativeGestures: true,
  })
  mapa.addControl(new NavigationControl({ showCompass: false }), 'top-right')
  observador = new ResizeObserver(() => {
    if (!mapa) return
    mapa.resize()
    mapa.fitBounds(encuadre(), { padding: 24, animate: false })
  })
  observador.observe(el.value)
  const popup = new Popup({ closeButton: false, closeOnClick: false, offset: 8 })
  mapa.on('load', () => {
    mapa.addSource('est', { type: 'geojson', data: geojson() })
    mapa.addLayer({
      id: 'est',
      type: 'circle',
      source: 'est',
      paint: {
        'circle-radius': ['get', 'r'],
        'circle-color': ['case', ['==', ['get', 'sel'], 1], c('--tm-rojo'), ['==', ['get', 'atenuada'], 1], '#b9b9b3', c('--serie-1')],
        'circle-opacity': ['case', ['==', ['get', 'atenuada'], 1], 0.45, 0.65],
        'circle-stroke-color': '#ffffff',
        'circle-stroke-width': 0.8,
      },
    })
    mapa.addLayer({
      id: 'rotulos',
      type: 'symbol',
      source: 'est',
      filter: ['!=', ['get', 'rotulo'], ''],
      layout: {
        'text-field': ['get', 'rotulo'],
        'text-font': ['Montserrat Medium', 'Open Sans Regular', 'Noto Sans Regular'],
        'text-size': 11,
        'text-offset': [0.8, 0],
        'text-variable-anchor': ['left', 'right', 'top', 'bottom'],
        'text-allow-overlap': false,
      },
      paint: { 'text-color': '#333331', 'text-halo-color': '#ffffff', 'text-halo-width': 1.5 },
    })
    listo = true
    mapa.on('mouseenter', 'est', () => (mapa.getCanvas().style.cursor = 'pointer'))
    mapa.on('mouseleave', 'est', () => {
      mapa.getCanvas().style.cursor = ''
      popup.remove()
    })
    mapa.on('mousemove', 'est', (ev) => {
      const p = ev.features[0].properties
      popup.setLngLat(ev.lngLat).setHTML(`<b>${p.nombre}</b><br>${p.texto}`).addTo(mapa)
    })
    mapa.on('click', 'est', (ev) => emit('clic', ev.features[0].properties.i))
  })
})

watch(
  () => [props.valores, props.seleccion],
  () => listo && mapa.getSource('est')?.setData(geojson()),
)
onBeforeUnmount(() => {
  observador?.disconnect()
  mapa?.remove()
})
</script>

<template>
  <div class="mapa" :style="{ height: `${alto}px` }">
    <div
      ref="el"
      class="mapa__lienzo"
      role="img"
      :aria-label="`Mapa de estaciones troncales; el tamaño de cada círculo es proporcional a las ${unidad}.`"
    />
    <div class="mapa__leyenda" aria-hidden="true">
      <div class="mapa__leyenda-titulo">{{ unidad }}</div>
      <div class="mapa__circulos">
        <span v-for="l in leyenda" :key="l.v" class="mapa__ref">
          <span class="mapa__circulo" :style="{ width: `${2 * l.r}px`, height: `${2 * l.r}px` }" />
          {{ compacto(l.v) }}
        </span>
      </div>
      <div v-if="seleccion.size" class="mapa__ref"><span class="mapa__circulo mapa__circulo--sel" /> escogida</div>
    </div>
  </div>
</template>

<style>
.mapa { position: relative; border-radius: 8px; overflow: hidden; }
.mapa__lienzo { position: absolute; inset: 0; }
.mapa__leyenda { position: absolute; left: 8px; top: 8px; background: rgba(255, 255, 255, 0.92); border-radius: 6px; padding: 0.35rem 0.55rem; font-size: 0.75rem; color: #333331; box-shadow: 0 1px 4px rgba(0, 0, 0, 0.12); }
.mapa__leyenda-titulo { font-weight: 600; margin-bottom: 0.2rem; }
.mapa__circulos { display: flex; align-items: flex-end; gap: 0.6rem; }
.mapa__ref { display: inline-flex; align-items: center; gap: 0.3rem; }
.mapa__circulo { display: inline-block; border-radius: 50%; background: color-mix(in srgb, var(--serie-1) 65%, transparent); border: 0.8px solid #fff; }
.mapa__circulo--sel { width: 10px; height: 10px; background: var(--tm-rojo); }
.maplibregl-popup-content { font: inherit; font-size: 0.85rem; padding: 0.4rem 0.6rem; }
</style>
