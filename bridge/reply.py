#!/usr/bin/env python3
"""Send a real reply to the latest unreplied inbox message (or a given user).
Usage:
  python3 reply.py "text"                       — text reply to latest sender
  python3 reply.py --image photo.png "caption"  — image (caption optional)
  python3 reply.py --file report.pdf            — file attachment
  python3 reply.py --video clip.mp4             — video

Note: a stored context_token can go stale (send fails with ret -2
"prepare failed"); sending without a context_token works. So this script
tries with the token first, falls back to no token, and only marks rows
replied when a send actually succeeded.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ilink

HERE = ilink.HERE
INBOX = os.path.join(HERE, "inbox.jsonl")

MEDIA_FLAGS = {"--image": "image", "--file": "file", "--video": "video"}


def parse_args(argv):
    kind = None
    media_path = None
    texts = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in MEDIA_FLAGS:
            kind = MEDIA_FLAGS[a]
            media_path = argv[i + 1]
            i += 2
        else:
            texts.append(a)
            i += 1
    return kind, media_path, " ".join(texts)


def main():
    kind, media_path, text = parse_args(sys.argv[1:])
    if not kind and not text:
        print(__doc__)
        return 1
    acct = ilink.load_account()
    rows = []
    if os.path.exists(INBOX):
        with open(INBOX) as f:
            rows = [json.loads(l) for l in f if l.strip()]
    if not rows:
        print("NO_INBOX")
        return 1
    last = rows[-1]
    sender = last["from_user_id"]
    token = last.get("context_token")

    def attempt(use_token):
        if kind:
            return ilink.send_media(acct, sender, media_path, kind, text,
                                    token if use_token else None)
        return ilink.send_text(acct, sender, text, token if use_token else None)

    res = attempt(True)
    print("sent ret:", res.get("ret"), res.get("errmsg", ""))
    if res.get("ret") not in (0, None):
        # Token probably stale/consumed — retry without it.
        res = attempt(False)
        print("sent ret (no token):", res.get("ret"), res.get("errmsg", ""))
    if res.get("ret") not in (0, None):
        print("SEND_FAILED")
        return 2
    # One reply covers the whole pending batch from this sender.
    for r in rows:
        if r.get("from_user_id") == sender and not r.get("replied"):
            r["replied"] = True
    with open(INBOX, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
