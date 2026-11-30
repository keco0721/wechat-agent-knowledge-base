# 微信 ClawBot × AI 助手 × 本地知识库

[![GitHub stars](https://img.shields.io/github/stars/keco0721/wechat-agent-knowledge-base?style=flat-square)](https://github.com/keco0721/wechat-agent-knowledge-base/stargazers) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

中文 | [English](README_EN.md)

把 AI 智能体接进个人微信，再让聊天里的资料自动沉淀成本地知识库。

市面上把大模型接进微信的开源项目不少，大多只解决“能在微信里聊天”这一层。这个项目多做了一层：**聊天不只是聊天，资料要留下来**。微信里随手转发的截图、文章、语音，都会按《微信知识库工作手册》的三层证据模型分类、去重、归档进 Obsidian 知识库——只记真正搞懂的东西，观察和推测分开写，没搞懂的单独列出来。

## 和同类项目比

| 项目 | 接入方式 | 智能体 | 知识库沉淀 | 适合谁 |
| --- | --- | --- | --- | --- |
| [chatgpt-on-wechat](https://github.com/zhayujie/chatgpt-on-wechat)（4.8 万 star） | 公众号 / 企微 / 飞书 / 钉钉（个人微信通道已不维护） | 多模型可换，2.0 已是 Agent 框架 | 企业客服知识库 | 想做多端机器人、接多模型的人 |
| [WeClaw](https://github.com/fastclaw-ai/weclaw)（1700 star） | 逆向 iLink 协议 | Claude / Codex / Gemini 等 | 无 | 想在微信里直接使唤多个模型的人 |
| [SteerWX](https://github.com/samzhou1972/steerwx)（5 star） | 腾讯官方 ClawBot 插件 | ChatGPT / Codex | 无 | 在 Windows 上用微信遥控 Codex 的人 |
| [dsh-clawbot](https://github.com/cryjkd/dsh-clawbot)（11 star） | 腾讯官方 ilink 网关 | DeepSeek Harness | 无 | 只想收 AI 通知的人 |
| **本项目** | **腾讯官方 ClawBot 插件** | **默认 Muse（有记忆、能主动推送）** | **本地 Obsidian 知识库 + 三层证据模型 + 分拣工具** | **想让微信里的资料沉淀成自己知识库的人** |

实话说：本项目只做个人微信私聊，不做群聊和多端；默认 Muse，其他模型只能走 `examples/` 里的无记忆问答。要的是群聊机器人或多模型路由，去上面那几家更合适。

## 我是这样用的

这个项目先是我自己每天在用的东西，再才是开源项目：

- **每天 08:00 微信推送**：当天的课表 + 知识库里一个还没搞懂的问题 + 一个当天就能做的小建议，准时发到我微信上。
- **随手转发就归档**：微信里看到的文章、截图、资料，随手转发给它，按《微信知识库工作手册》的三层证据模型（原文 / 观察推测分开 / 结论附回查位置）分拣进 Obsidian 知识库。比如我收藏的找实习、改简历的帖子截图，都是这样一篇篇存下来的。
- **提醒**：日程和交代的事，提前 30 分钟在微信上提醒我。
- **图片、文件、语音都接得住**：图片和文件自动下载解密存到本地，语音自动转文字再处理。
- **桌面快捷方式**：知识库建好后，桌面放了个快捷方式，一点就开。

实测数据（上线头三天，2026-11-19–21）：47 条微信消息全部回复，其中 20 条带图片；同期知识库新增 7 篇笔记。

## 它能干什么

| 能力 | 怎么做 |
| --- | --- |
| 收发消息 | 文本、图片、文件、视频都能收能发；语音消息自动转文字再处理 |
| 官方通道 | 腾讯官方 ClawBot 插件 iLink 协议，不走逆向协议、不模拟登录 |
| 常驻自愈 | 守护进程长轮询 + 健康检查，掉线自动拉起 |
| 知识库沉淀 | 三层证据模型 + 四步同步 + kb_triage 分拣工具（见下） |
| 主动任务 | 每天 08:00 推送、提前 30 分钟提醒，不用你开口 |
| 轻量 | 纯 Python，一键 setup.sh，不用 Docker、不用 Node |
| 隐私 | 凭证和聊天记录都在本地，知识库是你的私有仓库 |

## 知识怎么筛进知识库

不是什么都往知识库里塞。按《微信知识库工作手册》走四步：收消息 → 筛选分层 → 去重归档 → 回查。每条消息先过三层：

- **第 1 层 原文/附件**：原样留底，带编号，谁说的、哪来的都留着
- **第 2 层 观察 / 解释 / 推测 / 未测项分开**：事实是事实，猜测是猜测，一句话里混着事实、猜测、提问、行动就拆开各判各的
- **第 3 层 结论**：只有满足证据条件才写，还要附回查位置和适用范围

不进知识库的：整段抄来的课件、没搞懂就抄的概念、收藏的长文。只记真正搞懂的东西，没搞懂的单独列在「还没搞懂的地方」，以后再回来啃。`tools/kb_triage.py` 就是按这套规则写的分拣工具，消息编号去重，观察和推测分开记。

## 作者的话

- 作者：机电工程大二学生，自学搭的这个项目，也是我的第一个开源项目。
- 开发时间：核心链路 2026-11-19 一个晚上跑通（扫码、当晚就收到第一条测试消息），11-20 打包成可分享的项目，之后十天陆续加上知识库分拣、自愈守护，11-30 开源。
- 使用时间：从 2026-11-19 起每天在用，每天 08:00 的微信推送一直在跑。
- 做下来最大的体会：智能体不缺能力，缺的是入口和沉淀——入口离日常太远就用不起来，聊天里的资料不沉淀就留不下来。

**默认智能体是 Muse。** 本项目的完整体验是「桥 + Muse + 工作手册」三件套：桥负责把微信消息可靠地送进送出，Muse 负责理解和回复（有记忆、能接着上下文）、按工作手册分拣资料、执行每日推送等主动任务。没有 Muse 时，也可以用 `examples/` 里的示例接其他大模型，但那只是无记忆的问答，效果不在同一档。

> 本项目脱胎于一个真实在用的个人系统（Muse 助手 + 微信 + Obsidian 知识库），代码已脱敏：不包含任何个人凭证、聊天记录和个人笔记，知识库里只留模板和一个示例笔记。

## 前提条件

1. **微信版本 8.0.70+**，且你的账号有 ClawBot 插件入口：微信 → 我 → 设置 → 插件 → 微信ClawBot。
   注意：该功能是灰度开放，没有入口的账号暂时无法开通，任何插件都绕不过。
2. 一台能长期在线的 Linux 机器（云服务器、家里的 NAS、树莓派都可以），装有 Python 3.10+ 和 `curl`。
3. **Muse 账号（默认智能体）**：由 Muse 读取收件箱、生成回复、按手册整理知识库。没有 Muse 时可用 `examples/` 的示例接任意 OpenAI 兼容大模型，或换成你自己的程序——桥的接口不变。

## 架构

```
微信（ClawBot 联系人）
   │  iLink 协议（HTTPS 长轮询）
   ▼
bridge/bridge_daemon.py   ← 常驻守护进程
   ├─ 收到的消息 → bridge/inbox.jsonl（一行一条 JSON）
   ├─ 图片/文件/视频 → 下载 + AES 解密 → bridge/media/
   └─ 回复 → bridge/reply.py 把文本发回微信
   │
   ▼
你的 AI 助手读取 inbox.jsonl → 处理（聊天 / 整理资料）→ 调用 reply.py 回复
   │
   ▼
knowledge-base/（Obsidian 仓库）← 按 docs/微信知识库工作手册.md 的规则归档
```

## 快速开始

### 1. 一键安装

```bash
./setup.sh              # 检查环境、建虚拟环境、装依赖
./setup.sh --service    # 顺带把守护进程装成 systemd 常驻服务（需要 sudo，可选）
```

### 2. 扫码登录

```bash
cd bridge
.venv/bin/python login.py        # 生成二维码内容，写入 qr_content.txt
.venv/bin/python render_qr.py    # 渲染成 qr.png，用微信扫它
.venv/bin/python poll_login.py   # 等待扫码，成功后打印 LOGIN_CONFIRMED
```

用微信扫 `qr.png` 并在手机上确认。如果手机提示输入验证码，把验证码写进 `bridge/verify_code.txt`，轮询脚本会自动读取。

成功后凭证保存在 `bridge/account.json`（权限 600）。**这个文件等于登录态，绝对不要提交到任何仓库、不要发给任何人。**

### 3. 启动守护进程

```bash
.venv/bin/python bridge_daemon.py
```

保持运行即可：它会长轮询新消息，写入 `inbox.jsonl`，附件存到 `media/`。
给你的微信 ClawBot 联系人发一条消息测试，应该能在 `inbox.jsonl` 里看到。

### 4. 回复消息

```bash
.venv/bin/python reply.py "你好，这是测试回复"          # 文字
.venv/bin/python reply.py --image photo.png "配文"     # 图片（配文可选）
.venv/bin/python reply.py --file report.pdf            # 文件
.venv/bin/python reply.py --video clip.mp4             # 视频
```

默认回复给最近一条消息的发送者。你的 AI 助手要做的就是：读 `inbox.jsonl` 里 `replied: false` 的记录 → 生成回复 → 调用 `reply.py` 发送（发送成功后脚本会自动标记已回复）。守护进程也可以脱离收件箱单独用来**主动发消息**：给 `ilink.send_text` / `ilink.send_media` 传收件人的 user id 即可（user id 在 `inbox.jsonl` 里有）。

### 5. 做成常驻服务（推荐）

参考 `bridge/wechat-bridge.service.example`，改好路径后安装为 systemd 服务，即可开机自启、崩溃 5 秒内自动重启：

```bash
sudo cp wechat-bridge.service.example /etc/systemd/system/wechat-bridge.service
sudo systemctl daemon-reload
sudo systemctl enable --now wechat-bridge
```

### 6. 接上智能体（默认 Muse）

默认用法：让 Muse 接管收件箱——把本项目目录交给 Muse，告诉它「按 docs/微信知识库工作手册.md 处理 bridge/inbox.jsonl 里的新消息并回复」，它就会像一个住在微信里的助手一样工作：记得住上下文、能把你发的资料分拣进知识库、还能按约定做每日推送。这正是本项目原型的运行方式。

没有 Muse 时，`examples/` 里有两个备选示例（无记忆的单轮问答，用来验证链路或临时顶上）：

```bash
bridge/.venv/bin/python examples/echo_agent.py   # 回声机器人：不需要 API key，先验证链路
# 或接大模型（任意 OpenAI 兼容接口）：
export LLM_API_KEY=sk-...  LLM_BASE_URL=https://api.deepseek.com  LLM_MODEL=deepseek-chat
bridge/.venv/bin/python examples/llm_agent.py
```

细节见 `examples/README.md`。换成你自己的 agent 时，只替换生成回复的部分，桥的接口不变。

### 7. 知识库

把 `knowledge-base/` 复制到你的电脑，用 Obsidian 打开为仓库（Vault），模板文件夹设为 `templates`。细节见 `knowledge-base/README.md`。
微信资料的整理规则见 `docs/微信知识库工作手册.md`——把这份文档交给你的 AI 助手，它会按同一套规则帮你归档。

## 目录说明

| 路径 | 内容 |
| --- | --- |
| `bridge/ilink.py` | iLink 协议客户端：扫码登录、长轮询收消息、发消息、媒体下载与 AES-128-ECB 解密 |
| `bridge/login.py` / `poll_login.py` | 扫码登录流程 |
| `bridge/bridge_daemon.py` | 常驻守护进程：收消息落盘、附件解密保存 |
| `bridge/reply.py` | 发送回复的命令行工具 |
| `examples/` | 备选接入示例（无 Muse 时用）：回声机器人 + 大模型聊天机器人（含共用轮询逻辑） |
| `setup.sh` | 一键安装脚本（加 `--service` 同时安装 systemd 常驻服务） |
| `knowledge-base/` | Obsidian 知识库模板（索引、待写清单、笔记模板、示例笔记） |
| `docs/微信知识库工作手册.md` | 微信资料分类、去重、追问、归档的工作规则 |
| `tools/kb_triage.py` | 知识库分拣工具：按手册规则给导入资料分类型、查重、自动归档 |
| `tools/make_kb_shortcut.py` | 桌面快捷方式：在桌面创建一键打开知识库的快捷方式（Linux .desktop / Windows .url） |
| `tools/kb_sync.sh` | 知识库自动同步：有改动时自动 git 提交并推送 |
| `tools/bridge_guard.sh` | 健康检查：守护进程掉线时自动拉起（systemd 或 nohup 兜底） |

## 注意事项

- ClawBot 目前只支持**单聊**，不支持群聊。
- 协议细节来自腾讯开源仓库 [Tencent/openclaw-weixin](https://github.com/Tencent/openclaw-weixin) 的官方文档；本项目的 `ilink.py` 是按该文档独立实现的精简版。
- 会话长时间无轮询会被服务端暂停（ret -14），守护进程已内置重新激活逻辑。
- `context_token` 可能会失效，`reply.py` 已内置「带 token 发送失败则不带 token 重试」的兜底。
- **发送窗口**：距对方上一条消息太久（实测约 24 小时以上）发送会返回 ret -2「prepare failed」，文字和媒体都一样——这不是代码坏了，是服务端窗口过期；让对方随便发一条消息即可恢复。今早的定时推送能成功、晚上手动测试失败，就是这个原因。
- **媒体消息必须一条一个 item**：文字配文和图片塞进同一个 `item_list` 会返回 ret -2「invalid arguments」；`ilink.send_media` 已按官方实现拆成两条消息发送。
- 请遵守微信的使用规范，不要用它做群发营销、骚扰或任何违规用途。

## License

MIT
