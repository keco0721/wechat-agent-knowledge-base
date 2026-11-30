# WeChat ClawBot × AI Assistant × Local Knowledge Base

[中文](README.md) | English

Connect your AI assistant to WeChat and give it a local knowledge base:

- **WeChat access**: Built on Tencent's official ClawBot plugin and its iLink protocol (not a grey-market protocol simulation). After QR-code authorization, your AI assistant appears as a contact in your WeChat. It can send and receive text, images, files and videos; voice messages are transcribed automatically.
- **Always-on bridge**: A Python daemon long-polls for new messages, downloads and decrypts attachments to local storage, and appends every message to an inbox file for your AI assistant (or you) to read and reply to.
- **Local knowledge base**: Ships with an Obsidian vault template and a *WeChat Knowledge-Base Workflow Manual*, so material you forward in chat can be classified, deduplicated and filed into the knowledge base under one consistent set of rules.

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
