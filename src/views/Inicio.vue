<script setup>
import { RouterLink } from 'vue-router'
</script>

<template>
  <h1>Datos del Convenio TransMilenio</h1>
  <p class="entradilla">
    Productos de datos del Convenio Interadministrativo 625 de 2026 entre la Secretaría Distrital de Cultura,
    Recreación y Deporte (SCRD), TRANSMILENIO S. A. e IDIPRON. El convenio estudia el comportamiento, la cultura y
    las percepciones de las personas usuarias del sistema.
  </p>

  <div class="rejilla rejilla--2" style="margin-top: 1.5rem">
    <RouterLink to="/validaciones" class="tarjeta enlace-tarjeta">
      <h2>Validaciones por estación</h2>
      <p class="nota">
        Validaciones diarias, perfil por hora y tipo de tarjeta en cada estación del componente troncal, a partir de
        los datos abiertos de TransMilenio.
      </p>
    </RouterLink>
    <RouterLink to="/validaciones/resumen" class="tarjeta enlace-tarjeta">
      <h2>Tablero de validaciones</h2>
      <p class="nota">
        Validaciones por mes, hora y estación con filtros como en Power BI; comparación de estaciones y la encuesta 2025 en
        las 20 estaciones priorizadas.
      </p>
    </RouterLink>
    <RouterLink to="/redes" class="tarjeta enlace-tarjeta">
      <h2>Escucha social en redes</h2>
      <p class="nota">
        Qué publica TransMilenio en X, Instagram y TikTok, qué le responden y cómo aparece colarse en esa
        conversación, con los hitos de noviembre y diciembre de 2026.
      </p>
    </RouterLink>
  </div>
</template>

<style scoped>
.enlace-tarjeta { text-decoration: none; color: inherit; display: block; }
.enlace-tarjeta:hover { border-color: var(--acento); }
.enlace-tarjeta h2 { color: var(--acento); }
</style>
