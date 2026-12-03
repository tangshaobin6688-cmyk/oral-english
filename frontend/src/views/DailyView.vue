<template>
  <section class="page">
    <h1 class="page-title">每日实用短句 · 衣食住行</h1>

    <div class="day-banner">
      <div class="date">📅 今日 · {{ displayDate }}（每天更新 5 句）</div>
      <h3>把今天的 5 句练熟，明天就能用</h3>
    </div>

    <div v-loading="loading" class="daily-list">
      <template v-if="error">
        <EmptyState icon="😕" :text="error">
          <el-button type="primary" plain @click="load">重新加载</el-button>
        </EmptyState>
      </template>
      <template v-else-if="!loading && sentences.length">
        <SentenceCard
          v-for="sentence in sentences"
          :key="sentence.id"
          :sentence="sentence"
          show-tip
        />
      </template>
      <EmptyState
        v-else-if="!loading"
        icon="📭"
        text="今天的短句还没准备好，请稍后再试"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '@/api'
import SentenceCard from '@/components/SentenceCard.vue'
import EmptyState from '@/components/EmptyState.vue'

const loading = ref(false)
const error = ref('')
const date = ref('')
const sentences = ref([])

const displayDate = computed(() => {
  if (date.value) return date.value.replaceAll('-', '/')
  return new Date().toISOString().slice(0, 10).replaceAll('-', '/')
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await api.daily()
    date.value = data.date
    sentences.value = data.sentences
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>
