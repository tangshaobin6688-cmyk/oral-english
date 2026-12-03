import { LEVEL_LABELS, TONE_LABELS } from './constants.js'

const SYSTEM_PROMPT = `你是面向中国成年学习者的英语口语教练。只输出严格 JSON，不要 Markdown 代码块，不要多余解释。
要求：
1. main.en 必须是英语母语者日常真实会说的表达，拒绝中式英语和教科书腔；
2. main.cn 是该英文的自然中文对照；
3. main.phonetic 用英式 IPA，斜杠包裹；
4. main.tip 用一句中文说明用词/语气/固定搭配，不超过 40 字；
5. alternatives 给 1-2 个同义且地道的备选，各含 en / cn；
6. 语气与难度必须符合用户选择。`

export class LLMError extends Error {}

export function llmMode(env) {
  return env.LLM_PROVIDER === 'deepseek' && env.LLM_API_KEY ? 'deepseek' : 'mock'
}

function buildMessages(text, tone, level) {
  const userPrompt = `中文意思：${text}\n` +
    `语气：${TONE_LABELS[tone]}\n` +
    `难度：${LEVEL_LABELS[level]}\n` +
    '输出 JSON：{"main":{"en":"","cn":"","phonetic":"","tip":""},' +
    '"alternatives":[{"en":"","cn":""}]}'
  return [
    { role: 'system', content: SYSTEM_PROMPT },
    { role: 'user', content: userPrompt }
  ]
}

function extractJson(content) {
  const text = content
    .trim()
    .replace(/^```(?:json)?\s*/, '')
    .replace(/\s*```$/, '')
  try {
    return JSON.parse(text)
  } catch (error) {
    const start = text.indexOf('{')
    const end = text.lastIndexOf('}')
    if (start !== -1 && end > start) {
      return JSON.parse(text.slice(start, end + 1))
    }
    throw error
  }
}

function providerError(status) {
  if (status === 401) return 'LLM 密钥无效，请检查 Cloudflare Secret LLM_API_KEY'
  if (status === 402) return 'LLM 账户余额不足，请充值后再试'
  if (status === 429) return 'LLM 请求过于频繁，请稍后再试'
  if (status === 404) return 'LLM 接口地址或模型名不正确，请检查 LLM_BASE_URL 和 LLM_MODEL'
  if (status === 400) return 'LLM 不接受当前请求，请检查模型配置'
  if (status >= 500) return 'LLM 服务暂时不可用，请稍后再试'
  return `LLM 请求失败（HTTP ${status}）`
}

async function chat(env, messages) {
  const baseUrl = (env.LLM_BASE_URL || 'https://api.deepseek.com/v1').replace(/\/$/, '')
  let response
  try {
    response = await fetch(`${baseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.LLM_API_KEY}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        model: env.LLM_MODEL || 'deepseek-chat',
        messages,
        temperature: 0.7,
        stream: false
      }),
      signal: AbortSignal.timeout(25000)
    })
  } catch (error) {
    if (error?.name === 'TimeoutError' || error?.name === 'AbortError') {
      throw new LLMError('LLM 请求超时，请稍后再试')
    }
    throw new LLMError('LLM 服务连接失败，请稍后再试')
  }

  if (!response.ok) throw new LLMError(providerError(response.status))
  const data = await response.json()
  const content = data?.choices?.[0]?.message?.content
  if (typeof content !== 'string') throw new Error('LLM 响应缺少文本内容')
  return content
}

function requiredString(value, field) {
  if (typeof value !== 'string') throw new Error(`${field} 必须是字符串`)
  return value
}

function optionalString(value, field) {
  if (value === undefined) return ''
  return requiredString(value, field)
}

function validatePayload(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error('LLM 响应必须是 JSON 对象')
  }
  const main = value.main
  if (!main || typeof main !== 'object' || Array.isArray(main)) {
    throw new Error('main 必须是对象')
  }
  if (!Array.isArray(value.alternatives) || value.alternatives.length === 0) {
    throw new Error('alternatives 必须是非空数组')
  }

  const alternatives = value.alternatives.slice(0, 2).map((item) => {
    if (!item || typeof item !== 'object' || Array.isArray(item)) {
      throw new Error('备选表达必须是对象')
    }
    return {
      en: requiredString(item.en, 'alternatives.en'),
      cn: optionalString(item.cn, 'alternatives.cn')
    }
  })

  return {
    main: {
      en: requiredString(main.en, 'main.en'),
      cn: requiredString(main.cn, 'main.cn'),
      phonetic: optionalString(main.phonetic, 'main.phonetic'),
      tip: optionalString(main.tip, 'main.tip')
    },
    alternatives
  }
}

export async function generateExpression(env, text, tone, level) {
  if (!env.LLM_API_KEY) throw new LLMError('服务器尚未配置 LLM_API_KEY')

  let messages = buildMessages(text, tone, level)
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const content = await chat(env, messages)
      return { ...validatePayload(extractJson(content)), mock: false }
    } catch (error) {
      if (error instanceof LLMError) throw error
      messages = [...messages, { role: 'user', content: '上次输出不是合法 JSON。请只输出 JSON。' }]
    }
  }
  throw new LLMError('LLM 返回内容格式不正确，请稍后重试')
}
