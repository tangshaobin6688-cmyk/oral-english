<template>
  <AppHeader />
  <main class="app-container">
    <router-view />
  </main>
</template>

<script setup>
import { onMounted } from 'vue'
import AppHeader from '@/components/AppHeader.vue'
import { useFavorites } from '@/composables/useFavorites'

const { load } = useFavorites()

onMounted(() => {
  load().catch(() => {})
})
</script>
