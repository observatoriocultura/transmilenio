import { createRouter, createWebHistory } from 'vue-router'
import Inicio from './views/Inicio.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'inicio', component: Inicio, meta: { titulo: 'Inicio' } },
    {
      path: '/validaciones',
      name: 'validaciones',
      component: () => import('./views/Validaciones.vue'),
      meta: { titulo: 'Validaciones por estación' },
    },
    {
      path: '/validaciones/resumen',
      name: 'resumen',
      component: () => import('./views/Resumen.vue'),
      meta: { titulo: 'Validaciones: resumen', ancho: true },
    },
    {
      path: '/validaciones/comparar',
      name: 'comparar',
      component: () => import('./views/Comparar.vue'),
      meta: { titulo: 'Validaciones: comparar estaciones', ancho: true },
    },
    {
      path: '/validaciones/encuesta',
      name: 'encuesta',
      component: () => import('./views/Encuesta.vue'),
      meta: { titulo: 'Validaciones y encuesta 2025', ancho: true },
    },
    {
      path: '/comparabilidad',
      name: 'comparabilidad',
      component: () => import('./views/Comparabilidad.vue'),
      meta: { titulo: 'Comparabilidad de los pares' },
    },
    {
      path: '/redes',
      name: 'redes',
      component: () => import('./views/Redes.vue'),
      meta: { titulo: 'Escucha social en redes' },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: (to, from) => (to.path === from.path ? false : { top: 0 }),
})

router.afterEach((to) => {
  document.title = `${to.meta.titulo} · Convenio TransMilenio`
})

export default router
