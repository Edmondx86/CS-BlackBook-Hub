"""AI 讲解接口：把判题失败的现场交给 DeepSeek，换回一段面向学生的排查提示。

设计约束
--------
- **可选功能**：没配 ``DEEPSEEK_API_KEY`` 时返回 503 并在 detail 里说清楚怎么配，
  前端据此显示「AI 讲解未启用」，判题主流程照常可用。
- **不吞错**：上游异常返回 502，detail 只含状态码与短片段，绝不回显 API Key。
- **限流**：与判题共用同一个进程内计数（:mod:`app.services.guard`），
  避免 AI 接口变成第二个可以被刷的免费算力入口。
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request

from ..core.config import API_PREFIX
from ..schemas import ErrorResponse, ExplainRequest, ExplainResponse
from ..services.ai_tutor import AiNotConfigured, AiUpstreamError, explain
from ..services.guard import RateLimited, client_ip, enter_judge, leave_judge

logger = logging.getLogger(__name__)

router = APIRouter(prefix=API_PREFIX, tags=["ai"])


@router.post(
    "/ai/explain",
    response_model=ExplainResponse,
    summary="让 DeepSeek 解释一次作业失败的原因",
    response_description="模型名 + 讲解正文 + token 用量。",
    responses={
        502: {"model": ErrorResponse, "description": "调用 DeepSeek 失败"},
        503: {"model": ErrorResponse, "description": "未配置 DEEPSEEK_API_KEY，功能未启用"},
        429: {"model": ErrorResponse, "description": "提交过于频繁或并发已满"},
    },
)
async def explain_failure(request: Request, body: ExplainRequest) -> ExplainResponse:
    """把提交源码与 stderr 送给 DeepSeek，返回一段排查提示（不落库、不回显 key）。"""
    key = f"ai:{client_ip(request.headers.get('x-forwarded-for'), request.client.host if request.client else None)}"
    try:
        await enter_judge(key)
    except RateLimited as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - 熔断/并发上限都按 503 处理
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        reply = await explain(
            lab_title=body.lab_title,
            summary=body.summary,
            checks=body.checks,
            stderr=body.stderr,
            code=body.code,
        )
    except AiNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AiUpstreamError as exc:
        logger.warning("AI 讲解失败：%s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    finally:
        leave_judge()

    return ExplainResponse(
        model=reply.model,
        hint=reply.text,
        prompt_tokens=reply.prompt_tokens,
        completion_tokens=reply.completion_tokens,
    )
