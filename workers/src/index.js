import {
  CATEGORIES,
  CATEGORY_KEYS,
  DAILY_CATEGORIES,
  LEVEL_LABELS,
  TONE_LABELS,
  categoryTag
} from './constants.js'
import { LLMError, generateExpression, llmMode } from './deepseek.js'

const DEVICE_ID_PATTERN = /^[A-Za-z0-9_-]{8,64}$/
const VALID_SOURCES = new Set(['daily', 'category', 'ai'])
const DAILY_EPOCH_UTC = Date.UTC(2026, 0, 1)

class HttpError extends Error {
  constructor(status, detail) {
    super(detail)
    this.status = status
  }
}

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8' }
  })
}

function fail(status, detail) {
  throw new HttpError(status, detail)
}

function isOriginAllowed(origin, env) {
  if (!origin) return false
  const configured = (env.ALLOWED_ORIGINS || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
  if (configured.includes(origin)) return true

  const pagesDomain = env.PAGES_PROJECT_DOMAIN
  if (!pagesDomain) return false
  try {
    const url = new URL(origin)
    return url.protocol === 'https:' &&
      (url.hostname === pagesDomain || url.hostname.endsWith(`.${pagesDomain}`))
  } catch {
    return false
  }
}

function withCors(response, request, env) {
  const origin = request.headers.get('Origin') || ''
  const headers = new Headers(response.headers)
  headers.set('Vary', 'Origin')
  if (isOriginAllowed(origin, env)) {
    headers.set('Access-Control-Allow-Origin', origin)
    headers.set('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
    headers.set('Access-Control-Allow-Headers', 'Content-Type, X-Device-Id')
    headers.set('Access-Control-Max-Age', '86400')
  }
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers })
}

async function readJson(request) {
  let body
  try {
    body = await request.json()
  } catch {
    fail(400, '请求体必须是合法 JSON')
  }
  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    fail(422, '请求体必须是 JSON 对象')
  }
  return body
}

function validatedText(value, field, maxLength, required = true) {
  if (value === undefined && !required) return ''
  if (typeof value !== 'string') fail(422, `${field} 必须是字符串`)
  const text = value.trim()
  if (required && !text) fail(422, `${field} 不能为空`)
  if (text.length > maxLength) fail(422, `${field} 不能超过 ${maxLength} 个字符`)
  return text
}

function deviceId(request) {
  const value = request.headers.get('X-Device-Id')?.trim() || 'anonymous'
  if (!DEVICE_ID_PATTERN.test(value)) fail(400, '设备标识无效')
  return value
}

function sentenceOut(row) {
  return {
    id: row.id,
    category: row.category,
    en: row.en,
    cn: row.cn,
    phonetic: row.phonetic || '',
    tip: row.tip || '',
    source: row.source,
    tag: categoryTag(row.category)
  }
}

function favoriteOut(row, duplicated = false) {
  return {
    id: row.id,
    en: row.en,
    cn: row.cn,
    created_at: row.created_at,
    duplicated
  }
}

function shanghaiDate() {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: 'Asia/Shanghai',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  }).formatToParts(new Date())
  const values = Object.fromEntries(parts.map((part) => [part.type, part.value]))
  const year = Number(values.year)
  const month = Number(values.month)
  const day = Number(values.day)
  return {
    text: `${values.year}-${values.month}-${values.day}`,
    dayIndex: Math.floor((Date.UTC(year, month - 1, day) - DAILY_EPOCH_UTC) / 86400000)
  }
}

async function daily(env) {
  const { results } = await env.DB.prepare(
    "SELECT * FROM sentences WHERE source = 'daily' ORDER BY id"
  ).all()
  const date = shanghaiDate()
  const sentences = []
  for (const category of DAILY_CATEGORIES) {
    const rows = results.filter((row) => row.category === category)
    if (rows.length) sentences.push(sentenceOut(rows[date.dayIndex % rows.length]))
  }
  return json({ date: date.text, sentences })
}

async function categories(env) {
  const { results } = await env.DB.prepare(
    "SELECT category, COUNT(id) AS count FROM sentences WHERE source = 'category' GROUP BY category"
  ).all()
  const counts = new Map(results.map((row) => [row.category, Number(row.count)]))
  return json(CATEGORIES.map((item) => ({ ...item, count: counts.get(item.key) || 0 })))
}

async function sentences(env, url) {
  const category = url.searchParams.get('category') || ''
  const source = url.searchParams.get('source') ?? 'category'
  const limitText = url.searchParams.get('limit') ?? '50'
  if (category && !CATEGORY_KEYS.has(category)) fail(400, '未知的场景分类')
  if (!VALID_SOURCES.has(source)) fail(400, '未知的句子来源')
  if (!/^\d+$/.test(limitText)) fail(422, 'limit 必须是整数')
  const limit = Number(limitText)
  if (limit < 1 || limit > 100) fail(422, 'limit 必须在 1 到 100 之间')

  const conditions = ['source = ?']
  const bindings = [source]
  if (category) {
    conditions.push('category = ?')
    bindings.push(category)
  }
  const where = conditions.join(' AND ')
  const totalRow = await env.DB.prepare(
    `SELECT COUNT(id) AS total FROM sentences WHERE ${where}`
  ).bind(...bindings).first()
  const { results } = await env.DB.prepare(
    `SELECT * FROM sentences WHERE ${where} ORDER BY id LIMIT ?`
  ).bind(...bindings, limit).all()
  return json({ total: Number(totalRow?.total || 0), items: results.map(sentenceOut) })
}

async function translate(request, env) {
  const body = await readJson(request)
  const text = validatedText(body.text, 'text', 300)
  const tone = body.tone ?? 'polite'
  const level = body.level ?? 'general'
  if (!Object.hasOwn(TONE_LABELS, tone)) fail(422, '未知的语气')
  if (!Object.hasOwn(LEVEL_LABELS, level)) fail(422, '未知的难度')

  const ip =
    request.headers.get('X-Proxy-Client-IP') ||
    request.headers.get('CF-Connecting-IP') ||
    'unknown'
  const { success } = await env.TRANSLATE_RATE_LIMITER.limit({ key: ip })
  if (!success) fail(429, '请求过于频繁，请稍后再试')

  try {
    return json(await generateExpression(env, text, tone, level))
  } catch (error) {
    if (error instanceof LLMError) fail(502, error.message || '生成失败，请稍后重试')
    throw error
  }
}

async function listFavorites(request, env) {
  const id = deviceId(request)
  const { results } = await env.DB.prepare(
    'SELECT * FROM favorites WHERE device_id = ? ORDER BY created_at DESC, id DESC'
  ).bind(id).all()
  return json({ total: results.length, items: results.map((row) => favoriteOut(row)) })
}

async function createFavorite(request, env) {
  const id = deviceId(request)
  const body = await readJson(request)
  const en = validatedText(body.en, 'en', 300)
  const cn = validatedText(body.cn, 'cn', 500, false)

  const inserted = await env.DB.prepare(
    `INSERT INTO favorites (device_id, en, cn) VALUES (?, ?, ?)
     ON CONFLICT(device_id, en) DO NOTHING
     RETURNING id, en, cn, created_at`
  ).bind(id, en, cn).first()
  if (inserted) return json(favoriteOut(inserted), 201)

  const existing = await env.DB.prepare(
    'SELECT id, en, cn, created_at FROM favorites WHERE device_id = ? AND en = ?'
  ).bind(id, en).first()
  if (!existing) fail(500, '收藏失败，请稍后重试')
  return json(favoriteOut(existing, true), 200)
}

async function deleteFavorite(request, env, idText) {
  const device = deviceId(request)
  if (!/^[1-9]\d*$/.test(idText)) fail(422, '收藏 ID 无效')
  const deleted = await env.DB.prepare(
    'DELETE FROM favorites WHERE id = ? AND device_id = ? RETURNING id'
  ).bind(Number(idText), device).first()
  if (!deleted) fail(404, '收藏不存在')
  return new Response(null, { status: 204 })
}

async function route(request, env) {
  const url = new URL(request.url)
  const path = url.pathname.replace(/\/+$/, '') || '/'
  const method = request.method

  if (path === '/api/health' && method === 'GET') {
    return json({ status: 'ok', llm: llmMode(env) })
  }
  if (path === '/api/daily' && method === 'GET') return daily(env)
  if (path === '/api/categories' && method === 'GET') return categories(env)
  if (path === '/api/sentences' && method === 'GET') return sentences(env, url)
  if (path === '/api/translate' && method === 'POST') return translate(request, env)
  if (path === '/api/favorites' && method === 'GET') return listFavorites(request, env)
  if (path === '/api/favorites' && method === 'POST') return createFavorite(request, env)
  if (path.startsWith('/api/favorites/') && method === 'DELETE') {
    return deleteFavorite(request, env, path.slice('/api/favorites/'.length))
  }
  if (path === '/api/tts' && method === 'GET') {
    fail(501, 'TTS service not implemented; use browser speechSynthesis')
  }
  fail(404, '接口不存在')
}

export default {
  async fetch(request, env) {
    let response
    try {
      response = request.method === 'OPTIONS'
        ? new Response(null, { status: 204 })
        : await route(request, env)
    } catch (error) {
      if (error instanceof HttpError) {
        response = json({ detail: error.message }, error.status)
      } else {
        console.error('Workers 请求处理失败', error)
        response = json({ detail: '服务器内部错误，请稍后重试' }, 500)
      }
    }
    return withCors(response, request, env)
  }
}
