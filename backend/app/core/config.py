"""全局配置与工具。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

# 统一 API 前缀：所有业务路由、前端请求、Nginx 反代都以它为准（Nginx 只需把 /api 转发到本服务）。
API_PREFIX = "/api/v1"

# DeepSeek 默认接入点与模型。base_url 不带结尾斜杠，拼接口时统一补 ``/chat/completions``。
DEFAULT_DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_DEEPSEEK_MODEL = "deepseek-chat"
DEFAULT_DEEPSEEK_TIMEOUT = 30.0


class Settings:
    """应用级配置：常量内联，运行期开关从环境变量读取。

    如需更强的类型与校验，可改用 ``pydantic-settings`` 的 ``BaseSettings``。
    """

    app_name = "CS-BlackBook-Hub"
    version = "1.0.0"

    @property
    def enable_docs(self) -> bool:
        """是否开放 ``/docs`` 与 ``/openapi.json``。

        公网部署建议在 compose 里设 ``ENABLE_DOCS=false``，少一处可被探测/滥用的入口；
        本地开发默认开启，方便调接口。
        """
        return os.getenv("ENABLE_DOCS", "true").strip().lower() not in {"0", "false", "no", "off"}


@lru_cache
def get_settings() -> Settings:
    """返回进程内单例配置。"""
    return Settings()


@dataclass(frozen=True)
class DeepSeekConfig:
    """DeepSeek 连接参数：全部来自环境变量，代码里不出现任何密钥。"""

    api_key: str
    base_url: str
    model: str
    timeout: float


def get_deepseek_config() -> DeepSeekConfig | None:
    """读取 DeepSeek 配置；未填 ``DEEPSEEK_API_KEY`` 时返回 ``None``（功能降级，不报错）。

    刻意不做 ``lru_cache``：测试需要在同一个进程里反复改环境变量来验证
    「有 key / 无 key」两条分支。
    """
    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        return None

    raw_timeout = os.getenv("DEEPSEEK_TIMEOUT", str(DEFAULT_DEEPSEEK_TIMEOUT)).strip()
    try:
        timeout = float(raw_timeout)
    except ValueError:
        timeout = DEFAULT_DEEPSEEK_TIMEOUT

    return DeepSeekConfig(
        api_key=api_key,
        base_url=os.getenv("DEEPSEEK_BASE_URL", DEFAULT_DEEPSEEK_BASE_URL).strip().rstrip("/"),
        model=os.getenv("DEEPSEEK_MODEL", DEFAULT_DEEPSEEK_MODEL).strip() or DEFAULT_DEEPSEEK_MODEL,
        timeout=timeout,
    )
