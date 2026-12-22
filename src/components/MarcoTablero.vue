<script setup>
// Marco común de las páginas del tablero: título, pestañas, panel de filtros a la izquierda y lienzo de gráficas.
import { ref } from 'vue'
import NavValidaciones from './NavValidaciones.vue'

const props = defineProps({
  titulo: { type: String, required: true },
  hayFiltros: { type: Boolean, default: false },
  /** Devuelve { nombre, hojas } con los datos de la vista, para el Excel. */
  libro: { type: Function, required: true },
  /** Falso mientras la vista no tenga datos que descargar. */
  hayDatos: { type: Boolean, default: true },
})
const emit = defineEmits(['limpiar'])

const copiado = ref(false)
async function copiar() {
  await navigator.clipboard.writeText(window.location.href)
  copiado.value = true
  setTimeout(() => (copiado.value = false), 2000)
}

const preparando = ref(false)
const errorExcel = ref('')
async function descargar() {
  preparando.value = true
  errorExcel.value = ''
  try {
    const { descargarLibro } = await import('../lib/excel.js')
    // Deja pintar «Preparando…» antes de armar las hojas.
    await new Promise((r) => setTimeout(r, 30))
    const { nombre, hojas } = props.libro()
    await descargarLibro(nombre, hojas)
  } catch (e) {
    console.error(e)
    errorExcel.value = 'No se pudo armar el Excel. Intente de nuevo.'
  } finally {
    preparando.value = false
  }
}
</script>

<template>
  <div class="tablero">
    <div class="tablero__cabeza">
      <h1>{{ titulo }}</h1>
      <div class="tablero__acciones">
        <button type="button" class="enlace-boton" @click="copiar">{{ copiado ? 'Enlace copiado' : 'Copiar enlace a esta vista' }}</button>
        <button type="button" class="boton" :disabled="preparando || !hayDatos" title="Baja solo los datos que pasan los filtros de esta vista" @click="descargar">
          {{ preparando ? 'Preparando el Excel…' : 'Descargar datos (Excel)' }}
        </button>
      </div>
    </div>
    <p v-if="errorExcel" class="tablero__error" role="alert">{{ errorExcel }}</p>
    <NavValidaciones />

    <div class="tablero__cuerpo">
      <aside class="tablero__filtros" aria-label="Filtros">
        <slot name="filtros" />
        <button v-if="hayFiltros" type="button" class="tablero__limpiar" @click="emit('limpiar')">Quitar todos los filtros</button>
      </aside>
      <div class="tablero__lienzo">
        <slot />
      </div>
    </div>

    <details v-if="$slots.datos" class="tablero__datos">
      <summary>Sobre los datos</summary>
      <slot name="datos" />
    </details>
  </div>
</template>
