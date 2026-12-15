<script setup>
// Logo de una red, sin el nombre al lado (sería redundante): el nombre va como texto
// alternativo y al pasar el cursor.
import { TRAZO_RED } from '../lib/redes.js'

defineProps({ red: { type: String, required: true } })
</script>

<template>
  <span class="red"><svg viewBox="0 0 24 24" fill="currentColor" role="img" :aria-label="red"><title>{{ red }}</title><path :d="TRAZO_RED[red]" /></svg></span>
</template>

<style scoped>
.red { display: inline-flex; vertical-align: -0.12em; }
svg { width: 1em; height: 1em; flex: none; }
</style>
