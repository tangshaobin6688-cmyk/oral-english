import axios from 'axios'

// 始终走同域 /api：本地由 Vite 代理转发，线上由 Pages Functions 转发，
// 避免直连 workers.dev 在部分网络被 DNS 污染。
const client = axios.create({
  baseURL: '/api',
  timeout: 35000
})

const DEVICE_KEY = 'oral_english_device_id'
let memoryDeviceId = ''

function createDeviceId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `dev-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`
}

function getDeviceId() {
  try {
    let id = localStorage.getItem(DEVICE_KEY)
    if (!id) {
      id = createDeviceId()
      localStorage.setItem(DEVICE_KEY, id)
    }
    return id
  } catch (error) {
    if (!memoryDeviceId) memoryDeviceId = createDeviceId()
    return memoryDeviceId
  }
}

client.interceptors.request.use((config) => {
  config.headers = config.headers || {}
  config.headers['X-Device-Id'] = getDeviceId()
  return config
})

client.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const detail = error.response?.data?.detail
    let message = '网络请求失败，请稍后重试'
    if (typeof detail === 'string') {
      message = detail
    } else if (Array.isArray(detail) && detail.length) {
      message = detail[0]?.msg || message
    } else if (error.code === 'ECONNABORTED') {
      message = '请求超时，请稍后重试'
    } else if (!error.response) {
      message = '无法连接后端服务，请确认服务已启动'
    }
    return Promise.reject(new Error(message))
  }
)

export default {
  health: () => client.get('/health'),
  daily: () => client.get('/daily'),
  categories: () => client.get('/categories'),
  sentences: (params) => client.get('/sentences', { params }),
  translate: (payload) => client.post('/translate', payload),
  favorites: () => client.get('/favorites'),
  addFavorite: (payload) => client.post('/favorites', payload),
  removeFavorite: (id) => client.delete(`/favorites/${id}`)
}
