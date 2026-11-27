"""采集「AI 讲解」面板的截图（两种状态：未配 key 的 503、以及配了 key 的真实回答）。

运行：python tools/shots_ai.py            # 未配 key 时会截到「AI 讲解未启用」
说明：先提交一份必然失败的代码（初始模板少了 serverSocket），判题结论为「运行出错」，
      「AI 讲解」按钮才会从禁用变可用 —— 这本身就是一条可验收的交互规则。
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "evidence" / "shots"
BASE = "http://localhost:5173"
STARTER = (ROOT / "backend" / "static" / "starter" / "ch2_web_server.py").read_text(encoding="utf-8")


def main(stage: str = "ai") -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        page.goto(BASE + "/chapters/ch2/labs/sock-web", wait_until="networkidle")
        page.wait_for_selector("textarea", timeout=20000)

        page.fill("textarea", STARTER)
        page.click("button:has-text('运行测试')")
        page.wait_for_function("() => document.body.innerText.includes('运行中')", timeout=60000)
        page.wait_for_function("() => !document.body.innerText.includes('运行中')", timeout=180000)
        page.wait_for_timeout(800)

        btn = page.locator("button:has-text('AI 讲解')").first
        print("AI 按钮可用:", btn.is_enabled())
        btn.click()
        page.wait_for_timeout(2500)
        page.screenshot(path=str(SHOTS / f"{stage}_08_ai_panel.png"), full_page=True)
        print("shot 08 ai panel")

        panel = page.locator("div.whitespace-pre-wrap, p.text-danger, p.text-muted").last
        try:
            print("--- 面板文本 ---")
            print(page.locator("div.max-h-\\[80vh\\]").last.inner_text())
        except Exception as exc:  # noqa: BLE001
            print("读取面板文本失败:", exc)

        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "ai"))
