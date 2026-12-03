<template>
  <section class="page">
    <h1 class="page-title">输入中文，生成地道英语口语</h1>

    <div class="card">
      <label class="field-label" for="cn-input">
        你想表达的中文意思（可写一句话或一个场景）
      </label>
      <el-input
        id="cn-input"
        v-model="form.text"
        type="textarea"
        :rows="4"
        maxlength="300"
        show-word-limit
        resize="vertical"
        placeholder="例如：我想跟服务员说，麻烦帮我换个靠窗的位置，谢谢。"
      />
      <div class="form-row">
        <el-select v-model="form.tone" class="tone-select" aria-label="语气">
          <el-option label="日常礼貌（推荐）" value="polite" />
          <el-option label="随意口语（朋友间）" value="casual" />
          <el-option label="正式商务" value="business" />
          <el-option label="地道俚语 / 母语感" value="slang" />
        </el-select>
        <el-select v-model="form.level" class="level-select" aria-label="难度">
          <el-option label="通用难度" value="general" />
          <el-option label="简单易懂" value="easy" />
          <el-option label="进阶地道" value="advanced" />
        </el-select>
        <el-button
          class="generate-btn"
          type="primary"
          size="large"
          :loading="loading"
          @click="generate"
        >
          ✨ 生成地道表达
        </el-button>
      </div>
    </div>

    <template v-if="result">
      <el-alert
        v-if="result.mock"
        class="mock-alert"
        title="当前为演示模式，配置 LLM 密钥后可生成专属表达"
        type="warning"
        :closable="false"
        show-icon
      />

      <div ref="resultCard" class="card result-card">
        <div class="result-head">
          <span class="tag">推荐说法</span>
          <PlayBar :text="result.main.en" />
        </div>
        <div v-if="result.main.phonetic" class="phonetic">{{ result.main.phonetic }}</div>
        <div class="result-en">{{ result.main.en }}</div>
        <div class="result-cn">{{ result.main.cn }}</div>
        <div class="result-actions">
          <el-button
            :type="mainFavorited ? 'success' : 'primary'"
            plain
            @click="favoriteMain"
          >
            {{ mainFavorited ? '★ 已收藏' : '⭐ 收藏' }}
          </el-button>
        </div>
        <div class="tip-box">
          <div class="tip-label">💡 为什么这么说（讲解）</div>
          <p class="tip-text">{{ result.main.tip }}</p>
        </div>
      </div>

      <div v-if="result.alternatives?.length" class="card">
        <h2 class="section-title">备选说法</h2>
        <div
          v-for="(alt, index) in result.alternatives"
          :key="`${alt.en}-${index}`"
          class="alt-row"
        >
          <div class="alt-main">
            <div class="alt-en">{{ alt.en }}</div>
            <div class="alt-cn">{{ alt.cn }}</div>
          </div>
          <button
            type="button"
            class="speak-btn compact"
            aria-label="播放备选说法"
            @click="speak(alt.en)"
          >
            🔊
          </button>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, nextTick, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'
import PlayBar from '@/components/PlayBar.vue'
import { useFavorites } from '@/composables/useFavorites'
import { useSpeech } from '@/composables/useSpeech'

const form = reactive({
  text: '',
  tone: 'polite',
  level: 'general'
})
const loading = ref(false)
const result = ref(null)
const resultCard = ref(null)

const { speak } = useSpeech()
const { isFavorited, add } = useFavorites()

const mainFavorited = computed(() =>
  result.value ? isFavorited(result.value.main.en) : false
)

async function generate() {
  if (!form.text.trim()) {
    ElMessage.warning('请先输入你想表达的中文')
    return
  }
  loading.value = true
  try {
    result.value = await api.translate({
      text: form.text.trim(),
      tone: form.tone,
      level: form.level
    })
    await nextTick()
    resultCard.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

async function favoriteMain() {
  if (!result.value) return
  if (mainFavorited.value) {
    ElMessage.info('这句已经在收藏里了')
    return
  }
  try {
    await add({ en: result.value.main.en, cn: result.value.main.cn })
  } catch (error) {
    ElMessage.error(error.message)
  }
}
</script>
