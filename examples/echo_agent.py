#!/usr/bin/env python3
"""The smallest possible agent: echoes every new WeChat message back.

No API key needed — use it to prove the whole loop works
(WeChat -> daemon -> inbox.jsonl -> agent -> reply) before wiring a real
model. Run the bridge daemon first, then:

    bridge/.venv/bin/python examples/echo_agent.py
    bridge/.venv/bin/python examples/echo_agent.py --dry-run   # print only
"""
import sys

from agent_common import run_loop


def make_reply(record):
    return f"收到，你说的是：{record['text']}"


if __name__ == "__main__":
    sys.exit(run_loop(make_reply, dry_run="--dry-run" in sys.argv))
