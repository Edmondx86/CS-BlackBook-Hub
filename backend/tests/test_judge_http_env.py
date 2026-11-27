"""回归测试：判题发 HTTP 请求时不能被系统代理 / NO_PROXY 环境变量带崩。

背景（真实事故）：判题对每一份提交都会启动学生服务器，再用 httpx 去
``GET http://127.0.0.1:<随机端口>/``。httpx 默认 ``trust_env=True``，会解析
``HTTP_PROXY`` / ``NO_PROXY``；而 ``NO_PROXY`` 里写 ``[::1]`` 时，httpx 把方括号中的
``::1`` 当成端口解析，抛 ``InvalidURL``。症状不是“代理连不上”，而是**所有判题**
都返回 ``status=error / 判题服务内部错误：InvalidURL``，参考答案也一样过不了。

修复：判题只与回环地址通信，显式 ``trust_env=False``。本测试把环境变量改成
“有毒”的样子再跑一次 ``_request_with_retry``，确保它依然能拿到响应。

运行：``cd backend && python -m unittest discover -s tests -v``
"""

from __future__ import annotations

import asyncio
import os
import unittest
from unittest import mock

from app.services import evaluator


class _FakeProc:
    """只满足 ``_request_with_retry`` 用到的接口：还在跑（returncode 为 None）。"""

    returncode = None


class _PreexecRlimitRegressionTest(unittest.IsolatedAsyncioTestCase):
    async def _serve_once(self) -> tuple[asyncio.AbstractServer, int]:
        async def handler(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            await reader.read(1024)
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello")
            await writer.drain()
            writer.close()

        server = await asyncio.start_server(handler, host="127.0.0.1", port=0)
        port = server.sockets[0].getsockname()[1]
        return server, port

    async def test_request_survives_hostile_proxy_env(self) -> None:
        server, port = await self._serve_once()
        hostile = {
            # 代理指向一个不存在的端口：若 httpx 真去连它，这里就会失败
            "HTTP_PROXY": "http://127.0.0.1:1",
            "HTTPS_PROXY": "http://127.0.0.1:1",
            "ALL_PROXY": "http://127.0.0.1:1",
            # 关键：方括号形式的 IPv6 回环，复现 InvalidURL 的触发条件
            "NO_PROXY": "localhost,127.0.0.1,::1,[::1]",
            "no_proxy": "localhost,127.0.0.1,::1,[::1]",
        }
        try:
            with mock.patch.dict(os.environ, hostile, clear=False):
                resp = await evaluator._request_with_retry(
                    "127.0.0.1",
                    port,
                    "/",
                    request_timeout=2.0,
                    ready_timeout=2.0,
                    proc=_FakeProc(),
                )
        finally:
            server.close()
            await server.wait_closed()

        self.assertIsNotNone(resp, "在有毒的代理环境变量下，判题的 HTTP 请求不应失败")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.text, "hello")


if __name__ == "__main__":
    unittest.main()
