"""DeepSeek 接入层：把一次失败的判题结果解释成学生看得懂的提示。

为什么单独成模块
----------------
1. **可测**：网络调用被收在 :func:`explain` 一个入口里，测试用 ``httpx.MockTransport``
   注入假响应，不依赖任何真实密钥（见 ``backend/tests/test_ai_tutor.py``）。
2. **可关**：没有配置 ``DEEPSEEK_API_KEY`` 时直接抛 :class:`AiNotConfigured`，
   由 API 层翻译成 503，判题主流程完全不受影响 —— AI 只是锦上添花，不能成为单点故障。
3. **不泄密**：错误信息只带状态码与上游返回的短片段，任何情况下都不会把 key 写进日志或响应。

接口约定（DeepSeek 兼容 OpenAI 的 ``/chat/completions``）：
    POST {base_url}/chat/completions
    Authorization: Bearer <key>
    {"model": "deepseek-chat", "messages": [...], "temperature": 0.2, "stream": false}
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from ..core.config import get_deepseek_config
from ..schemas import EvaluationCheck

logger = logging.getLogger(__name__)

# 送进模型的上下文上限：一份作业源码正常只有几 KB，截断只为防住异常大的提交把
# prompt 撑爆（token 费用与超时都与长度直接相关）。
MAX_CODE_CHARS = 4000
MAX_STDERR_CHARS = 1500
MAX_CHECKS = 8

SYSTEM_PROMPT = (
    "你是一名计算机网络课程的助教，正在帮学生排查一个 Socket 编程练习的运行失败。"
    "请用中文回答，控制在 200 字以内，包含三部分："
    "1) 最可能的错误原因；2) 学生应该检查的具体位置（引用报错里的行号或变量名）；"
    "3) 一条可执行的下一步操作。"
    "不要直接给出完整答案代码，不要复述题目，不要编造没有出现在信息里的报错。"
)


class AiNotConfigured(RuntimeError):
    """没有配置 DEEPSEEK_API_KEY，AI 讲解功能不可用。"""


class AiUpstreamError(RuntimeError):
    """调用 DeepSeek 失败（网络异常 / 非 200 / 响应结构不符合预期）。"""


@dataclass
class AiReply:
    """一次成功的讲解：正文 + 用量（用量用于在报告里佐证真实调用过）。"""

    text: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


def _truncate(text: str, limit: int) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n…（已截断，原始长度 {len(text)} 字符）"


def build_messages(
    *,
    lab_title: str,
    summary: str,
    checks: list[EvaluationCheck],
    stderr: str,
    code: str,
) -> list[dict[str, str]]:
    """拼出送给 DeepSeek 的 messages。纯函数，便于单测断言内容是否合理。"""
    lines: list[str] = [f"练习：{lab_title or '（未知）'}", f"判题结论：{summary or '（无）'}"]

    if checks:
        lines.append("逐项校验：")
        for check in checks[:MAX_CHECKS]:
            flag = "通过" if check.passed else "未通过"
            lines.append(f"- [{flag}] {check.name}：{check.detail}")

    if stderr.strip():
        lines.append("程序标准错误输出（stderr）：")
        lines.append("```")
        lines.append(_truncate(stderr, MAX_STDERR_CHARS))
        lines.append("```")

    lines.append("学生提交的代码：")
    lines.append("```python")
    lines.append(_truncate(code, MAX_CODE_CHARS))
    lines.append("```")

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(lines)},
    ]


async def explain(
    *,
    lab_title: str,
    summary: str,
    checks: list[EvaluationCheck],
    stderr: str,
    code: str,
    transport: httpx.AsyncBaseTransport | None = None,
) -> AiReply:
    """调用 DeepSeek 解释一次失败。

    :raises AiNotConfigured: 未配置 API Key
    :raises AiUpstreamError: 网络错误、非 200 或响应缺少 ``choices[0].message.content``
    """
    config = get_deepseek_config()
    if config is None:
        raise AiNotConfigured("未配置 DEEPSEEK_API_KEY，AI 讲解不可用")

    payload = {
        "model": config.model,
        "messages": build_messages(
            lab_title=lab_title, summary=summary, checks=checks, stderr=stderr, code=code
        ),
        "temperature": 0.2,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {config.api_key}", "Content-Type": "application/json"}
    url = f"{config.base_url}/chat/completions"

    try:
        # trust_env=False：与判题侧同一个坑（见 evaluator._request_with_retry）——
        # httpx 解析本机 NO_PROXY 里的 "[::1]" 会直接抛 InvalidURL。
        async with httpx.AsyncClient(
            timeout=config.timeout, transport=transport, trust_env=False
        ) as client:
            resp = await client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise AiUpstreamError(f"连接 DeepSeek 失败：{type(exc).__name__}") from exc

    if resp.status_code != 200:
        # 只回传很短的响应片段，防止把上游返回里可能存在的敏感内容整段转给前端。
        snippet = resp.text[:200].replace("\n", " ")
        raise AiUpstreamError(f"DeepSeek 返回 {resp.status_code}：{snippet}")

    try:
        data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage") or {}
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
        raise AiUpstreamError("DeepSeek 返回的结构无法解析") from exc

    if not text:
        raise AiUpstreamError("DeepSeek 返回了空内容")

    return AiReply(
        text=text,
        model=str(data.get("model") or config.model),
        prompt_tokens=int(usage.get("prompt_tokens") or 0),
        completion_tokens=int(usage.get("completion_tokens") or 0),
    )
