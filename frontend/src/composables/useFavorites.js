import { reactive } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const state = reactive({
  items: [],
  loaded: false,
  loading: false
})

let inflight = null

async function load(force = false) {
  if (state.loading && inflight) return inflight
  if (state.loaded && !force) return state.items

  state.loading = true
  inflight = api
    .favorites()
    .then((data) => {
      state.items = data.items
      state.loaded = true
      return state.items
    })
    .finally(() => {
      state.loading = false
      inflight = null
    })
  return inflight
}

function isFavorited(en) {
  return state.items.some((item) => item.en === en)
}

async function add({ en, cn }) {
  const data = await api.addFavorite({ en, cn })
  if (data.duplicated) {
    ElMessage.info('这句已经在收藏里了')
    return data
  }
  const exists = state.items.find((item) => item.id === data.id)
  if (!exists) {
    state.items.unshift({
      id: data.id,
      en: data.en,
      cn: data.cn,
      created_at: data.created_at
    })
  }
  ElMessage.success('已收藏')
  return data
}

async function remove(id) {
  await api.removeFavorite(id)
  state.items = state.items.filter((item) => item.id !== id)
  ElMessage.success('已删除')
}

export function useFavorites() {
  return { state, load, isFavorited, add, remove }
}
