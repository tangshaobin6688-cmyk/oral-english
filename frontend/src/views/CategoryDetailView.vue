<template>
  <section class="page">
    <button type="button" class="back-link" @click="goBack">← 返回场景分类</button>

    <div class="detail-head">
      <span class="detail-icon">{{ category?.icon }}</span>
      <div>
        <h1 class="page-title detail-title">{{ category?.name || '场景句子' }}</h1>
        <p class="muted-note">{{ total }} 句常用表达，可播放、可收藏</p>
      </div>
    </div>

    <div v-loading="loading" class="detail-list">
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
        text="这个场景还没有句子，换一个看看吧"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api'
import SentenceCard from '@/components/SentenceCard.vue'
import EmptyState from '@/components/EmptyState.vue'
import { CATEGORY_MAP } from '@/constants'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const error = ref('')
const sentences = ref([])
const total = ref(0)

const categoryKey = computed(() => String(route.params.key || ''))
const category = computed(() => CATEGORY_MAP[categoryKey.value] || null)

function goBack() {
  router.push('/categories')
}

async function load() {
  if (!category.value) {
    ElMessage.error('未知的场景分类')
    router.replace('/categories')
    return
  }
  loading.value = true
  error.value = ''
  try {
    const data = await api.sentences({
      category: categoryKey.value,
      source: 'category'
    })
    sentences.value = data.items
    total.value = data.total
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

watch(
  categoryKey,
  () => {
    sentences.value = []
    total.value = 0
    load()
  },
  { immediate: true }
)
</script>
