#!/usr/bin/env python3
"""Start QR login: fetch a binding QR code, save its content to qr_content.txt
and render qr.png. Then run poll_login.py to wait for the scan."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ilink

HERE = ilink.HERE


def main():
    resp = ilink.get_qrcode()
    qrcode = resp.get("qrcode")
    content = resp.get("qrcode_img_content")
    if not qrcode or not content:
        print(f"ERROR: unexpected response keys: {list(resp.keys())}")
        return 1
    with open(os.path.join(HERE, "pending_login.json"), "w") as f:
        json.dump({"qrcode": qrcode}, f)
    os.chmod(os.path.join(HERE, "pending_login.json"), 0o600)
    with open(os.path.join(HERE, "qr_content.txt"), "w") as f:
        f.write(content)
    print("QR_READY")
    print(f"content_type: {'url' if content.startswith('http') else 'other'}")
    print(f"content_len: {len(content)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
