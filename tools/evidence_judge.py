"""判题接口的真实验证脚本（课程作业证据采集用）。

作用：对本地已启动的后端依次发起 4 类请求，把**原始响应**落到 docs/evidence/logs/，
供报告直接引用（不加工、不改写，失败的响应也照原样保存）。

运行：
    cd backend && .\\venv\\Scripts\\python.exe ..\\tools\\evidence_judge.py
需要先启动后端：
    cd backend && .\\venv\\Scripts\\python.exe -m uvicorn app.main:app --port 8000
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import httpx

BACKEND = Path(__file__).resolve().parents[1] / "backend"
LOGS = Path(__file__).resolve().parents[1] / "docs" / "evidence" / "logs"
BASE = "http://127.0.0.1:8000"

CASES = [
    {
        "name": "01_solution_sock-web",
        "lab": ("ch2", "sock-web"),
        "file": BACKEND / "static" / "solutions" / "ch2_web_server.py",
        "expect": "passed",
    },
    {
        # 初始模板里 serverSocket 未定义，进程启动即崩 —— 判题应报「运行出错」而不是「通过」
        "name": "02_starter_sock-web",
        "lab": ("ch2", "sock-web"),
        "file": BACKEND / "static" / "starter" / "ch2_web_server.py",
        "expect": "error",
    },
    {
        "name": "03_garbage_sock-web",
        "lab": ("ch2", "sock-web"),
        "code": "这不是 Python 代码 {{{",
        "expect": "error",
    },
    {
        # 能启动、但对任何请求都回 500：属于「跑起来了但校验不过」，应判 failed
        "name": "04_always_500_sock-web",
        "lab": ("ch2", "sock-web"),
        "code": (
            "import os, socket\n"
            "port = int(os.environ.get('PORT', '8080'))\n"
            "s = socket.socket()\n"
            "s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
            "s.bind(('127.0.0.1', port))\n"
            "s.listen(8)\n"
            "for _ in range(8):\n"
            "    c, _a = s.accept()\n"
            "    c.recv(1024)\n"
            "    c.sendall(b'HTTP/1.1 500 Internal Server Error\\r\\nContent-Length: 0\\r\\n\\r\\n')\n"
            "    c.close()\n"
        ),
        "expect": "failed",
    },
    {
        "name": "05_empty_body_sock-web",
        "lab": ("ch2", "sock-web"),
        "code": "",
        "expect": "http_422",
    },
    {
        "name": "06_nonjudgeable_ws-http",
        "lab": ("ch2", "ws-http"),
        "code": "print('x')",
        "expect": "http_400",
    },
]


def post(client: httpx.Client, chapter: str, lab: str, code: str) -> httpx.Response:
    return client.post(f"{BASE}/api/v1/chapters/{chapter}/labs/{lab}/run", json={"code": code})


def main() -> int:
    LOGS.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []

    # trust_env=False：本机设了 HTTP_PROXY / NO_PROXY（后者含 "[::1]"），
    # httpx 解析 NO_PROXY 时会把 "[::1]" 当成带端口的 URL 而抛 InvalidURL。
    # 证据脚本只访问 127.0.0.1，不需要任何代理。
    with httpx.Client(timeout=120.0, trust_env=False) as client:
        health = client.get(f"{BASE}/")
        print(f"[health] {health.status_code} {health.text.strip()}")

        for case in CASES:
            chapter, lab = case["lab"]
            code = case.get("code")
            if code is None:
                code = Path(case["file"]).read_text(encoding="utf-8")

            started = time.perf_counter()
            try:
                resp = post(client, chapter, lab, code)
            except Exception as exc:  # noqa: BLE001 - 证据脚本要把异常本身记下来
                print(f"[{case['name']}] EXCEPTION {exc!r}")
                failures.append(case["name"])
                continue
            elapsed_ms = int((time.perf_counter() - started) * 1000)

            try:
                body = resp.json()
            except ValueError:
                body = {"raw": resp.text[:2000]}

            record = {
                "case": case["name"],
                "request": {"chapter": chapter, "lab": lab, "code_chars": len(code)},
                "expect": case["expect"],
                "http_status": resp.status_code,
                "elapsed_ms": elapsed_ms,
                "response": body,
            }
            out = LOGS / f"judge_{case['name']}.json"
            out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

            ok = _judge_ok(case["expect"], resp.status_code, body)
            print(
                f"[{case['name']}] http={resp.status_code} "
                f"status={body.get('status')} passed={body.get('passed')} "
                f"{elapsed_ms}ms -> {'OK' if ok else 'UNEXPECTED'}"
            )
            if not ok:
                failures.append(case["name"])
                print("   response:", json.dumps(body, ensure_ascii=False)[:600])

    print("\n=== 结论 ===")
    if failures:
        print("不符合预期的用例：" + ", ".join(failures))
        return 1
    print("全部用例符合预期，原始响应已写入 docs/evidence/logs/")
    return 0


def _judge_ok(expect: str, http_status: int, body: dict) -> bool:
    if expect == "passed":
        return http_status == 200 and body.get("passed") is True
    if expect == "failed":
        return http_status == 200 and body.get("status") == "failed" and body.get("passed") is False
    if expect == "error":
        return http_status == 200 and body.get("status") == "error" and body.get("passed") is False
    if expect == "http_422":
        return http_status == 422
    if expect == "http_400":
        return http_status == 400
    return False


if __name__ == "__main__":
    sys.exit(main())
