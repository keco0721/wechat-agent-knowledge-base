# AI 接入示例

桥（`bridge/`）只负责把微信消息记录到 `bridge/inbox.jsonl`，并提供发送能力。
**谁来读消息、生成回复，就是这一层的事**——任何程序都可以，两个示例：

## echo_agent.py —— 最小回声机器人（不需要 API key）

把收到的每条消息原样回一句「收到，你说的是：……」。
用途：先验证整条链路是通的（微信 → 守护进程 → inbox → agent → 回到微信）。

```bash
bridge/.venv/bin/python examples/echo_agent.py            # 真实发送
bridge/.venv/bin/python examples/echo_agent.py --dry-run  # 只打印不发送
```

## llm_agent.py —— 接大模型的聊天机器人

调用任意 OpenAI 兼容的聊天接口生成回复（OpenAI、DeepSeek、通义千问兼容模式、本地 Ollama 等）：

```bash
export LLM_API_KEY=sk-...
export LLM_BASE_URL=https://api.deepseek.com   # 可选，默认 OpenAI
export LLM_MODEL=deepseek-chat                 # 可选，默认 gpt-4o-mini
bridge/.venv/bin/python examples/llm_agent.py
```

这是教学版：单轮对话、没有记忆、没有工具调用。
换成你自己的 agent（比如 Muse）时，只需要替换生成回复的那部分，
桥的接口不变：读 `inbox.jsonl` 里 `replied: false` 的记录 → 生成回复 →
用 `ilink.send_text` 发回 → 把记录标为 `replied: true`。

## 共用逻辑

`agent_common.py` 把轮询、发送（含 context_token 失效兜底）、标记已回复
这些样板都封装好了，自己写 agent 时直接 import 它，只写 `make_reply()`。
