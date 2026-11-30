#!/usr/bin/env python3
"""Poll the pending QR login until confirmed / expired / timeout.
Reads an optional verify code from verify_code.txt (written by the operator
when the phone shows a PIN). Prints one STATUS line per change; on success
saves account.json and prints LOGIN_CONFIRMED (no token values)."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ilink

HERE = ilink.HERE
TIMEOUT_S = 480


def read_verify_code():
    p = os.path.join(HERE, "verify_code.txt")
    if os.path.exists(p):
        with open(p) as f:
            code = f.read().strip()
        os.remove(p)
        return code or None
    return None


def main():
    with open(os.path.join(HERE, "pending_login.json")) as f:
        qrcode = json.load(f)["qrcode"]
    base = ilink.BASE
    pending_code = None
    last_status = ""
    refreshes = 0
    deadline = time.time() + TIMEOUT_S
    while time.time() < deadline:
        resp = ilink.poll_qrcode_status(qrcode, base, pending_code)
        status = resp.get("status", "wait")
        if status != last_status:
            print(f"STATUS {status}", flush=True)
            last_status = status
        if "need_verifycode" in status:
            code = None
            wait_deadline = time.time() + 120
            while time.time() < wait_deadline and not code:
                code = read_verify_code()
                if not code:
                    time.sleep(1)
            if not code:
                print("RESULT failed: verify code not provided in time", flush=True)
                return 1
            pending_code = code
            continue
        if status == "scaned":
            pending_code = None
        elif status == "scaned_but_redirect" and resp.get("redirect_host"):
            base = f"https://{resp['redirect_host']}"
        elif status == "confirmed":
            ilink.save_account(
                {
                    "bot_token": resp.get("bot_token"),
                    "ilink_bot_id": resp.get("ilink_bot_id"),
                    "baseurl": resp.get("baseurl") or ilink.BASE,
                    "ilink_user_id": resp.get("ilink_user_id"),
                }
            )
            print("LOGIN_CONFIRMED", flush=True)
            return 0
        elif status in ("expired", "verify_code_blocked"):
            refreshes += 1
            if refreshes > 3:
                print("RESULT failed: qr expired too many times", flush=True)
                return 1
            fresh = ilink.get_qrcode()
            qrcode = fresh["qrcode"]
            with open(os.path.join(HERE, "pending_login.json"), "w") as f:
                json.dump({"qrcode": qrcode}, f)
            with open(os.path.join(HERE, "qr_content.txt"), "w") as f:
                f.write(fresh["qrcode_img_content"])
            pending_code = None
            print("QR_REFRESHED", flush=True)
        time.sleep(1)
    print("RESULT failed: timeout", flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
