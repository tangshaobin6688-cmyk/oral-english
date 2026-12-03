<template>
  <div class="play-bar">
    <button
      type="button"
      class="speak-btn"
      :class="{ active: isActive('normal') }"
      aria-label="播放英文"
      @click="play('normal')"
    >
      🔊 播放英文
    </button>
    <button
      type="button"
      class="speak-btn"
      :class="{ active: isActive('slow') }"
      aria-label="慢速朗读"
      @click="play('slow')"
    >
      🔁 慢速朗读
    </button>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useSpeech } from '@/composables/useSpeech'

const props = defineProps({
  text: { type: String, required: true }
})

const { speak, isSpeaking, currentText } = useSpeech()
const mode = ref('')

function play(nextMode) {
  mode.value = nextMode
  speak(props.text, nextMode)
}

function isActive(nextMode) {
  return (
    isSpeaking.value &&
    currentText.value === props.text.trim() &&
    mode.value === nextMode
  )
}
</script>
