#!/usr/bin/env python3
"""Render the login QR content (qr_content.txt, written by login.py) into
qr.png in this folder, so you can scan it with WeChat."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ilink

HERE = ilink.HERE


def main():
    src = os.path.join(HERE, "qr_content.txt")
    if not os.path.exists(src):
        print("NO_QR_CONTENT: run login.py first")
        return 1
    with open(src) as f:
        content = f.read().strip()
    import qrcode

    img = qrcode.make(content)
    out = os.path.join(HERE, "qr.png")
    img.save(out)
    print(f"QR_SAVED {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
