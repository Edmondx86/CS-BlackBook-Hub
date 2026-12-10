# CS-BlackBook-Hub —— 计算机黑皮书学习平台

面向**计算机网络课程学习者**的一站式练习平台：把《计算机网络：自顶向下方法》的章节知识点、
Wireshark 抓包实验、Socket 编程练习和**在线判题**放在同一个站点里，学生不必在教材 PDF、
抓包工具和本地环境之间来回切换。

《计算机网络：自顶向下方法》目前提供 8 章学习内容、12 个 Wireshark 实验和 8 个 Socket 练习。《深入理解计算机系统》仍在制作中。

[访问 CS-BlackBook-Hub](https://csblackbookhub.com/)

- 前端：Vue 3 + Vite + Tailwind CSS + vue-router + GSAP
- 后端：FastAPI + Pydantic v2 + httpx
- 判题：进程内多策略判题引擎 + 沙箱（bubblewrap / Docker / 子进程三级降级）
- AI（可选）：DeepSeek `deepseek-chat`，把判题失败现场解释成排查提示

---

## 一、功能清单

| 模块 | 功能 | 说明 |
| --- | --- | --- |
| 首页 | 首屏介绍、学习路线、常见工具和四层知识轮播 | 四张卡片分别进入应用层、运输层、网络层和链路层章节 |
| 章节目录 | 8 章知识点、实验与练习清单 | 来自 `backend/app/mock_data.py` |
| 章节详情 | 知识点卡片、Wireshark 实验 / Socket 练习列表 | 一个接口拿全章概览 |
| 知识闪卡 | 每章 4~8 组 Markdown 闪卡 | 支持术语高亮、翻卡 |
| Wireshark 实验 | 实验指南、可用的抓包附件和作业 PDF 预览 | PDF 按需加载 |
| Socket 练习 | 在线编辑器、分级提示、参考答案和运行结果 | 窄屏用「指南 / 代码 / 结果」页签，宽屏用可拖拽分栏 |
| 代码草稿 | 按实验自动保存在当前浏览器，重新打开时恢复 | 「恢复模板」需确认，只清除当前实验的草稿 |
| 在线判题 | 8 类策略：Web 服务器 / Web 客户端 / UDP Pinger / Ping / SMTP / 代理 / ICMP | 逐条 `test_case` 校验 + 实时日志 |
| 判题防护 | 并发上限、按 IP 限流、`JUDGE_ENABLED` 熔断 | 见 `app/services/guard.py` |
| AI 讲解 | 判题未通过时，让 DeepSeek 解释失败原因 | 未配 key 时降级为 503，不影响判题 |

桌面端可用滚轮浏览首页知识轮播，转完一圈后继续向下。触屏设备可左右滑动，也能用方向按钮切换。首屏动效和轮播遵循系统的「减少动态效果」设置。

## 二、目录结构

```
CS_BB_HUB/
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── main.py           # 应用入口、路由挂载、静态资源
│   │   ├── schemas.py        # Pydantic 模型（严格校验，extra=forbid）
│   │   ├── mock_data.py      # 章节 / 实验 / 练习数据
│   │   ├── api/              # chapters / labs / ai 三组路由
│   │   ├── core/config.py    # API 前缀、DeepSeek 配置
│   │   └── services/         # evaluator（判题）/ sandbox / guard / ai_tutor
│   ├── judge/servers/        # 判题用的对端服务器（如代理实验的 origin server）
│   ├── static/               # starter / solutions / docs / 抓包文件
│   ├── tests/                # unittest 测试（判题沙箱、代理策略、AI 接入等）
│   └── requirements.txt
├── frontend/                 # Vue 3 前端
│   ├── src/{views,components,content,composables}
│   ├── public/               # 图片、字体、实验素材
│   └── vite.config.js        # /api 与 /static 代理到后端
├── deploy/                   # systemd unit、nginx 配置、部署文档
├── tools/                    # 取证脚本（判题回归、截图、DeepSeek 冒烟）
├── docker-compose.yml
├── .env.example              # 配置示例（不含真实密钥）
└── start.bat                 # Windows 一键启动（后端 + 前端）
```

## 三、运行环境

- Python **3.11+**（开发与测试使用 3.11 / 3.14）
- Node.js **18+**（开发使用 v24）
- 可选：Docker / Docker Compose（判题沙箱与一键部署）
- 可选：bubblewrap（Linux 上判题的强隔离方案）
- 操作系统：Windows 10/11、Ubuntu 22.04+ 均可；判题在 Windows 上自动退回子进程沙箱

## 四、快速开始

### 1. 后端

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate    Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- 健康检查：<http://127.0.0.1:8000/>
- 接口文档：<http://127.0.0.1:8000/docs>

> Windows 上**不要**加 `--reload`：reload 会强制 SelectorEventLoop，判题沙箱的
> asyncio 子进程会抛 `NotImplementedError`。

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

访问 <http://localhost:5173>（`/api`、`/static` 已代理到 8000 端口）。

### 3. Docker 一键启动

```bash
docker compose up --build
```

- 前端：<http://localhost>
- 后端：<http://localhost:8000/docs>

### 4. Windows 一键脚本

双击 `start.bat`：分别拉起后端与前端，并在两个窗口里打印访问地址。

## 五、配置说明（含 DeepSeek）

复制 `.env.example` 为 `.env`（`.env` 已被 `.gitignore` 排除），或直接设环境变量：

| 变量 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `DEEPSEEK_API_KEY` | 否 | 空 | 空则「AI 讲解」返回 503，其余功能不受影响 |
| `DEEPSEEK_BASE_URL` | 否 | `https://api.deepseek.com` | 自建网关时改这里，不要带结尾斜杠 |
| `DEEPSEEK_MODEL` | 否 | `deepseek-chat` | 对话模型 |
| `DEEPSEEK_TIMEOUT` | 否 | `30` | 单次请求超时（秒） |
| `JUDGE_ENABLED` | 否 | `true` | `false` 时熔断判题接口（返回 503） |
| `ENABLE_DOCS` | 否 | `true` | 生产环境建议 `false`，关闭 `/docs` |
| `VITE_API_BASE` | 否 | 空（同源） | 前后端不同源时填后端地址 |

PowerShell 里临时设置：

```powershell
$env:DEEPSEEK_API_KEY = "sk-你的真实key"
```

> **密钥安全**：仓库里只有 `.env.example` 占位符；`.env` 不会入库；
> `tools/deepseek_smoke.py` 落盘前会把 `Authorization` 换成 `Bearer sk-***已隐藏***`，
> 并再次检查文件中是否残留 key。

## 六、测试与自检

前端生产构建：

```bash
cd frontend
npm run build
```

后端全部测试（无需网络、无需真实 key）：

```bash
cd backend
python -m unittest discover -s tests -v
```

覆盖内容：

- `test_judge_sandbox.py`：沙箱参数（只读根、保留网络命名空间、`--chdir` 顺序）、
  子进程兜底、rlimit 传 float 的回归、代理 `read-until-marker` 分片读取
- `test_proxy_strategy.py`：随机标记防伪造缓存、缓存落临时目录
- `test_judge_http_env.py`：**判题 HTTP 请求不能被系统代理 / `NO_PROXY` 带崩**（真实事故回归）
- `test_ai_tutor.py`：DeepSeek 接入（无 key → 503；prompt 组装；401 / 结构异常 / 网络异常；
  key 不出现在报错里）

取证脚本（需要先启动后端）：

```bash
python tools/evidence_judge.py    # 6 个判题用例，原始响应写入 docs/evidence/logs/
python tools/deepseek_smoke.py    # 真实调用 DeepSeek 一次，记录写入 docs/evidence/deepseek/
python tools/shots.py after_fix   # Playwright 截图，写入 docs/evidence/shots/
```

## 七、取证输出

运行取证脚本后，本地生成的文件按类型写入 `docs/evidence/`：

- `logs/`：判题接口的原始响应 JSON（含失败用例）
- `shots/`：界面截图（`before_fix_*` / `after_fix_*` / `ai_*`）
- `deepseek/`：DeepSeek 真实调用记录（配置 key 后由脚本生成）

## 八、已知限制

1. 只实现了《计算机网络——自顶向下方法》一本书；其他教材是占位页。
2. 判题限流是**进程内**实现，多 worker 部署时实际限额会放大到「限额 × worker 数」。
3. Windows 上判题走子进程沙箱，隔离强度弱于 Linux 的 bubblewrap，请勿在 Windows 上直接对公网开放。
4. 判题目前只支持 Python 提交；`schemas.py` 里语言字段已为 c / java 预留。
5. 判题请求依赖 `X-Forwarded-For` 取客户端 IP，仅在「后端不直接对外、只由 nginx 反代」时可信。
