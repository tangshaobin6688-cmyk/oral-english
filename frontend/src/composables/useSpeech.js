import { onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

const isSpeaking = ref(false)
const currentText = ref('')

function pickEnglishVoice() {
  const voices = window.speechSynthesis.getVoices()
  return (
    voices.find((voice) => /^en[-_]US/i.test(voice.lang)) ||
    voices.find((voice) => /^en/i.test(voice.lang)) ||
    null
  )
}

export function useSpeech() {
  function speak(text, mode = 'normal') {
    if (!('speechSynthesis' in window)) {
      ElMessage.warning('当前浏览器不支持语音播放，请使用 Chrome 或 Edge')
      return
    }
    const content = (text || '').trim()
    if (!content) return

    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(content)
    utterance.lang = 'en-US'
    utterance.rate = mode === 'slow' ? 0.75 : 1
    utterance.pitch = 1
    const voice = pickEnglishVoice()
    if (voice) utterance.voice = voice

    utterance.onstart = () => {
      isSpeaking.value = true
      currentText.value = content
    }
    utterance.onend = () => {
      isSpeaking.value = false
      currentText.value = ''
    }
    utterance.onerror = () => {
      isSpeaking.value = false
      currentText.value = ''
    }
    window.speechSynthesis.speak(utterance)
  }

  function stop() {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel()
    }
    isSpeaking.value = false
    currentText.value = ''
  }

  onUnmounted(stop)

  return { speak, stop, isSpeaking, currentText }
}
