<script setup>
// Segmentador del panel lateral, como los de Power BI: botones para pocas opciones o una lista desplegable con casillas.
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

const props = defineProps({
  titulo: { type: String, required: true },
  opciones: { type: Array, required: true }, // [{ valor, etiqueta, detalle? }]
  seleccion: { type: Object, required: true }, // Set
  tipo: { type: String, default: 'lista' }, // 'lista' | 'botones'
  buscar: { type: Boolean, default: false },
  maximo: { type: Number, default: 0 }, // 0 = sin límite
  todas: { type: String, default: 'Todas' },
  columnas: { type: Number, default: 0 }, // botones en columnas iguales; 0 = según el texto
  unica: { type: Boolean, default: false }, // una sola opción (lista con grupos, siempre con algo escogido)
})
const emit = defineEmits(['cambiar'])

function alternar(v) {
  if (props.unica) {
    emit('cambiar', new Set([v]))
    abierto.value = false
    return
  }
  const s = new Set(props.seleccion)
  if (s.has(v)) s.delete(v)
  else if (!props.maximo || s.size < props.maximo) s.add(v)
  emit('cambiar', s)
}

// ------------------------------------------------------------------ lista desplegable
const abierto = ref(false)
const texto = ref('')
const raiz = ref(null)
const campo = ref(null)
const resumen = computed(() => {
  const n = props.seleccion.size
  if (!n) return props.todas
  if (n === 1) return props.opciones.find((o) => props.seleccion.has(o.valor))?.etiqueta ?? '1 seleccionada'
  return `${n} seleccionadas`
})
const visibles = computed(() => {
  const q = texto.value.trim().toLocaleLowerCase('es')
  return q ? props.opciones.filter((o) => `${o.etiqueta} ${o.detalle ?? ''}`.toLocaleLowerCase('es').includes(q)) : props.opciones
})
async function abrir() {
  abierto.value = !abierto.value
  if (abierto.value && props.buscar) {
    await nextTick()
    campo.value?.focus()
  }
}
function fuera(ev) {
  if (abierto.value && raiz.value && !raiz.value.contains(ev.target)) abierto.value = false
}
function tecla(ev) {
  if (ev.key === 'Escape') abierto.value = false
}
onMounted(() => document.addEventListener('pointerdown', fuera))
onBeforeUnmount(() => document.removeEventListener('pointerdown', fuera))

const id = `seg-${Math.random().toString(36).slice(2, 8)}`
</script>

<template>
  <div ref="raiz" class="seg" @keydown="tecla">
    <div :id="id" class="seg__titulo">{{ titulo }}</div>

    <div
      v-if="tipo === 'botones'"
      class="seg__botones"
      :class="{ 'seg__botones--columnas': columnas }"
      :style="columnas ? { gridTemplateColumns: `repeat(${columnas}, minmax(0, 1fr))` } : null"
      role="group"
      :aria-labelledby="id"
    >
      <button
        v-for="o in opciones"
        :key="o.valor"
        type="button"
        class="seg__boton"
        :aria-pressed="seleccion.has(o.valor)"
        :title="o.detalle"
        @click="alternar(o.valor)"
      >
        {{ o.etiqueta }}<span v-if="o.detalle" class="seg__detalle">{{ o.detalle }}</span>
      </button>
    </div>

    <template v-else>
      <button type="button" class="seg__desplegable" :class="{ 'seg__desplegable--largo': unica }" :aria-expanded="abierto" :aria-labelledby="id" @click="abrir">
        <span :class="{ 'seg__vacio': !seleccion.size }">{{ resumen }}</span>
        <span aria-hidden="true" class="seg__flecha">▾</span>
      </button>
      <div v-if="abierto" class="seg__panel" :class="{ 'seg__panel--largo': unica }" role="group" :aria-labelledby="id">
        <input v-if="buscar" ref="campo" v-model="texto" type="search" class="seg__buscar" placeholder="Buscar…" :aria-label="`Buscar en ${titulo}`" />
        <ul class="seg__lista">
          <template v-for="(o, k) in visibles" :key="o.valor">
          <li v-if="o.grupo && o.grupo !== visibles[k - 1]?.grupo" class="seg__grupo" aria-hidden="true">{{ o.grupo }}</li>
          <li>
            <label>
              <input
                :type="unica ? 'radio' : 'checkbox'"
                :name="unica ? id : undefined"
                :checked="seleccion.has(o.valor)"
                :disabled="maximo > 0 && seleccion.size >= maximo && !seleccion.has(o.valor)"
                @change="alternar(o.valor)"
              />
              <span>{{ o.etiqueta }}<span v-if="o.detalle" class="seg__detalle">{{ o.detalle }}</span></span>
            </label>
          </li>
          </template>
          <li v-if="!visibles.length" class="seg__nada">Nada coincide.</li>
        </ul>
        <div v-if="!unica" class="seg__pie">
          <span v-if="maximo" class="seg__detalle">Hasta {{ maximo }}.</span>
          <button v-if="seleccion.size" type="button" class="seg__quitar" @click="emit('cambiar', new Set())">Quitar selección</button>
        </div>
      </div>
    </template>
  </div>
</template>
