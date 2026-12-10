<script setup>
import { onMounted, ref } from 'vue'
import { decimal, fecha, json, numero } from '../lib/datos.js'

const d = ref(null)
const error = ref('')

onMounted(async () => {
  try {
    d.value = await json('comparabilidad/comparabilidad.json')
  } catch (e) {
    error.value = e.message
  }
})

const est = (cod) => d.value.estaciones[cod]
const nombre = (p) => `${est(p.tratamiento).nombre} y ${est(p.control).nombre}`
const signo = (x) => (Math.abs(x) < 0.05 ? decimal(0) : x > 0 ? `+${decimal(x)}` : decimal(x))
const uMeses = () => d.value.universidades.por_mes
const uSinJulio = () => uMeses().filter((m) => !m.mes.endsWith('-07')).map((m) => m.media)
const uJulio = () => uMeses().find((m) => m.mes.endsWith('-07')).media

// Criterio: la proporción entre las dos estaciones se mantiene.
const MAX_VARIACION = 5 // % de una semana a otra
const MAX_TENDENCIA = 2 // % al mes, en valor absoluto

const cumple = (variacion, tendencia) => variacion < MAX_VARIACION && Math.abs(tendencia) <= MAX_TENDENCIA
const pasa = (v) => cumple(v.cv_razon_semanal_pct, v.tendencia_razon_pct_mes)

// Cada par se evalúa con todo el periodo; si no cumple ahí pero sí desde la semana del 17 de agosto, se marca con *.
const evaluacion = (p) =>
  pasa(p) ? 'todo' : pasa(p.desde_17_ago) ? 'desde' : 'no'
const desdeAgosto = (p) => evaluacion(p) === 'desde'
const comparable = (p) => evaluacion(p) !== 'no'
const valores = (p) => (desdeAgosto(p) ? p.desde_17_ago : p)
const valoresFranja = (p, fr) => p.franjas[fr][desdeAgosto(p) ? 'desde_17_ago' : 'todo']
const FRANJAS = [
  { id: 'pico', nombre: 'Hora pico' },
  { id: 'fuera_pico', nombre: 'Resto del día' },
]

// Respuesta por par, en lenguaje simple. Sale de la tabla de resultados.
const RESPUESTA = {
  '04000-09000': 'La proporción entre las dos casi no cambia de una semana a otra.',
  '09005-09001': 'La proporción entre las dos se mantiene semana a semana.',
  '02200-02300': 'La proporción entre las dos se mantiene desde el 17 de agosto.',
}
</script>

<template>
  <div v-if="error" class="estado estado--error" role="alert">No se pudieron cargar los datos: {{ error }}</div>
  <div v-else-if="!d" class="estado" role="status">Cargando…</div>

  <article v-else class="informe">
    <header>
      <p class="sobretitulo">Borrador de uso interno</p>
      <h1>¿Son comparables los pares de estaciones?</h1>
      <p class="bajada">Validaciones de TransMilenio en días hábiles, del {{ fecha(d.desde) }} al {{ fecha(d.hasta) }}.</p>
    </header>

    <table class="respuestas">
      <thead>
        <tr>
          <th scope="col">Par de estaciones</th>
          <th scope="col">¿Son comparables?</th>
          <th scope="col">Por qué</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="p in d.pares" :key="p.id">
          <th scope="row">{{ nombre(p) }}</th>
          <td>
            <span class="pildora" :class="{ 'pildora--no': !comparable(p) }">{{ comparable(p) ? 'Sí' : 'No' }}<template v-if="desdeAgosto(p)">*</template></span>
          </td>
          <td class="porque">{{ RESPUESTA[p.id] }}</td>
        </tr>
      </tbody>
    </table>
    <p class="pie-nota">
      * Desde la semana del 17 de agosto. Entre el 1 de julio y el 16 de agosto el criterio no se cumple: en la semana
      del 17 de agosto las validaciones de Alcalá aumentan de forma abrupta, de unas 20.400 a unas 23.800 por día hábil,
      sin un cambio equivalente en Calle 100. Con los datos disponibles no es posible establecer si el cambio responde a
      un subregistro de validaciones antes de esa fecha o a un cambio operativo en la estación.
    </p>

    <p class="criterio">
      No hace falta que las dos estaciones muevan la misma gente, sino que <b>se muevan juntas</b>. Un par es comparable
      si la proporción entre ellas varía menos de {{ MAX_VARIACION }} % de una semana a otra y no crece ni baja más de
      {{ MAX_TENDENCIA }} % al mes.
    </p>

    <p class="aparte">
      <b>Universidades</b> no tiene par: se compara consigo misma, antes y después. Su flujo es estable de agosto a
      noviembre ({{ numero(Math.min(...uSinJulio())) }} a {{ numero(Math.max(...uSinJulio())) }} validaciones al día);
      julio fue más bajo ({{ numero(uJulio()) }}).
    </p>

    <section>
      <h2>Ficha técnica</h2>
      <dl class="ficha">
        <dt>Fuente</dt>
        <dd>Portal de validaciones de TransMilenio (datos abiertos), componente troncal. Cada validación es una tarjeta que pasa por el lector del torniquete.</dd>
        <dt>Periodo</dt>
        <dd>{{ fecha(d.desde) }} a {{ fecha(d.hasta) }}, 153 días, todos con archivo.</dd>
        <dt>Días</dt>
        <dd>Hábiles: lunes a viernes sin festivos ({{ est(d.pares[0].tratamiento).dias_habiles }} días).</dd>
        <dt>Estaciones</dt>
        <dd>Alcalá, Calle 100, Danubio, Molinos, Portal 80, Portal Usme y Universidades.</dd>
        <dt>Calidad</dt>
        <dd>Del 1 al 21 de octubre los archivos diarios coinciden con el resumen mensual del portal en 20 de 23 estaciones; la mayor diferencia es 1,2 %.</dd>
      </dl>
    </section>

    <section>
      <h2>Indicadores</h2>
      <p class="notacion">
        T = estación de tratamiento, C = estación de control. V<sub>s</sub> = validaciones promedio de los días hábiles
        de la semana s. r<sub>s</sub> = V<sub>T,s</sub> / V<sub>C,s</sub>, la proporción entre las dos esa semana.
      </p>
      <table class="tabla indicadores">
        <thead>
          <tr>
            <th scope="col">Indicador</th>
            <th scope="col">Cómo se calcula</th>
            <th scope="col">Cómo se lee</th>
            <th scope="col">Umbral</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Variación semanal</th>
            <td><span class="formula">desviación estándar(r<sub>s</sub>) / promedio(r<sub>s</sub>) × 100</span></td>
            <td>
              Cuánto se aleja la proporción de su valor habitual de una semana a otra. Un 3 % quiere decir que, en una
              semana típica, la proporción se mueve un 3 % hacia arriba o hacia abajo. Cuanto más bajo, más juntas se
              mueven las dos estaciones.
            </td>
            <td>Menos de {{ MAX_VARIACION }} %</td>
          </tr>
          <tr>
            <th scope="row">Tendencia</th>
            <td>
              Pendiente b de <span class="formula">ln(r<sub>s</sub>) = a + b·s</span>, en % al mes:
              <span class="formula">(e<sup>b·52/12</sup> − 1) × 100</span>
            </td>
            <td>
              Si la proporción sube o baja con el tiempo. Cerca de 0: las dos estaciones crecen o decrecen al mismo
              ritmo. Positivo: la de tratamiento gana terreno cada mes frente a la de control. Negativo: lo pierde. Un
              +2 % al mes quiere decir que la proporción sube un 2 % cada mes.
            </td>
            <td>Entre −{{ MAX_TENDENCIA }} % y +{{ MAX_TENDENCIA }} % al mes</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section>
      <h2>Resultados por par</h2>
      <div class="tabla-envoltura" style="max-height: none">
        <table class="tabla resultados">
          <thead>
            <tr>
              <th scope="col">Par</th>
              <th scope="col" class="num">Variación semanal</th>
              <th scope="col" class="num">Tendencia al mes</th>
              <th scope="col">¿Comparable?</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in d.pares" :key="p.id">
              <th scope="row">{{ nombre(p) }}<template v-if="desdeAgosto(p)">*</template></th>
              <td class="num">{{ decimal(valores(p).cv_razon_semanal_pct) }} %</td>
              <td class="num">{{ signo(valores(p).tendencia_razon_pct_mes) }} %</td>
              <td>{{ comparable(p) ? 'Sí' : 'No' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="pie-nota">* Desde la semana del 17 de agosto (ver la nota de la primera tabla).</p>
    </section>

    <section>
      <h2>Hora pico y resto del día</h2>
      <p class="notacion">
        Los mismos dos indicadores, calculados aparte para la hora pico (de 5 a 9 a. m. y de 4 a 8 p. m.) y para el resto del día.
      </p>
      <div class="tabla-envoltura" style="max-height: none">
        <table class="tabla resultados">
          <thead>
            <tr>
              <th scope="col">Par</th>
              <th scope="col">Franja</th>
              <th scope="col" class="num">Variación semanal</th>
              <th scope="col" class="num">Tendencia al mes</th>
              <th scope="col">¿Se mantiene?</th>
            </tr>
          </thead>
          <tbody>
            <template v-for="p in d.pares" :key="p.id">
              <tr v-for="(fr, k) in FRANJAS" :key="fr.id" :class="{ 'sin-linea': k === 0 }">
                <th v-if="k === 0" scope="row" rowspan="2">{{ nombre(p) }}<template v-if="desdeAgosto(p)">*</template></th>
                <td>{{ fr.nombre }}</td>
                <td class="num">{{ decimal(valoresFranja(p, fr.id).cv_razon_semanal_pct) }} %</td>
                <td class="num">{{ signo(valoresFranja(p, fr.id).tendencia_razon_pct_mes) }} %</td>
                <td>{{ cumple(valoresFranja(p, fr.id).cv_razon_semanal_pct, valoresFranja(p, fr.id).tendencia_razon_pct_mes) ? 'Sí' : 'No' }}</td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
      <p class="pie-nota">* Desde la semana del 17 de agosto.</p>
    </section>
  </article>
</template>

<style scoped>
.informe { max-width: 820px; margin: 0 auto; padding-top: 2rem; }
.sobretitulo { font-size: 0.75rem; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--tm-azul); margin: 0; }
h1 { font-size: 2rem; font-weight: 800; margin: 0.25rem 0 0.25rem; letter-spacing: -0.01em; }
.bajada { color: var(--texto-2); }
section { margin-top: 2.75rem; }
h2 { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; margin-bottom: 0.75rem; }

.respuestas { margin-top: 2rem; border-top: 2px solid var(--texto); }
.respuestas thead th { position: static; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--texto-2); background: none; }
.respuestas tbody th { font-weight: 700; color: var(--texto); white-space: nowrap; }
.respuestas td, .respuestas th { padding: 0.9rem 0.75rem 0.9rem 0; vertical-align: middle; text-align: left; }
.respuestas tbody tr:hover { background: none; }
.porque { color: var(--texto-2); font-size: 0.95rem; }
.pildora {
  display: inline-block; white-space: nowrap; font-weight: 700; font-size: 0.9rem;
  padding: 0.2rem 0.85rem; border-radius: 999px; background: var(--tm-amarillo); color: #000; border: 1.5px solid var(--tm-amarillo);
}
.aparte { margin-top: 1.25rem; font-size: 0.95rem; }
.pildora--no { background: transparent; color: var(--texto); border-color: var(--texto); }
.pie-nota { margin-top: 0.6rem; font-size: 0.8rem; color: var(--texto-2); }
.resultados tr.sin-linea td { border-bottom-color: transparent; }

.criterio { margin-top: 1.25rem; font-size: 0.95rem; }

.ficha { display: grid; grid-template-columns: 7rem 1fr; gap: 0.5rem 1rem; margin: 0; font-size: 0.95rem; }
.ficha dt { color: var(--texto-2); }
.ficha dd { margin: 0; }

.notacion { font-size: 0.85rem; color: var(--texto-2); }
.tabla { border-top: 2px solid var(--texto); }
.tabla th, .tabla td { vertical-align: top; background: none; padding: 0.8rem 0.75rem 0.8rem 0; }
.tabla thead th { position: static; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; color: var(--texto-2); }
.tabla tbody th { font-weight: 700; color: var(--texto); }
.tabla .num { text-align: right; }
.formula { font-family: ui-monospace, 'SF Mono', Menlo, monospace; font-size: 0.85rem; white-space: nowrap; }
.tenue { color: var(--texto-2); }
.indicadores { table-layout: fixed; }
.indicadores th:nth-child(1) { width: 7.5rem; }
.indicadores th:nth-child(2) { width: 30%; }
.indicadores th:nth-child(4) { width: 7.5rem; }
.indicadores .formula { white-space: normal; }
.indicadores td:nth-child(3) { color: var(--texto-2); }
.resultados tbody th { white-space: nowrap; }
.resultados td:last-child { font-weight: 700; padding-left: 1rem; }
.informe tbody tr { cursor: default; }
.informe tbody tr:hover td, .informe tbody tr:hover th { background: none; }
</style>
