#!/usr/bin/env node
/**
 * 上线冒烟测试：node smoke-test.mjs <站点地址>
 * 例如：node smoke-test.mjs https://oral-english-17b.pages.dev
 * 任一检查失败则退出码为 1。
 */
const base = (process.argv[2] || 'https://oral-english-17b.pages.dev').replace(/\/+$/, '')
const results = []

function record(name, ok, detail) {
  results.push({ name, ok, detail })
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? `  ${detail}` : ''}`)
}

async function get(path, options = {}) {
  const res = await fetch(base + path, {
    ...options,
    signal: AbortSignal.timeout(20000)
  })
  return res
}

async function check(name, fn) {
  try {
    await fn()
  } catch (error) {
    record(name, false, error.message)
  }
}

await check('首页可访问', async () => {
  const res = await get('/')
  const html = await res.text()
  record('首页可访问', res.ok && html.includes('<div id="app"'), `HTTP ${res.status}`)
  if (!res.ok) throw new Error('首页状态异常')
})

await check('健康检查', async () => {
  const res = await get('/api/health')
  const data = await res.json()
  const ok = res.ok && data.status === 'ok'
  record('健康检查', ok, `llm=${data.llm}`)
  if (!ok) throw new Error('health 返回异常')
  if (data.llm === 'mock') throw new Error('AI 未配置真实 provider')
})

await check('每日短句', async () => {
  const res = await get('/api/daily')
  const data = await res.json()
  const count = Array.isArray(data.sentences) ? data.sentences.length : 0
  record('每日短句', res.ok && count > 0, `${count} 句`)
  if (!count) throw new Error('每日短句为空')
})

await check('场景分类', async () => {
  const res = await get('/api/categories')
  const data = await res.json()
  const ok = res.ok && Array.isArray(data) && data.length > 0
  record('场景分类', ok, `${Array.isArray(data) ? data.length : 0} 类`)
  if (!ok) throw new Error('分类为空')
})

await check('句子列表', async () => {
  const res = await get('/api/sentences?category=food&limit=1')
  const data = await res.json()
  const ok = res.ok && data.total >= 1 && data.items.length === 1
  record('句子列表', ok, `total=${data.total}`)
  if (!ok) throw new Error('句子列表异常')
})

await check('收藏接口', async () => {
  const deviceId = `smoke-${Date.now()}`
  const res = await get('/api/favorites', { headers: { 'X-Device-Id': deviceId } })
  const data = await res.json()
  const ok = res.ok && Array.isArray(data.items) && data.total === 0
  record('收藏接口', ok, `total=${data.total}`)
  if (!ok) throw new Error('收藏接口异常')
})

await check('前端产物未直连 workers.dev', async () => {
  const html = await (await get('/')).text()
  const asset = html.match(/\/assets\/index-[A-Za-z0-9_-]+\.js/)
  if (!asset) throw new Error('未找到主 JS 产物')
  const bundle = await (await get(asset[0])).text()
  const ok = !bundle.includes('workers.dev')
  record('前端产物未直连 workers.dev', ok, asset[0])
  if (!ok) throw new Error('产物仍引用 workers.dev，请检查构建与部署')
})

const failed = results.filter((item) => !item.ok)
console.log(`\n${results.length - failed.length}/${results.length} 通过，站点：${base}`)
process.exit(failed.length ? 1 : 0)
