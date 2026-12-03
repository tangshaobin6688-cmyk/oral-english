export const CATEGORIES = [
  { key: 'food', name: '餐饮点餐', icon: '🍜', tag: '餐饮' },
  { key: 'transport', name: '交通出行', icon: '🚇', tag: '出行' },
  { key: 'shopping', name: '购物逛街', icon: '🛍️', tag: '购物' },
  { key: 'hotel', name: '酒店住宿', icon: '🏨', tag: '住宿' },
  { key: 'phone', name: '电话预约', icon: '📞', tag: '预约' },
  { key: 'greeting', name: '见面寒暄', icon: '👋', tag: '社交' },
  { key: 'work', name: '工作职场', icon: '💼', tag: '职场' },
  { key: 'medical', name: '就医看病', icon: '🏥', tag: '就医' }
]

export const CATEGORY_MAP = new Map(CATEGORIES.map((item) => [item.key, item]))
export const CATEGORY_KEYS = new Set(CATEGORY_MAP.keys())
export const DAILY_CATEGORIES = ['food', 'transport', 'shopping', 'hotel', 'greeting']

export const TONE_LABELS = {
  polite: '日常礼貌',
  casual: '随意口语',
  business: '正式商务',
  slang: '地道俚语'
}

export const LEVEL_LABELS = {
  general: '通用',
  easy: '简单易懂',
  advanced: '进阶地道'
}

export function categoryTag(key) {
  return CATEGORY_MAP.get(key)?.tag || key
}
