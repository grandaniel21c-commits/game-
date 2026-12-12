"""AI 호출 헬퍼. .env의 ANTHROPIC_API_KEY / ANTHROPIC_BASE_URL을 사용합니다."""

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = "claude-haiku-5.5"
_client = anthropic.Anthropic()


def ask_ai(prompt: str, system: str | None = None, max_tokens: int = 1024) -> str:
    """프롬프트를 Claude에 보내고 응답 텍스트를 반환합니다."""
    kwargs = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    response = _client.messages.create(**kwargs)
    return "".join(block.text for block in response.content if block.type == "text")
