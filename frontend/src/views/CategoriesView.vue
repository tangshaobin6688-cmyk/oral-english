<template>
  <section class="page">
    <h1 class="page-title">按生活场景学</h1>

    <div v-loading="loading" class="category-wrapper">
      <div v-if="error" class="card">
        <EmptyState icon="😕" :text="error">
          <el-button type="primary" plain @click="load">重新加载</el-button>
        </EmptyState>
      </div>
      <div v-else class="category-grid">
        <button
          v-for="category in categories"
          :key="category.key"
          type="button"
          class="cat-card"
          @click="openCategory(category.key)"
        >
          <div class="cat-icon">{{ category.icon }}</div>
          <div class="cat-name">{{ category.name }}</div>
          <div class="cat-count">{{ category.count }} 句</div>
        </button>
      </div>
    </div>

    <div class="card">
      <p class="muted-note">
        点击分类查看该场景下的常用句，每句都可点喇叭播放、可收藏。
      </p>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'
import EmptyState from '@/components/EmptyState.vue'

const router = useRouter()
const loading = ref(false)
const error = ref('')
const categories = ref([])

async function load() {
  loading.value = true
  error.value = ''
  try {
    categories.value = await api.categories()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function openCategory(key) {
  router.push(`/categories/${key}`)
}

onMounted(load)
</script>
