<script setup>
// Campo de mensajes: un punto por mensaje sobre colarse. Al cambiar la agrupación los puntos
// viajan a su nuevo grupo. Los puntos salen de conteos (no hay textos ni ids en los datos).
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ARGUMENTO, ARGUMENTOS, FAMILIAS } from '../lib/argumentos.js'
import LogoRed from './LogoRed.vue'

const props = defineProps({
  filas: { type: Array, required: true }, // {dia, red, postura, argumento, violencia, hito, n}
  posturas: { type: Array, required: true }, // {id, nombre, color}
  hitos: { type: Array, required: true }, // {id, titulo}
  fecha: { type: Function, required: true },
})

const MODOS = [
  { id: 'argumento', nombre: 'Qué argumentan' },
  { id: 'postura', nombre: 'Qué postura toman' },
  { id: 'hito', nombre: 'A qué responden' },
]
const modo = ref('argumento')
const sel = ref('robo')
const encima = ref(null)
const ancho = ref(0)
const caja = ref(null)
const panel = ref(null)
let obs = null
onMounted(() => {
  obs = new ResizeObserver(([e]) => { ancho.value = e.contentRect.width })
  obs.observe(caja.value)
})
onBeforeUnmount(() => obs?.disconnect())

const color = computed(() => Object.fromEntries(props.posturas.map((p) => [p.id, p.color])))
const nombrePostura = computed(() => Object.fromEntries(props.posturas.map((p) => [p.id, p.nombre])))
const orden = computed(() => Object.fromEntries(props.posturas.map((p, i) => [p.id, i])))
const puntos = computed(() => {
  const out = []
  props.filas.forEach((f) => {
    for (let i = 0; i < f.n; i++) out.push({ ...f, k: out.length })
  })
  return out
})
const cuenta = (campo, id) => puntos.value.filter((p) => (p[campo] || '') === id).length

// Secciones → grupos, según el modo. Los grupos vacíos (por el filtro de red) no salen.
const secciones = computed(() => {
  const conN = (gs, campo) => gs.map((g) => ({ ...g, n: cuenta(campo, g.id) })).filter((g) => g.n).sort((a, b) => b.n - a.n)
  if (modo.value === 'argumento')
    return FAMILIAS.map((f) => {
      const grupos = conN(ARGUMENTOS.filter((a) => a.familia === f.id), 'argumento')
      return { titulo: f.nombre, n: grupos.reduce((s, g) => s + g.n, 0), grupos }
    }).filter((s) => s.grupos.length)
  if (modo.value === 'postura') return [{ grupos: conN(props.posturas, 'postura') }]
  const hs = conN(props.hitos.map((h) => ({ id: h.id, nombre: h.titulo })), 'hito')
  const resto = cuenta('hito', '')
  const todos = resto ? [...hs, { id: '', nombre: 'Otras publicaciones', n: resto }] : hs
  return [{ grupos: todos.sort((a, b) => b.n - a.n) }]
})

const ORO = Math.PI * (3 - Math.sqrt(5))
const trazado = computed(() => {
  const w = ancho.value
  if (!w) return { alto: 320, pos: {}, grupos: [], titulos: [], r: 0 }
  const chico = w < 640
  const r = chico ? 4 : 5.5
  const c = r * 1.28
  const radio = (n) => c * Math.sqrt(n) + r
  const pos = {}, grupos = [], titulos = []
  let y = 0
  const porFila = modo.value === 'argumento' ? Math.max(2, Math.min(5, Math.floor(w / 165))) : Math.max(2, Math.min(5, Math.floor(w / 185)))
  for (const s of secciones.value) {
    if (s.titulo) { titulos.push({ texto: s.titulo, n: s.n, y }); y += 34 }
    for (let i = 0; i < s.grupos.length; i += porFila) {
      const fila = s.grupos.slice(i, i + porFila)
      const cw = w / porFila
      const R = Math.max(...fila.map((g) => radio(g.n)))
      fila.forEach((g, j) => {
        const cx = cw * (j + 0.5), cy = y + R + 8
        grupos.push({ ...g, x: cw * j, y, w: cw, h: 2 * R + 16 + 62, yNombre: 2 * R + 18 })
        puntos.value.filter((p) => (p[modo.value] || '') === g.id)
          .sort((a, b) => orden.value[a.postura] - orden.value[b.postura] || a.violencia - b.violencia)
          .forEach((p, k) => {
            const d = c * Math.sqrt(k + 0.3)
            pos[p.k] = [cx + d * Math.cos(k * ORO), cy + d * Math.sin(k * ORO)]
          })
      })
      y += 2 * R + 16 + 66
    }
    y += 6
  }
  return { alto: y, pos, grupos, titulos, r }
})

watch([modo, secciones], () => {
  const gs = secciones.value.flatMap((s) => s.grupos)
  if (!gs.some((g) => g.id === sel.value)) sel.value = gs[0]?.id
})

// En pantallas angostas el detalle queda debajo del campo: se lleva a la vista al escoger.
async function escoger(id) {
  sel.value = id
  await nextTick()
  if (window.matchMedia('(max-width: 900px)').matches) panel.value?.scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}

const detalle = computed(() => {
  const g = secciones.value.flatMap((s) => s.grupos).find((x) => x.id === sel.value)
  if (!g) return null
  const suyos = puntos.value.filter((p) => (p[modo.value] || '') === g.id)
  const mezcla = props.posturas.map((p) => ({ ...p, n: suyos.filter((x) => x.postura === p.id).length })).filter((p) => p.n)
  const args = ARGUMENTOS.map((a) => ({ ...a, n: suyos.filter((x) => x.argumento === a.id).length })).filter((a) => a.n).sort((a, b) => b.n - a.n).slice(0, 5)
  return { ...g, mezcla, args, info: modo.value === 'argumento' ? ARGUMENTO[g.id] : null }
})
const pct = (n) => Math.round((100 * n) / (puntos.value.length || 1))
const mensajes = (n) => `${n} ${n === 1 ? 'mensaje' : 'mensajes'}`
</script>

<template>
  <div>
    <div class="modos" role="group" aria-label="Agrupar los mensajes por">
      <button v-for="m in MODOS" :key="m.id" type="button" class="modo" :aria-pressed="modo === m.id" @click="modo = m.id">{{ m.nombre }}</button>
    </div>
    <ul class="leyenda">
      <li v-for="p in posturas" :key="p.id"><i :style="{ background: p.color }" />{{ p.nombre }}</li>
      <li><i class="aro" />Pide o celebra golpes</li>
    </ul>

    <div class="marco">
      <div ref="caja" class="campo" :style="{ height: `${trazado.alto}px` }" @mouseleave="encima = null">
        <div v-for="t in trazado.titulos" :key="t.texto" class="familia" :style="{ top: `${t.y}px` }"><b>{{ t.texto }}</b> {{ mensajes(t.n) }}</div>
        <button v-for="g in trazado.grupos" :key="`${modo}-${g.id}`" type="button" class="grupo" :aria-pressed="sel === g.id"
          :style="{ left: `${g.x}px`, top: `${g.y}px`, width: `${g.w}px`, height: `${g.h}px`, paddingTop: `${g.yNombre}px` }" @click="escoger(g.id)">
          <span class="grupo__n">{{ g.n }}</span><span class="grupo__nombre">{{ g.nombre }}</span>
        </button>
        <svg class="puntos" :height="trazado.alto" width="100%" aria-hidden="true">
          <template v-for="p in puntos" :key="p.k">
            <circle v-if="trazado.pos[p.k]" :r="p.violencia ? trazado.r - 1 : trazado.r" :fill="color[p.postura]" :class="{ violento: p.violencia }"
              :style="{ transform: `translate(${trazado.pos[p.k][0]}px, ${trazado.pos[p.k][1]}px)` }"
              @mouseenter="encima = p" @click="escoger(p[modo] || '')" />
          </template>
        </svg>
        <div v-if="encima && trazado.pos[encima.k]" class="globito" :style="{ left: `${Math.min(Math.max(trazado.pos[encima.k][0], 115), ancho - 115)}px`, top: `${trazado.pos[encima.k][1] - 12}px` }">
          <b>{{ ARGUMENTO[encima.argumento].nombre }}</b><br>{{ nombrePostura[encima.postura] }}<br><LogoRed :red="encima.red" /> {{ fecha(encima.dia) }}
        </div>
      </div>

      <aside v-if="detalle" ref="panel" class="detalle" aria-live="polite">
        <div class="detalle__n">{{ detalle.n }}</div>
        <div class="detalle__pct">{{ detalle.n === 1 ? 'mensaje' : 'mensajes' }} · {{ pct(detalle.n) }} % de los que hablan de colarse</div>
        <h3>{{ detalle.nombre }}</h3>
        <div class="tira" aria-hidden="true"><span v-for="m in detalle.mezcla" :key="m.id" :style="{ flex: m.n, background: m.color }" /></div>
        <template v-if="detalle.info">
          <p>{{ detalle.info.que }}</p>
          <template v-if="detalle.info.ejemplos.length">
            <div class="detalle__rotulo">Lo que dicen, en nuestras palabras</div>
            <div v-for="e in detalle.info.ejemplos" :key="e.texto" class="burbuja">{{ e.texto }}<span class="burbuja__pie"><LogoRed :red="e.red" /> {{ fecha(e.dia) }}</span></div>
          </template>
        </template>
        <template v-else>
          <div class="detalle__rotulo">Lo que más argumentan</div>
          <ul class="args"><li v-for="a in detalle.args" :key="a.id"><span>{{ a.nombre }}</span><b>{{ a.n }}</b><i :style="{ width: `${(100 * a.n) / detalle.args[0].n}%` }" /></li></ul>
        </template>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.modos { display: inline-flex; flex-wrap: wrap; gap: 0.35rem; margin: 0.6rem 0 0.7rem; }
.modo { font: inherit; font-weight: 600; font-size: 0.9rem; color: var(--texto); background: var(--superficie); border: 1.5px solid var(--borde); border-radius: 999px; padding: 0.4rem 1rem; cursor: pointer; }
.modo:hover { border-color: var(--texto-2); }
.modo[aria-pressed='true'] { background: #191919; border-color: #191919; color: #fff; }
.leyenda { display: flex; flex-wrap: wrap; gap: 0.3rem 1rem; list-style: none; margin: 0 0 0.75rem; padding: 0; font-size: 0.82rem; color: var(--texto-2); }
.leyenda i { display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 5px; vertical-align: -1px; }
.leyenda .aro { border: 2.5px solid #191919; }
.marco { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 1.5rem; align-items: start; }
.campo { position: relative; min-width: 0; transition: height 0.6s ease; }
.familia { position: absolute; left: 0; right: 0; border-top: 1px solid var(--borde); padding-top: 0.35rem; font-size: 0.82rem; color: var(--texto-2); }
.familia b { color: var(--texto); font-size: 0.95rem; margin-right: 0.35rem; }
.grupo { position: absolute; font: inherit; color: var(--texto); background: none; border: 0; border-radius: var(--radio); text-align: center; cursor: pointer; padding: 0 0.3rem; display: flex; flex-direction: column; justify-content: flex-start; align-items: center; line-height: 1.2; }
.grupo:hover { background: #f6f6f4; }
.grupo[aria-pressed='true'] { background: #fdf3d6; }
.grupo__n { display: block; font-weight: 800; font-size: 1.1rem; }
.grupo__nombre { display: block; font-size: 0.82rem; }
.puntos { position: absolute; inset: 0; pointer-events: none; overflow: visible; }
.puntos circle { pointer-events: auto; cursor: pointer; transition: transform 0.9s cubic-bezier(0.3, 0.9, 0.3, 1); }
.puntos circle.violento { stroke: #191919; stroke-width: 2; }
.globito { position: absolute; transform: translate(-50%, -100%); width: 220px; pointer-events: none; z-index: 2; background: var(--superficie); border: 1px solid var(--borde); border-radius: 6px; box-shadow: 0 4px 14px rgb(0 0 0 / 0.14); padding: 0.45rem 0.6rem; font-size: 0.8rem; line-height: 1.35; }
.detalle { position: sticky; top: 1rem; border-left: 5px solid var(--tm-amarillo); padding: 0.2rem 0 0.2rem 1.1rem; }
.detalle__n { font-size: 3rem; font-weight: 800; line-height: 1; }
.detalle__pct { font-size: 0.82rem; color: var(--texto-2); }
.detalle h3 { font-size: 1.3rem; line-height: 1.2; margin: 0.6rem 0 0.5rem; }
.detalle p { font-size: 0.92rem; }
.tira { display: flex; gap: 2px; height: 8px; border-radius: 4px; overflow: hidden; margin-bottom: 0.75rem; }
.detalle__rotulo { font-size: 0.78rem; font-weight: 600; color: var(--texto-2); margin-bottom: 0.45rem; }
.burbuja { position: relative; background: #f3f3f0; border-radius: 14px 14px 14px 3px; padding: 0.7rem 0.85rem; margin-bottom: 0.65rem; font-size: 0.93rem; line-height: 1.4; }
.burbuja__pie { display: block; margin-top: 0.35rem; font-size: 0.76rem; color: var(--texto-2); }
.args { list-style: none; margin: 0; padding: 0; font-size: 0.88rem; }
.args li { display: grid; grid-template-columns: 1fr auto; gap: 0 0.5rem; margin-bottom: 0.5rem; }
.args i { grid-column: 1 / -1; height: 6px; border-radius: 3px; background: #191919; }
@media (max-width: 900px) { .marco { grid-template-columns: minmax(0, 1fr); } .detalle { position: static; } }
@media (prefers-reduced-motion: reduce) { .puntos circle, .campo { transition: none; } }
</style>
