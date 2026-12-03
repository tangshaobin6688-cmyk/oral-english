<template>
  <section class="page">
    <div class="favorites-head">
      <h1 class="page-title">我的收藏</h1>
      <span v-if="state.items.length" class="tag">{{ state.items.length }} 句</span>
    </div>

    <div v-loading="state.loading" class="card favorites-card">
      <template v-if="error">
        <EmptyState icon="😕" :text="error">
          <el-button type="primary" plain @click="load(true)">重新加载</el-button>
        </EmptyState>
      </template>
      <template v-else-if="state.items.length">
        <div
          v-for="item in state.items"
          :key="item.id"
          class="fav-row"
        >
          <div class="fav-main">
            <div class="sentence-en">{{ item.en }}</div>
            <div class="sentence-cn">{{ item.cn }}</div>
            <div class="fav-time">收藏于 {{ item.created_at }}</div>
          </div>
          <div class="fav-actions">
            <PlayBar :text="item.en" />
            <el-button type="danger" plain @click="removeItem(item)">删除</el-button>
          </div>
        </div>
      </template>
      <EmptyState
        v-else-if="!state.loading"
        icon="⭐"
        text="还没有收藏，去「地道表达」或「每日短句」点 ☆ 收藏喜欢的句子。"
      />
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import PlayBar from '@/components/PlayBar.vue'
import EmptyState from '@/components/EmptyState.vue'
import { useFavorites } from '@/composables/useFavorites'

const { state, load, remove } = useFavorites()
const error = ref('')

async function fetchFavorites() {
  error.value = ''
  try {
    await load(true)
  } catch (err) {
    error.value = err.message
  }
}

async function removeItem(item) {
  try {
    await remove(item.id)
  } catch (err) {
    ElMessage.error(err.message)
  }
}

onMounted(fetchFavorites)
</script>
