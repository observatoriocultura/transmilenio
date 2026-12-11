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
  scrollBehavior: () => ({ top: 0 }),
})

router.afterEach((to) => {
  document.title = `${to.meta.titulo} · Convenio TransMilenio`
})

export default router
