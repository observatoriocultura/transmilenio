<script setup>
import { RouterView, useRoute } from 'vue-router'

const route = useRoute()

const logo = `${import.meta.env.BASE_URL}marca/logo-transmilenio-blanco.png`
</script>

<template>
  <a class="saltar" href="#contenido">Saltar al contenido</a>
  <header class="cabecera">
    <div class="contenedor cabecera__fila">
      <div class="marca">
        <img class="marca__logo" :src="logo" alt="TransMilenio" width="54" height="44" />
        <span class="marca__texto">
          <span class="marca__titulo">Convenio TransMilenio</span>
          <span class="marca__sub">Observatorio de Culturas · SCRD</span>
        </span>
      </div>
    </div>
  </header>
  <main id="contenido" class="contenedor" :class="{ 'contenedor--ancho': route.meta.ancho }">
    <RouterView />
  </main>
  <footer class="pie">
    <div class="contenedor">
      Convenio Interadministrativo 625 de 2026 · SCRD, TRANSMILENIO S. A. e IDIPRON.
      Dirección Observatorio y Gestión del Conocimiento Cultural.
    </div>
  </footer>
</template>
