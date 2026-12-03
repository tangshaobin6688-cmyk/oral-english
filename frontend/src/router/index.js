import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'translate',
    component: () => import('@/views/TranslateView.vue')
  },
  {
    path: '/daily',
    name: 'daily',
    component: () => import('@/views/DailyView.vue')
  },
  {
    path: '/categories',
    name: 'categories',
    component: () => import('@/views/CategoriesView.vue')
  },
  {
    path: '/categories/:key',
    name: 'category-detail',
    component: () => import('@/views/CategoryDetailView.vue')
  },
  {
    path: '/favorites',
    name: 'favorites',
    component: () => import('@/views/FavoritesView.vue')
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  }
})

export default router
