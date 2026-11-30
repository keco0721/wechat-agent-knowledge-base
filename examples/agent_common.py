#!/usr/bin/env python3
"""Shared helpers for the example agents.

The bridge daemon only records messages into bridge/inbox.jsonl. An "agent"
is any program that loops over that file, answers the records marked
replied=false, and sends the answers back with ilink.send_text. These
helpers implement that loop once; echo_agent.py and llm_agent.py only
differ in how they produce the reply text.
"""
import json
import os
import sys
import time

BRIDGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bridge")
sys.path.insert(0, os.path.abspath(BRIDGE))
import ilink  # noqa: E402

INBOX = os.path.join(BRIDGE, "inbox.jsonl")


def load_rows():
    if not os.path.exists(INBOX):
        return []
    with open(INBOX) as f:
        return [json.loads(l) for l in f if l.strip()]


def save_rows(rows):
    with open(INBOX, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def send_reply(acct, record, text):
    """Send with the stored context_token; if it went stale (ret -2),
    retry without it — same fallback reply.py uses."""
    res = ilink.send_text(acct, record["from_user_id"], text, record.get("context_token"))
    if res.get("ret") not in (0, None):
        res = ilink.send_text(acct, record["from_user_id"], text, None)
    return res.get("ret") in (0, None)


def run_loop(make_reply, dry_run=False, poll_secs=3):
    """make_reply(record) -> reply text (or None to skip this record)."""
    acct = ilink.load_account()
    if not acct and not dry_run:
        print("NO_ACCOUNT: run the login flow first (see README)")
        return 1
    print("agent running; Ctrl+C to stop", flush=True)
    dry_seen = set()  # dry-run never writes back, so remember processed ids
    while True:
        rows = load_rows()
        changed = False
        for r in rows:
            if r.get("replied") or r.get("message_id") in dry_seen:
                continue
            text = (r.get("text") or "").strip()
            if not text:
                # Media-only message: examples skip it, but mark it replied
                # so it is not reprocessed forever.
                r["replied"] = True
                dry_seen.add(r.get("message_id"))
                changed = True
                continue
            reply = make_reply(r)
            if reply is None:
                continue
            if dry_run:
                print(f"[dry-run] would reply to {text[:30]!r} with {reply[:60]!r}", flush=True)
                dry_seen.add(r.get("message_id"))
            elif send_reply(acct, r, reply):
                print(f"replied: {text[:30]!r} -> {reply[:40]!r}", flush=True)
                r["replied"] = True
                changed = True
            else:
                print(f"SEND_FAILED for message {r.get('message_id')}", flush=True)
        if changed and not dry_run:
            save_rows(rows)
        time.sleep(poll_secs)
