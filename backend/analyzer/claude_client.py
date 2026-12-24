"""Claude 호출은 모두 여기를 지난다. 재시도, 잘린 응답 감지, 사용량 기록을 한 곳에서 처리한다."""

import os
import time
from contextlib import contextmanager
from contextvars import ContextVar

MODEL_NAME = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")

# 모델별 100만 토큰당 (입력, 출력) 달러. 모르는 모델은 비용 상한이 뚫리지 않도록 가장 비싼 값으로 계산한다.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),  # 프롬프트 10만 토큰 이하
    "claude-haiku-4-5-20251001": (1.00, 5.00),
}
FALLBACK_PRICE = (10.00, 50.00)

_hooks: ContextVar[tuple] = ContextVar("claude_hooks", default=(None, None))


class TruncatedResponse(RuntimeError):
    """출력이 max_tokens에서 잘렸다. 반쪽짜리 JSON을 성공으로 취급하지 않는다."""


def cost_usd(model, input_tokens, output_tokens):
    price_in, price_out = PRICES.get(model, FALLBACK_PRICE)
    if model == "claude-haiku-5-5" and input_tokens > 100_000:
        price_in, price_out = price_in * 5, price_out * 5
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


@contextmanager
def observe(before, after):
    """before(stage)는 호출 직전, after(dict)는 호출 직후에 불린다."""
    token = _hooks.set((before, after))
    try:
        yield
    finally:
        _hooks.reset(token)


def get_client():
    from anthropic import Anthropic

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY가 없습니다. .env 파일을 확인해주세요.")
    return Anthropic(max_retries=4, timeout=90)


def ask_claude(prompt, system_prompt=None, max_tokens=1024, stage="unknown"):
    before, after = _hooks.get()
    if before:
        before(stage)

    request = {"model": MODEL_NAME, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}
    if system_prompt:
        request["system"] = system_prompt

    record = {"stage": stage, "model": MODEL_NAME, "input_tokens": 0, "output_tokens": 0, "error": None}
    started = time.monotonic()
    try:
        response = get_client().messages.create(**request)
        record["input_tokens"] = response.usage.input_tokens
        record["output_tokens"] = response.usage.output_tokens
        if response.stop_reason == "max_tokens":
            raise TruncatedResponse(f"{stage}: 응답이 {max_tokens} 토큰에서 잘렸습니다.")
        return "\n".join(b.text for b in response.content if getattr(b, "type", None) == "text")
    except Exception as error:
        record["error"] = type(error).__name__
        raise
    finally:
        record["latency_ms"] = round((time.monotonic() - started) * 1000)
        record["cost_usd"] = cost_usd(MODEL_NAME, record["input_tokens"], record["output_tokens"])
        if after:
            after(record)
