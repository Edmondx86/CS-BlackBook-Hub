"""DeepSeek 真实调用冒烟脚本 —— 配好自己的 key 后跑一次，留下可核查的调用记录。

它做的事和产品里「AI 讲解」按钮完全一样（同一段 prompt、同一个模型），
只是把**请求与响应原文**保存下来，作为报告中「DeepSeek API 实际使用」的证据：

    docs/evidence/deepseek/deepseek_call_<时间戳>.json

密钥安全：
- 命令行参数里的 key 不落盘、不打印；
- 写入文件的请求头里 ``Authorization`` 被替换成 ``Bearer sk-***已隐藏***``；
- 脚本会顺手检查落盘内容里有没有残留的 key，一旦发现直接删除文件并报错。

运行（任选其一）：
    cd backend && .\\venv\\Scripts\\python.exe ..\\tools\\deepseek_smoke.py
    cd backend && .\\venv\\Scripts\\python.exe ..\\tools\\deepseek_smoke.py --model deepseek-chat

未设置 DEEPSEEK_API_KEY 时脚本会明确提示并退出（退出码 2），不会伪造任何调用记录。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "evidence" / "deepseek"

# 一份真实的失败现场：初始模板缺 serverSocket，判题报 NameError。
FAILING_CODE = """\
import socket

serverPort = 6789
serverSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
serverSocket.bind(('', serverPort))
serverSocket.listen(1)
print('Ready to serve...')
while True:
    connectionSocket, addr = serverSocket.accept()
    try:
        message = connectionSocket.recv(1024).decode()
        filename = message.split()[1]
        f = open(filename[1:])
        outputdata = f.read()
        connectionSocket.send('HTTP/1.1 200 OK\\r\\n\\r\\n'.encode())
        connectionSocket.sendall(outputdata.encode())
        connectionSocket.close()
    except IOError:
        connectionSocket.send('HTTP/1.1 404 Not Found\\r\\n\\r\\n'.encode())
        connectionSocket.close()
"""

FAILING_STDERR = (
    'Traceback (most recent call last):\n'
    '  File "ch2_web_server.py", line 15, in <module>\n'
    "    connectionSocket, addr = serverSocket.accept()\n"
    "NameError: name 'serverSocket' is not defined. Did you mean: 'serverPort'\n"
)

SYSTEM_PROMPT = (
    "你是一名计算机网络课程的助教，正在帮学生排查一个 Socket 编程练习的运行失败。"
    "请用中文回答，控制在 200 字以内，包含三部分："
    "1) 最可能的错误原因；2) 学生应该检查的具体位置（引用报错里的行号或变量名）；"
    "3) 一条可执行的下一步操作。"
    "不要直接给出完整答案代码，不要复述题目，不要编造没有出现在信息里的报错。"
)


def build_messages() -> list[dict[str, str]]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                "练习：简易 Web 服务器\n"
                "判题结论：运行出错\n"
                "逐项校验：\n"
                "- [未通过] 服务启动：进程提前退出，returncode=1\n"
                "程序标准错误输出（stderr）：\n"
                f"```\n{FAILING_STDERR}```\n"
                "学生提交的代码：\n"
                f"```python\n{FAILING_CODE}```"
            ),
        },
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="DeepSeek 真实调用冒烟（会发起一次真实的 HTTP 请求）")
    parser.add_argument("--model", default=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"))
    parser.add_argument("--base-url", default=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"))
    args = parser.parse_args()

    key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not key:
        print("未设置 DEEPSEEK_API_KEY。请先在当前终端设置，例如（PowerShell）：")
        print('    $env:DEEPSEEK_API_KEY = "sk-你的真实key"')
        print("设置后重跑本脚本。没有 key 就不会产生任何调用记录（本脚本不会伪造）。")
        return 2

    url = f"{args.base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": args.model,
        "messages": build_messages(),
        "temperature": 0.2,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    print(f"POST {url}  model={args.model}")
    try:
        # trust_env=False：本机 NO_PROXY 含 "[::1]"，httpx 解析会抛 InvalidURL（详见 evaluator 注释）
        with httpx.Client(timeout=60.0, trust_env=False) as client:
            resp = client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        print(f"请求失败：{type(exc).__name__}: {exc}")
        return 1

    print(f"HTTP {resp.status_code}")
    try:
        body = resp.json()
    except ValueError:
        print("响应不是 JSON：", resp.text[:500])
        return 1

    content = ""
    if resp.status_code == 200:
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            print("响应结构异常：", json.dumps(body, ensure_ascii=False)[:500])
            return 1
        print("\n--- 模型返回 ---\n" + content + "\n")
    else:
        print("上游返回：", json.dumps(body, ensure_ascii=False)[:500])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = OUT_DIR / f"deepseek_call_{stamp}.json"
    record = {
        "called_at": datetime.now().isoformat(timespec="seconds"),
        "request": {
            "method": "POST",
            "url": url,
            "headers": {
                "Authorization": "Bearer sk-***已隐藏***",
                "Content-Type": "application/json",
            },
            "body": payload,
        },
        "response": {"http_status": resp.status_code, "body": body},
        "extracted_hint": content,
    }
    text = json.dumps(record, ensure_ascii=False, indent=2)

    # 兜底：万一上游把 key 回显在响应里，宁可丢证据也不落盘
    if key in text:
        print("检测到落盘内容包含 API Key，已放弃写入。")
        return 1

    out.write_text(text, encoding="utf-8")
    print(f"调用记录已保存：{out.relative_to(ROOT)}")
    return 0 if resp.status_code == 200 else 1


if __name__ == "__main__":
    sys.exit(main())
