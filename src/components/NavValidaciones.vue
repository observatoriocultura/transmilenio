<script setup>
import { RouterLink, useRoute } from 'vue-router'
import { COMUNES } from '../lib/segmentos.js'

const route = useRoute()
// Los filtros del panel viajan entre páginas; los propios de cada página no.
const query = () => Object.fromEntries(COMUNES.filter((k) => route.query[k] != null).map((k) => [k, route.query[k]]))

const VISTAS = [
  { to: '/validaciones/resumen', nombre: 'Resumen' },
  { to: '/validaciones/comparar', nombre: 'Comparar estaciones' },
  { to: '/validaciones/encuesta', nombre: 'Encuesta 2025' },
]
</script>

<template>
  <nav aria-label="Páginas del tablero">
    <ul class="subnav">
      <li v-for="v in VISTAS" :key="v.to">
        <RouterLink :to="{ path: v.to, query: query() }">{{ v.nombre }}</RouterLink>
      </li>
    </ul>
  </nav>
</template>
