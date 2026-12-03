"""LLM service with OpenAI-compatible providers and deterministic mock fallback."""
import json
import re
from typing import Any, Dict, List

import httpx

from ..config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_PROVIDER
from ..schemas import TranslatePayload

SYSTEM_PROMPT = """你是面向中国成年学习者的英语口语教练。只输出严格 JSON，不要 Markdown 代码块，不要多余解释。
要求：
1. main.en 必须是英语母语者日常真实会说的表达，拒绝中式英语和教科书腔；
2. main.cn 是该英文的自然中文对照；
3. main.phonetic 用英式 IPA，斜杠包裹；
4. main.tip 用一句中文说明用词/语气/固定搭配，不超过 40 字；
5. alternatives 给 1-2 个同义且地道的备选，各含 en / cn；
6. 语气与难度必须符合用户选择。"""

TONE_LABELS = {
    "polite": "日常礼貌",
    "casual": "随意口语",
    "business": "正式商务",
    "slang": "地道俚语",
}

LEVEL_LABELS = {
    "general": "通用",
    "easy": "简单易懂",
    "advanced": "进阶地道",
}

MOCK_RULES: List[tuple] = [
    (
        ("累", "陪", "出去玩", "没力气"),
        {
            "main": {
                "en": "I'm really worn out today, so I don't think I can make it out with you guys.",
                "cn": "我今天真的很累，恐怕没法陪你们出去玩了。",
                "phonetic": "/aɪm ˈrɪəli wɔːn ˈaʊt təˈdeɪ səʊ aɪ dəʊnt θɪŋk aɪ kæn meɪk ɪt ˈaʊt wɪð juː ɡaɪz/",
                "tip": "worn out 表示累坏了；make it out 是“出门赴约”的口语说法。",
            },
            "alternatives": [
                {"en": "I'm beat today, so I'll have to sit this one out.", "cn": "我今天累坏了，这次就不去了。"},
                {"en": "I'm too tired to go out today, sorry guys.", "cn": "我今天太累了，没法出去，抱歉啦。"},
            ],
        },
    ),
    (
        ("靠窗", "窗边", "位置"),
        {
            "main": {
                "en": "Could we get a window seat, please?",
                "cn": "我们能坐个靠窗的位置吗？",
                "phonetic": "/kʊd wiː ɡet ə ˈwɪndəʊ siːt pliːz/",
                "tip": "请人换座位用 Could we get...? 比 I want... 更礼貌自然。",
            },
            "alternatives": [
                {"en": "Would it be possible to sit by the window?", "cn": "可以让我们坐靠窗吗？"},
                {"en": "Any chance we could grab a window table?", "cn": "有机会坐靠窗的位子吗？"},
            ],
        },
    ),
    (
        ("结账", "买单", "账单"),
        {
            "main": {
                "en": "Could I get the bill, please?",
                "cn": "麻烦结账。",
                "phonetic": "/kʊd aɪ ɡet ðə bɪl pliːz/",
                "tip": "餐厅结账比 Check, please. 更完整礼貌。",
            },
            "alternatives": [
                {"en": "Could we settle up, please?", "cn": "我们可以结账了吗？"},
                {"en": "We're ready for the check, thanks.", "cn": "我们准备好结账了，谢谢。"},
            ],
        },
    ),
    (
        ("地铁", "车站", "怎么走", "路线"),
        {
            "main": {
                "en": "Where's the nearest subway station?",
                "cn": "最近的地铁站在哪？",
                "phonetic": "/weəz ðə ˈnɪərɪst ˈsʌbweɪ ˈsteɪʃn/",
                "tip": "Where's 是 Where is 的口语缩写，问路最常用。",
            },
            "alternatives": [
                {"en": "How do I get to the nearest metro station?", "cn": "去最近的地铁站怎么走？"},
                {"en": "Is there a subway station around here?", "cn": "这附近有地铁站吗？"},
            ],
        },
    ),
    (
        ("入住", "酒店", "房间", "退房"),
        {
            "main": {
                "en": "I'd like to check in, please.",
                "cn": "我想办理入住。",
                "phonetic": "/aɪd laɪk tə tʃek ɪn pliːz/",
                "tip": "check in 是酒店入住固定说法，I'd like to 更礼貌。",
            },
            "alternatives": [
                {"en": "I have a reservation under the name Li.", "cn": "我用李的名字订了房。"},
                {"en": "Could I check in a little early?", "cn": "我可以提前一点入住吗？"},
            ],
        },
    ),
    (
        ("打折", "优惠", "便宜", "价格"),
        {
            "main": {
                "en": "Is this on sale?",
                "cn": "这个打折吗？",
                "phonetic": "/ɪz ðɪs ɒn seɪl/",
                "tip": "on sale 指促销打折，不是“在售”，别和 for sale 混淆。",
            },
            "alternatives": [
                {"en": "Do you have any discounts on this?", "cn": "这个有什么折扣吗？"},
                {"en": "Is there a cheaper option?", "cn": "有更便宜的吗？"},
            ],
        },
    ),
    (
        ("预约", "订位", "改时间", "电话"),
        {
            "main": {
                "en": "Could I make an appointment for Friday?",
                "cn": "我能预约周五吗？",
                "phonetic": "/kʊd aɪ meɪk ən əˈpɔɪntmənt fə ˈfraɪdeɪ/",
                "tip": "make an appointment 是预约的固定搭配。",
            },
            "alternatives": [
                {"en": "I'd like to book a table for two at seven.", "cn": "我想订今晚七点两位。"},
                {"en": "I'm calling to reschedule my appointment.", "cn": "我打电话想改预约时间。"},
            ],
        },
    ),
    (
        ("看病", "医院", "不舒服", "头疼", "发烧"),
        {
            "main": {
                "en": "I'd like to see a doctor.",
                "cn": "我想看医生。",
                "phonetic": "/aɪd laɪk tə siː ə ˈdɒktə/",
                "tip": "see a doctor 是看病的自然说法，比 go to hospital 常用。",
            },
            "alternatives": [
                {"en": "I've had a headache since yesterday.", "cn": "我从昨天开始头疼。"},
                {"en": "I'm running a fever.", "cn": "我在发烧。"},
            ],
        },
    ),
    (
        ("会议", "邮件", "工作", "同事", "项目"),
        {
            "main": {
                "en": "Could we go over this in the meeting?",
                "cn": "我们能在会上过一下这个吗？",
                "phonetic": "/kʊd wiː ɡəʊ ˈəʊvə ðɪs ɪn ðə ˈmiːtɪŋ/",
                "tip": "go over 表示逐项过一遍，职场会议高频。",
            },
            "alternatives": [
                {"en": "I'll get back to you by tomorrow.", "cn": "我明天前回复你。"},
                {"en": "Could you cc me on that email?", "cn": "邮件能抄送我吗？"},
            ],
        },
    ),
]

DEFAULT_MOCK = {
    "main": {
        "en": "Could you help me with that, please?",
        "cn": "能麻烦你帮我一下吗？",
        "phonetic": "/kʊd juː help miː wɪð ðæt pliːz/",
        "tip": "Could you... please? 是万能礼貌请求句式，陌生场景都适用。",
    },
    "alternatives": [
        {"en": "Would you mind giving me a hand?", "cn": "你介意帮我一把吗？"},
        {"en": "Any chance you could help me out?", "cn": "能帮我个忙吗？"},
    ],
}


class LLMError(Exception):
    """Raised when the configured LLM cannot produce a usable response."""


def llm_mode() -> str:
    if LLM_PROVIDER in {"deepseek", "doubao"} and LLM_API_KEY:
        return LLM_PROVIDER
    return "mock"


def mock_result(text: str) -> Dict[str, Any]:
    for keywords, payload in MOCK_RULES:
        if any(keyword in text for keyword in keywords):
            return {**payload, "mock": True, "_hit": True}
    return {**DEFAULT_MOCK, "mock": True, "_hit": False}


def _build_messages(text: str, tone: str, level: str) -> List[Dict[str, str]]:
    user_prompt = (
        f"中文意思：{text}\n"
        f"语气：{TONE_LABELS.get(tone, tone)}\n"
        f"难度：{LEVEL_LABELS.get(level, level)}\n"
        '输出 JSON：{"main":{"en":"","cn":"","phonetic":"","tip":""},'
        '"alternatives":[{"en":"","cn":""}]}'
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def _extract_json(content: str) -> Dict[str, Any]:
    text = content.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def _provider_error(response: httpx.Response) -> str:
    """Map provider HTTP errors to actionable Chinese messages."""
    status = response.status_code
    if status == 401:
        return "LLM 密钥无效，请检查 backend/.env 中的 LLM_API_KEY"
    if status == 402:
        return "LLM 账户余额不足，请充值后再试"
    if status == 429:
        return "LLM 请求过于频繁，请稍后再试"
    if status == 404:
        return "LLM 接口地址或模型名不正确，请检查 LLM_BASE_URL 和 LLM_MODEL"
    if status == 400:
        return "LLM 不接受当前请求，请检查模型配置"
    if status >= 500:
        return "LLM 服务暂时不可用，请稍后再试"
    return f"LLM 请求失败（HTTP {status}）"


async def _chat(messages: List[Dict[str, str]]) -> str:
    url = f"{LLM_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=payload)
    if response.status_code != 200:
        raise LLMError(_provider_error(response))
    data = response.json()
    return data["choices"][0]["message"]["content"]


async def generate_expression(text: str, tone: str, level: str) -> Dict[str, Any]:
    """Return a validated translation payload; falls back to mock without a key."""
    if llm_mode() == "mock":
        result = mock_result(text)
        result.pop("_hit", None)
        return result

    messages = _build_messages(text, tone, level)
    last_error: Exception | None = None

    for attempt in range(2):
        try:
            content = await _chat(messages)
            payload = TranslatePayload.model_validate(_extract_json(content))
            alternatives = payload.alternatives[:2]
            if not alternatives:
                raise ValueError("alternatives is empty")
            result = payload.model_dump()
            result["alternatives"] = [item for item in result["alternatives"][:2]]
            result["mock"] = False
            return result
        except LLMError:
            raise
        except Exception as exc:  # noqa: BLE001 - normalize every provider failure
            last_error = exc
            messages = messages + [
                {"role": "user", "content": "上次输出不是合法 JSON。请只输出 JSON。"}
            ]

    raise LLMError("LLM request failed") from last_error
