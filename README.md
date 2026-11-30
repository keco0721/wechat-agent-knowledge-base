# 微信 ClawBot × AI 助手 × 本地知识库

中文 | [English](README_EN.md)

把你的 AI 助手接入微信，并配一套本地知识库的完整方案：

- **微信接入**：基于腾讯官方 ClawBot 插件的 iLink 协议（不是模拟协议的灰色方案），扫码授权后，你的 AI 助手就多了一个微信联系人，能收发文本、图片、文件、视频，语音消息自动转文字。
- **常驻桥接**：一个 Python 守护进程长轮询收消息、把附件下载解密到本地、把消息记录成文件，等你的 AI 助手（或你自己）来读取和回复。
- **本地知识库**：附带一个 Obsidian 知识库模板和一份《微信知识库工作手册》，微信里随手转发的资料可以按统一规则分类、去重、归档进知识库。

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
