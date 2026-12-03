<template>
  <header class="topbar">
    <div class="topbar-inner">
      <router-link to="/" class="logo">🗣️ <span>英文口语快速精通</span></router-link>
      <nav class="nav" aria-label="主导航">
        <router-link
          v-for="item in navs"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: isActive(item.path) }"
        >
          {{ item.label }}
        </router-link>
      </nav>
    </div>
  </header>
</template>

<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
const navs = [
  { path: '/', label: '地道表达' },
  { path: '/daily', label: '每日短句' },
  { path: '/categories', label: '场景分类' },
  { path: '/favorites', label: '我的收藏' }
]

function isActive(path) {
  if (path === '/') return route.path === '/'
  if (path === '/categories') return route.path.startsWith('/categories')
  return route.path === path
}
</script>
