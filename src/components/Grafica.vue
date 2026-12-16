<script setup>
// Envoltura mínima de Highcharts: toma los colores del CSS (claro u oscuro) y se
// vuelve a dibujar cuando cambian las opciones o el modo del sistema.
import Highcharts from 'highcharts'
import 'highcharts/modules/heatmap'
import 'highcharts/modules/sankey'
import 'highcharts/modules/accessibility'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  opciones: { type: Object, required: true },
  alto: { type: Number, default: 320 },
  descripcion: { type: String, default: '' },
})

const el = ref(null)
let grafica = null
const oscuro = window.matchMedia('(prefers-color-scheme: dark)')

// Sin esto Highcharts borra el viewBox de los logos que van en los rótulos.
Highcharts.AST.allowedAttributes.push('viewBox')

Highcharts.setOptions({
  lang: {
    decimalPoint: ',',
    thousandsSep: '.',
    numericSymbols: null,
    months: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
    shortMonths: ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
    weekdays: ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'],
  },
})

function tema() {
  const css = getComputedStyle(document.documentElement)
  const v = (n) => css.getPropertyValue(n).trim()
  const eje = {
    lineColor: v('--borde'),
    tickColor: v('--borde'),
    gridLineColor: v('--rejilla'),
    labels: { style: { color: v('--texto-2'), fontSize: '12px' } },
    title: { style: { color: v('--texto-2') } },
  }
  return {
    colors: [1, 2, 3, 4, 5, 6, 7, 8].map((i) => v(`--serie-${i}`)),
    chart: { backgroundColor: 'transparent', style: { fontFamily: 'inherit' }, spacing: [8, 8, 8, 8] },
    title: { text: null },
    credits: { enabled: false },
    legend: { itemStyle: { color: v('--texto'), fontWeight: '500' }, itemHoverStyle: { color: v('--texto') } },
    tooltip: {
      backgroundColor: v('--superficie'),
      borderColor: v('--borde'),
      style: { color: v('--texto') },
      shadow: false,
    },
    xAxis: eje,
    yAxis: eje,
    plotOptions: { series: { animation: false } },
  }
}

function dibujar() {
  if (grafica) grafica.destroy()
  const opciones = Highcharts.merge(tema(), props.opciones, {
    chart: { height: props.alto },
    accessibility: { description: props.descripcion },
  })
  grafica = Highcharts.chart(el.value, opciones)
}

onMounted(() => {
  dibujar()
  oscuro.addEventListener('change', dibujar)
})
onBeforeUnmount(() => {
  oscuro.removeEventListener('change', dibujar)
  grafica?.destroy()
})
watch(() => props.opciones, dibujar, { deep: true })
</script>

<template>
  <div ref="el" />
</template>
