"""用 Playwright 采集前端真实界面截图（课程作业证据）。

前提：后端 :8000 与 Vite 开发服务器 :5173 已启动。
运行：python tools/shots.py before_fix
       python tools/shots.py after_fix
输出：docs/evidence/shots/<阶段>_<序号>_<页面>.png
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

# Windows 控制台默认 GBK，打印 '✓' / '✗' 会抛 UnicodeEncodeError —— 只在脚本内改输出编码。
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "evidence" / "shots"
BASE = "http://localhost:5173"
SOLUTION = (ROOT / "backend" / "static" / "solutions" / "ch2_web_server.py").read_text(encoding="utf-8")


def main(stage: str) -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="zh-CN")

        # 1. 首页
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOTS / f"{stage}_01_home.png"), full_page=True)
        print("shot 01 home")

        # 2. 章节目录
        page.goto(BASE + "/chapters", wait_until="networkidle")
        page.wait_for_timeout(600)
        page.screenshot(path=str(SHOTS / f"{stage}_02_chapters.png"), full_page=True)
        print("shot 02 chapters")

        # 3. 第 2 章实验列表
        page.goto(BASE + "/chapters/ch2", wait_until="networkidle")
        page.wait_for_timeout(600)
        page.screenshot(path=str(SHOTS / f"{stage}_03_chapter2.png"), full_page=True)
        print("shot 03 chapter2")

        # 4. Lab 详情（判题前）
        page.goto(BASE + "/chapters/ch2/labs/sock-web", wait_until="networkidle")
        page.wait_for_selector("textarea", timeout=20000)
        page.fill("textarea", SOLUTION)
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOTS / f"{stage}_04_lab_editor.png"), full_page=True)
        print("shot 04 lab editor")

        # 5. 点击「运行测试」，等终端出结论后截图
        page.click("button:has-text('运行测试')")
        # 先确认进入「运行中」状态，再等它退出 —— 判题结束的唯一可靠信号，
        # 不能用整页文字判断（指南正文里本来就有「失败」「错误」等词）。
        page.wait_for_function("() => document.body.innerText.includes('运行中')", timeout=60000)
        page.wait_for_function("() => !document.body.innerText.includes('运行中')", timeout=180000)
        page.wait_for_timeout(1200)
        page.screenshot(path=str(SHOTS / f"{stage}_05_judge_result.png"), full_page=True)
        print("shot 05 judge result")
        print("--- 终端可见文本 ---")
        term = page.locator("div.flex-1.overflow-y-auto.bg-card").last
        print(term.inner_text())

        # 6. 闪卡页
        page.goto(BASE + "/chapters/ch1/flashcards", wait_until="networkidle")
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOTS / f"{stage}_06_flashcards.png"), full_page=True)
        print("shot 06 flashcards")

        # 7. 关于页
        page.goto(BASE + "/about", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.screenshot(path=str(SHOTS / f"{stage}_07_about.png"), full_page=True)
        print("shot 07 about")

        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "run"))
