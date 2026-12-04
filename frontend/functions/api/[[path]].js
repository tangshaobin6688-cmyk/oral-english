// 同域 API 代理：浏览器只访问 pages.dev，由 Pages Functions 转发到 Worker。
// 这样即使 workers.dev 在部分网络被污染/封锁，页面数据仍可正常加载。
const API_ORIGIN = 'https://oral-english-api.tangshaobin6688.workers.dev'

export async function onRequest({ request }) {
  const url = new URL(request.url)
  const target = new URL(API_ORIGIN + url.pathname + url.search)

  const headers = new Headers(request.headers)
  headers.delete('host')
  const clientIp = request.headers.get('CF-Connecting-IP')
  if (clientIp) headers.set('X-Proxy-Client-IP', clientIp)

  const init = { method: request.method, headers }
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    init.body = request.body
  }

  const upstream = await fetch(target.toString(), init)
  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: upstream.headers
  })
}
