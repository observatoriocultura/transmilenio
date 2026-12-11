<script setup>
// Marco común de las páginas del tablero: título, pestañas, panel de filtros a la izquierda y lienzo de gráficas.
import { ref } from 'vue'
import NavValidaciones from './NavValidaciones.vue'

defineProps({
  titulo: { type: String, required: true },
  hayFiltros: { type: Boolean, default: false },
})
const emit = defineEmits(['limpiar'])

const copiado = ref(false)
async function copiar() {
  await navigator.clipboard.writeText(window.location.href)
  copiado.value = true
  setTimeout(() => (copiado.value = false), 2000)
}
</script>

<template>
  <div class="tablero">
    <div class="tablero__cabeza">
      <h1>{{ titulo }}</h1>
      <button type="button" class="enlace-boton" @click="copiar">{{ copiado ? 'Enlace copiado' : 'Copiar enlace a esta vista' }}</button>
    </div>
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
