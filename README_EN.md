# WeChat ClawBot × AI Assistant × Local Knowledge Base

[![GitHub stars](https://img.shields.io/github/stars/keco0721/wechat-agent-knowledge-base?style=flat-square)](https://github.com/keco0721/wechat-agent-knowledge-base/stargazers) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[中文](README.md) | English

Connect an AI agent to your personal WeChat — and let everything you forward in chat settle into a local knowledge base on its own.

Plenty of open-source projects connect a large model to WeChat, but most of them stop at "you can chat in WeChat". This one goes one step further: **chat is not just chat — material should stay**. Screenshots, articles and voice messages you forward in WeChat are classified, deduplicated and filed into an Obsidian knowledge base following the three-layer evidence model in the *WeChat Knowledge-Base Workflow Manual* — only things genuinely understood get kept, observations and speculation are kept apart, and what is not yet understood gets its own list.

## How it compares

| Project | Access | Agent | Knowledge-base persistence | Best for |
| --- | --- | --- | --- | --- |
| [chatgpt-on-wechat](https://github.com/zhayujie/chatgpt-on-wechat) (~48k stars) | Official Accounts / WeCom / Feishu / DingTalk (personal WeChat channel no longer maintained) | Switchable models; v2.0 is an agent framework | Enterprise customer-service KB | Multi-channel bots, multiple models |
| [WeClaw](https://github.com/fastclaw-ai/weclaw) (~1.7k stars) | Reverse-engineered iLink protocol | Claude / Codex / Gemini, etc. | None | Driving several models from WeChat |
| [SteerWX](https://github.com/samzhou1972/steerwx) (5 stars) | Official Tencent ClawBot plugin | ChatGPT / Codex | None | Remote-controlling Codex on Windows via WeChat |
| [dsh-clawbot](https://github.com/cryjkd/dsh-clawbot) (11 stars) | Official iLink gateway | DeepSeek Harness | None | Receiving AI notifications |
| **This project** | **Official Tencent ClawBot plugin** | **Muse by default (with memory and proactive pushes)** | **Local Obsidian KB + three-layer evidence model + triage tool** | **Turning what passes through WeChat into your own knowledge base** |

To be honest: this project does personal WeChat private chats only — no group chats, no multi-channel support. Muse is the default; other models only work through the stateless examples in `examples/`. If you need a group-chat bot or multi-model routing, the projects above are a better fit.

## How I use it

This was my own daily setup before it became an open-source project:

- **Daily 08:00 WeChat push**: today's class schedule + one open question from the knowledge base + one small thing I can do today, delivered to my WeChat on time.
- **Forward it, it's filed**: articles, screenshots and material I come across in WeChat get forwarded to it and filed into the Obsidian knowledge base under the manual's three-layer evidence model (source text / observations and speculation kept apart / conclusions with a traceable reference). The internship and resume posts I saved are filed exactly this way, one by one.
- **Reminders**: calendar events and things I hand over get a WeChat reminder 30 minutes in advance.
- **Images, files and voice all work**: images and files are downloaded, decrypted and stored locally; voice messages are transcribed automatically.
- **Desktop shortcut**: once the vault is set up, there is a shortcut on my desktop — one click opens it.

Field data (first three days live, 2026-11-19–21): 47 WeChat messages, all replied, 20 with images; 7 new notes added to the knowledge base in the same period.

## What it can do

| Capability | How |
| --- | --- |
| Send and receive | Text, images, files and videos, both ways; voice messages are transcribed automatically |
| Official channel | Tencent's official ClawBot plugin, iLink protocol — no reverse-engineered protocol, no simulated login |
| Always on, self-healing | Long-polling daemon plus health checks; restarts itself when it drops |
| Knowledge-base persistence | Three-layer evidence model + four-step sync + the `kb_triage` triage tool (see below) |
| Proactive jobs | Daily 08:00 briefing push and 30-minute advance reminders, without being asked |
| Lightweight | Pure Python, one-click `setup.sh` — no Docker, no Node |
| Private | Credentials and chat history stay local; the knowledge base is your own private vault |

## How knowledge gets screened into the base

Not everything goes into the knowledge base. The *WeChat Knowledge-Base Workflow Manual* runs four steps: receive → screen and layer → dedupe and file → trace back. Every message passes three layers:

- **Layer 1 — Source text / attachments**: kept verbatim, with an ID, so who said it and where it came from are always traceable
- **Layer 2 — Observation / interpretation / speculation / untested items, kept apart**: facts are facts, guesses are guesses; a single sentence mixing fact, speculation, a question and an action gets split and judged separately
- **Layer 3 — Conclusions**: written only when the evidence bar is met, and always with a traceable reference and a stated scope

What never gets in: whole copied courseware, concepts copied without understanding, long articles saved for later. Only things genuinely understood get kept; what is not yet understood goes on its own "not yet understood" list to come back to later. `tools/kb_triage.py` is the triage tool built on exactly these rules — message IDs deduplicated, observations and speculation recorded separately.

## Author's note

- Author: a sophomore mechatronics student who built this while learning — my first open-source project.
- Development time: the core pipeline worked in a single evening on 2026-11-19 (QR scan, first test message the same night); packaged as a shareable project on 11-20, then knowledge-base triage and self-healing guards were added over the following ten days; open-sourced on 11-30.
- In daily use since 2026-11-19, with the daily 08:00 WeChat briefing running every morning.
- The biggest lesson from building it: an agent is rarely short on capability — it is short on an entry point and on persistence. An entry point too far from daily life never gets used, and material from chat that never settles anywhere is lost.

**Muse is the default agent.** The full experience is a trio: the bridge moves WeChat messages in and out reliably, Muse understands and replies (with memory and context), files material into the knowledge base following the workflow manual, and runs proactive jobs such as a daily briefing push. Without Muse you can still plug in another LLM via `examples/`, but that is stateless Q&A — a different league.

> This project is a sanitized extraction of a real, daily-used personal system (Muse + WeChat + Obsidian). It contains no personal credentials, chat logs or private notes; the knowledge base ships as a template with one sample note.

## Prerequisites

1. **WeChat 8.0.70+**, and your account must have the ClawBot plugin entry: WeChat → Me → Settings → Plugins → WeChat ClawBot.
   Note: the feature is in gradual (grey) rollout. Accounts without the entry cannot enable it, and no workaround exists.
2. A Linux machine that can stay online (cloud server, home NAS, Raspberry Pi), with Python 3.10+ and `curl`.
3. **A Muse account (the default agent)**: Muse reads the inbox, generates replies and maintains the knowledge base per the manual. Without Muse, use the examples in `examples/` with any OpenAI-compatible LLM API, or your own program — the bridge interface stays the same.

## Architecture

```
WeChat (ClawBot contact)
   │  iLink protocol (HTTPS long polling)
   ▼
bridge/bridge_daemon.py        ← always-on daemon
   ├─ incoming messages → bridge/inbox.jsonl (one JSON per line)
   ├─ images/files/videos → download + AES decrypt → bridge/media/
   └─ replies → bridge/reply.py sends text back to WeChat
   │
   ▼
Muse reads inbox.jsonl → handles (chat / file material) → replies via reply.py
   │
   ▼
knowledge-base/ (Obsidian vault) ← filed per docs/微信知识库工作手册.md
```

## Quick start

### 1. One-click install

```bash
./setup.sh              # check environment, create venv, install dependencies
./setup.sh --service    # also install the daemon as a systemd service (needs sudo, optional)
```

### 2. QR-code login

```bash
cd bridge
.venv/bin/python login.py        # fetch QR content, writes qr_content.txt
.venv/bin/python render_qr.py    # render it to qr.png and scan with WeChat
.venv/bin/python poll_login.py   # wait for the scan; prints LOGIN_CONFIRMED on success
```

Scan `qr.png` with WeChat and confirm on your phone. If the phone asks for a verification code, write it into `bridge/verify_code.txt`; the polling script picks it up automatically.

On success, credentials are stored in `bridge/account.json` (mode 600). **This file is your login session — never commit it to any repository and never send it to anyone.**

### 3. Start the daemon

```bash
.venv/bin/python bridge_daemon.py
```

Leave it running: it long-polls for new messages, appends them to `inbox.jsonl` and saves attachments to `media/`. Send a message to your ClawBot contact to test — it should show up in `inbox.jsonl`.

### 4. Reply

```bash
.venv/bin/python reply.py "Hello, this is a test reply"
```

By default it replies to the sender of the most recent message. What your agent does is: read records with `replied: false` in `inbox.jsonl` → generate a reply → send it with `reply.py` (the script marks the record as replied on success). The daemon can also send **proactively**: pass a recipient user id (found in `inbox.jsonl`) to `ilink.send_text`.

### 5. Run it as a service (recommended)

Use `bridge/wechat-bridge.service.example`, adjust the paths, and install it as a systemd service for auto-start on boot and auto-restart within 5 seconds of a crash:

```bash
sudo cp wechat-bridge.service.example /etc/systemd/system/wechat-bridge.service
sudo systemctl daemon-reload
sudo systemctl enable --now wechat-bridge
```

### 6. Connect the agent (Muse by default)

Default usage: hand this project directory to Muse and tell it: "Process new messages in bridge/inbox.jsonl according to docs/微信知识库工作手册.md and reply." Muse then works like an assistant living inside your WeChat: it remembers context, files the material you send into the knowledge base, and can run scheduled pushes. This is exactly how the original system runs.

Without Muse, `examples/` has two fallback agents (stateless, single-turn — good for verifying the pipeline):

```bash
bridge/.venv/bin/python examples/echo_agent.py   # echo bot: no API key needed
# or an LLM chat bot (any OpenAI-compatible endpoint):
export LLM_API_KEY=sk-...  LLM_BASE_URL=https://api.deepseek.com  LLM_MODEL=deepseek-chat
bridge/.venv/bin/python examples/llm_agent.py
```

See `examples/README.md` for details. To use your own agent, only replace the reply-generation part; the bridge interface does not change.

### 7. Knowledge base

Copy `knowledge-base/` to your computer and open it in Obsidian as a vault; set the template folder to `templates`. See `knowledge-base/README.md`. The filing rules live in `docs/微信知识库工作手册.md` — give that document to your AI assistant and it will archive with the same rules.

## Layout

| Path | Contents |
| --- | --- |
| `bridge/ilink.py` | iLink protocol client: QR login, long-poll receiving, sending, media download and AES-128-ECB decryption |
| `bridge/login.py` / `poll_login.py` | QR-code login flow |
| `bridge/bridge_daemon.py` | Always-on daemon: persists messages, decrypts and saves attachments |
| `bridge/reply.py` | Command-line reply tool |
| `examples/` | Fallback agents (for use without Muse): echo bot + LLM chat bot, with shared polling logic |
| `setup.sh` | One-click installer (`--service` also installs the systemd unit) |
| `knowledge-base/` | Obsidian vault template (index, to-write list, note template, sample note) |
| `docs/微信知识库工作手册.md` | Workflow manual: classification, deduplication, follow-up questions, filing rules |
| `tools/kb_triage.py` | Knowledge-base triage tool: classify, dedupe and file imported material per the manual |
| `tools/make_kb_shortcut.py` | Desktop shortcut: create a desktop shortcut that opens the knowledge base in Obsidian (Linux .desktop / Windows .url) |
| `tools/kb_sync.sh` | Knowledge-base auto-sync: git commit and push when there are changes |
| `tools/bridge_guard.sh` | Health check: restarts the daemon if it dies (systemd or nohup fallback) |

## Notes

- ClawBot currently supports **one-to-one chats only**, no group chats.
- Protocol details come from Tencent's open-source repository [Tencent/openclaw-weixin](https://github.com/Tencent/openclaw-weixin); `ilink.py` here is an independent, minimal implementation based on that documentation.
- If a session is not polled for a long time the server pauses it (ret -14); the daemon already handles reactivation.
- `context_token` can go stale; `reply.py` falls back to sending without it.
- Please comply with WeChat's terms of service. Do not use this for bulk messaging, marketing, spam or any abusive purpose.

## License

MIT
