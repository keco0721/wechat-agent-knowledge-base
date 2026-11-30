#!/usr/bin/env python3
"""Persistent WeChat ClawBot bridge daemon.

Long-polls getupdates forever, appends every inbound user message to
inbox.jsonl (one JSON object per line), and keeps the cursor in state.json.
Real replies are sent separately via reply.py.

The daemon itself never replies — it only records messages. Real replies
are sent separately (by your agent, or manually) via reply.py, so the user
in WeChat only ever sees genuine replies, never a canned acknowledgement.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ilink

HERE = ilink.HERE
INBOX = os.path.join(HERE, "inbox.jsonl")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def seen_ids():
    ids = set()
    if os.path.exists(INBOX):
        with open(INBOX) as f:
            for line in f:
                try:
                    ids.add(json.loads(line).get("message_id"))
                except Exception:
                    pass
    return ids


def main():
    acct = ilink.load_account()
    if not acct:
        log("NO_ACCOUNT")
        return 1
    try:
        ilink.notify_start(acct)
        log("notify_start ok")
    except Exception as e:
        log("notify_start warn:", e)
    state = ilink.load_state()
    buf = state.get("get_updates_buf", "")
    known = seen_ids()
    backoff = 3
    while True:
        try:
            resp = ilink.get_updates(acct, buf)
        except Exception as e:
            log("getupdates warn:", e)
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)
            continue
        backoff = 3
        if resp.get("ret") not in (0, None):
            log("getupdates ret:", resp.get("ret"), resp.get("errmsg"))
            if resp.get("ret") == -14 or resp.get("errcode") == -14:
                log("session paused; re-notify and wait 60s")
                try:
                    ilink.notify_start(acct)
                except Exception:
                    pass
                time.sleep(60)
            else:
                time.sleep(5)
            continue
        if resp.get("get_updates_buf"):
            buf = resp["get_updates_buf"]
            ilink.save_state({"get_updates_buf": buf})
        for msg in resp.get("msgs") or []:
            if msg.get("message_type") != 1:
                continue
            mid = msg.get("message_id")
            if mid in known:
                continue
            known.add(mid)
            media_paths = []
            for item in msg.get("item_list") or []:
                if item.get("type") in (2, 4, 5):
                    try:
                        p = ilink.save_item_media(item, mid)
                        if p:
                            media_paths.append(p)
                            log("MEDIA saved", p)
                    except Exception as e:
                        log("MEDIA warn:", e)
            text = ilink.extract_text(msg)
            if not text and media_paths:
                text = f"[附件] {', '.join(os.path.basename(p) for p in media_paths)}"
            record = {
                "ts": int(time.time()),
                "message_id": mid,
                "from_user_id": msg.get("from_user_id"),
                "text": text,
                "media": media_paths,
                "context_token": msg.get("context_token"),
                "replied": False,
            }
            with open(INBOX, "a") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            log("MSG", record["text"][:40])
            # No automatic acknowledgement — real replies come from the
            # agent via reply.py.


if __name__ == "__main__":
    sys.exit(main())
