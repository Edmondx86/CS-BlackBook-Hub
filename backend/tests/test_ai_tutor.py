"""DeepSeek 接入层的单元测试。

原则：**一次真实网络请求都不发**。用 ``httpx.MockTransport`` 接管传输层，
既能断言「我们送出去的 prompt / 请求头对不对」，也能稳定复现上游 401、结构异常等分支。
真实调用由 ``tools/deepseek_smoke.py`` 在配好 key 后单独跑（见该文件头部说明）。

运行：``cd backend && python -m unittest discover -s tests -v``
"""

from __future__ import annotations

import json
import os
import unittest
from unittest import mock

import httpx
from fastapi.testclient import TestClient

from app.schemas import EvaluationCheck
from app.services import ai_tutor

ENV_KEYS = ("DEEPSEEK_API_KEY", "DEEPSEEK_BASE_URL", "DEEPSEEK_MODEL", "DEEPSEEK_TIMEOUT")


class _EnvMixin(unittest.TestCase):
    """隔离环境变量：每个用例跑完都恢复原状，避免相互污染。"""

    def setUp(self) -> None:
        self._saved = {k: os.environ.get(k) for k in ENV_KEYS}
        for key in ENV_KEYS:
            os.environ.pop(key, None)

    def tearDown(self) -> None:
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class BuildMessagesTest(_EnvMixin):
    def test_includes_checks_stderr_and_code(self) -> None:
        messages = ai_tutor.build_messages(
            lab_title="简易 Web 服务器",
            summary="运行出错",
            checks=[EvaluationCheck(name="服务启动", passed=False, detail="进程提前退出")],
            stderr="NameError: name 'serverSocket' is not defined",
            code="serverSocket.accept()",
        )
        system, user = messages[0], messages[1]
        self.assertEqual(system["role"], "system")
        self.assertIn("助教", system["content"])
        self.assertEqual(user["role"], "user")
        self.assertIn("简易 Web 服务器", user["content"])
        self.assertIn("NameError", user["content"])
        self.assertIn("serverSocket.accept()", user["content"])
        self.assertIn("[未通过] 服务启动", user["content"])

    def test_truncates_long_input(self) -> None:
        messages = ai_tutor.build_messages(
            lab_title="t",
            summary="s",
            checks=[],
            stderr="E" * 5000,
            code="C" * 9000,
        )
        user = messages[1]["content"]
        self.assertIn("已截断", user)
        # 截断后正文不应超过 上限 + 说明文字 的量级
        self.assertLess(len(user), ai_tutor.MAX_CODE_CHARS + ai_tutor.MAX_STDERR_CHARS + 800)

    def test_limits_check_count(self) -> None:
        checks = [EvaluationCheck(name=f"c{i}", passed=False, detail="d") for i in range(20)]
        user = ai_tutor.build_messages(lab_title="t", summary="s", checks=checks, stderr="", code="x")[1][
            "content"
        ]
        self.assertIn("c7", user)
        self.assertNotIn("c8", user)


class ExplainTest(_EnvMixin, unittest.IsolatedAsyncioTestCase):
    async def test_missing_key_raises_not_configured(self) -> None:
        with self.assertRaises(ai_tutor.AiNotConfigured):
            await ai_tutor.explain(lab_title="t", summary="s", checks=[], stderr="", code="x")

    async def test_success_parses_reply_and_sends_expected_request(self) -> None:
        os.environ["DEEPSEEK_API_KEY"] = "sk-test-key-not-real"
        os.environ["DEEPSEEK_MODEL"] = "deepseek-chat"
        seen: dict[str, object] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["url"] = str(request.url)
            seen["auth"] = request.headers.get("authorization")
            seen["body"] = json.loads(request.content)
            return httpx.Response(
                200,
                json={
                    "model": "deepseek-chat",
                    "choices": [{"message": {"content": "检查第 15 行的 serverSocket 是否已创建。"}}],
                    "usage": {"prompt_tokens": 321, "completion_tokens": 45},
                },
            )

        reply = await ai_tutor.explain(
            lab_title="简易 Web 服务器",
            summary="运行出错",
            checks=[],
            stderr="NameError: name 'serverSocket' is not defined",
            code="serverSocket.accept()",
            transport=httpx.MockTransport(handler),
        )

        self.assertIn("serverSocket", reply.text)
        self.assertEqual(reply.model, "deepseek-chat")
        self.assertEqual(reply.prompt_tokens, 321)
        self.assertEqual(reply.completion_tokens, 45)

        self.assertEqual(seen["url"], "https://api.deepseek.com/chat/completions")
        self.assertEqual(seen["auth"], "Bearer sk-test-key-not-real")
        body = seen["body"]
        self.assertEqual(body["model"], "deepseek-chat")
        self.assertFalse(body["stream"])
        self.assertEqual(body["messages"][0]["role"], "system")

    async def test_upstream_401_becomes_readable_error_without_leaking_key(self) -> None:
        os.environ["DEEPSEEK_API_KEY"] = "sk-secret-should-not-leak"

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"error": {"message": "Authentication Fails"}})

        with self.assertRaises(ai_tutor.AiUpstreamError) as ctx:
            await ai_tutor.explain(
                lab_title="t", summary="s", checks=[], stderr="", code="x",
                transport=httpx.MockTransport(handler),
            )
        message = str(ctx.exception)
        self.assertIn("401", message)
        self.assertNotIn("sk-secret-should-not-leak", message)

    async def test_malformed_response_is_reported(self) -> None:
        os.environ["DEEPSEEK_API_KEY"] = "sk-test-key-not-real"

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"unexpected": True})

        with self.assertRaises(ai_tutor.AiUpstreamError):
            await ai_tutor.explain(
                lab_title="t", summary="s", checks=[], stderr="", code="x",
                transport=httpx.MockTransport(handler),
            )

    async def test_network_error_is_wrapped(self) -> None:
        os.environ["DEEPSEEK_API_KEY"] = "sk-test-key-not-real"

        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("boom", request=request)

        with self.assertRaises(ai_tutor.AiUpstreamError) as ctx:
            await ai_tutor.explain(
                lab_title="t", summary="s", checks=[], stderr="", code="x",
                transport=httpx.MockTransport(handler),
            )
        self.assertIn("ConnectError", str(ctx.exception))


class ExplainRouteTest(_EnvMixin):
    """接口层：未配置 key 时必须明确返回 503，而不是 500 或静默成功。"""

    def setUp(self) -> None:
        super().setUp()
        from app.main import app  # 延迟导入：避免影响其它不依赖 app 的单测

        self.client = TestClient(app)

    def test_returns_503_without_key(self) -> None:
        resp = self.client.post(
            "/api/v1/ai/explain",
            json={"lab_title": "t", "summary": "s", "code": "print(1)"},
        )
        self.assertEqual(resp.status_code, 503)
        self.assertIn("DEEPSEEK_API_KEY", resp.json()["detail"])

    def test_rejects_empty_code(self) -> None:
        resp = self.client.post("/api/v1/ai/explain", json={"code": ""})
        self.assertEqual(resp.status_code, 422)

    def test_success_response_shape(self) -> None:
        from app.api import ai as ai_api

        async def fake_explain(**kwargs):
            return ai_tutor.AiReply(text="先检查 bind 的端口", model="deepseek-chat", prompt_tokens=10, completion_tokens=5)

        with mock.patch.object(ai_api, "explain", fake_explain):
            resp = self.client.post(
                "/api/v1/ai/explain",
                json={"lab_title": "t", "summary": "s", "code": "print(1)"},
            )

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["model"], "deepseek-chat")
        self.assertEqual(body["hint"], "先检查 bind 的端口")
        self.assertEqual(body["prompt_tokens"], 10)


if __name__ == "__main__":
    unittest.main()
