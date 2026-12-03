<template>
  <article class="card sentence-card">
    <div class="sentence-main">
      <div class="sentence-en">
        {{ sentence.en }}
        <span v-if="tagText" class="tag">{{ tagText }}</span>
      </div>
      <div class="sentence-cn">{{ sentence.cn }}</div>
      <div v-if="sentence.phonetic" class="phonetic">{{ sentence.phonetic }}</div>
      <div v-if="showTip && sentence.tip" class="sentence-tip">💡 {{ sentence.tip }}</div>
    </div>
    <div class="sentence-actions">
      <PlayBar :text="sentence.en" />
      <el-button
        class="fav-btn"
        :type="favorited ? 'success' : 'primary'"
        plain
        @click="onFavorite"
      >
        {{ favorited ? '★ 已收藏' : '☆ 收藏' }}
      </el-button>
    </div>
  </article>
</template>

<script setup>
import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import PlayBar from '@/components/PlayBar.vue'
import { useFavorites } from '@/composables/useFavorites'
import { CATEGORY_MAP } from '@/constants'

const props = defineProps({
  sentence: { type: Object, required: true },
  showTip: { type: Boolean, default: false }
})

const { isFavorited, add } = useFavorites()

const tagText = computed(
  () => props.sentence.tag || CATEGORY_MAP[props.sentence.category]?.tag || ''
)
const favorited = computed(() => isFavorited(props.sentence.en))

async function onFavorite() {
  if (favorited.value) {
    ElMessage.info('这句已经在收藏里了')
    return
  }
  try {
    await add({ en: props.sentence.en, cn: props.sentence.cn })
  } catch (error) {
    ElMessage.error(error.message)
  }
}
</script>
