<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <a class="saltar" href="#contenido">Saltar al contenido</a>
  <header class="cabecera">
    <div class="contenedor cabecera__fila">
      <RouterLink to="/" class="marca">
        <span class="marca__titulo">Convenio TransMilenio</span>
        <span class="marca__sub">Observatorio de Culturas · SCRD</span>
      </RouterLink>
      <nav aria-label="Principal">
        <RouterLink to="/validaciones">Validaciones</RouterLink>
      </nav>
    </div>
  </header>
  <main id="contenido" class="contenedor">
    <RouterView />
  </main>
  <footer class="pie">
    <div class="contenedor">
      Convenio Interadministrativo 625 de 2026 · SCRD, TRANSMILENIO S. A. e IDIPRON.
      Dirección Observatorio y Gestión del Conocimiento Cultural.
    </div>
  </footer>
</template>
