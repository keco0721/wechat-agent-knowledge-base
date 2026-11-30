#!/usr/bin/env python3
"""Minimal iLink (WeChat ClawBot) client, implemented from Tencent's official
protocol doc in github.com/Tencent/openclaw-weixin (docs/protocol_zh_CN.md).

Supports text, voice (with transcription), images, files and video
(media is downloaded from the WeChat CDN and AES-128-ECB decrypted).
Credentials live in ./account.json (chmod 600) and are never printed.
"""
import base64
import json
import os
import random
import sys
import time
import urllib.request
import urllib.error

BASE = "https://ilinkai.weixin.qq.com"
CHANNEL_VERSION = "2.4.8"
BOT_AGENT = "OpenClaw"
HERE = os.path.dirname(os.path.abspath(__file__))
ACCOUNT_FILE = os.path.join(HERE, "account.json")
STATE_FILE = os.path.join(HERE, "state.json")


def client_version_code(version=CHANNEL_VERSION):
    major, minor, patch = (int(p) for p in version.split(".")[:3])
    return (major << 16) | (minor << 8) | patch


def common_headers():
    return {
        "iLink-App-Id": "bot",
        "iLink-App-ClientVersion": str(client_version_code()),
    }


def auth_headers(token=None):
    uin = base64.b64encode(str(random.getrandbits(32)).encode()).decode()
    h = {
        "Content-Type": "application/json",
        "AuthorizationType": "ilink_bot_token",
        "X-WECHAT-UIN": uin,
        **common_headers(),
    }
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def base_info():
    return {"channel_version": CHANNEL_VERSION, "bot_agent": BOT_AGENT}


def request(method, url, headers, body=None, timeout=40):
    # urllib can time out against this host in some environments; curl
    # works reliably, so requests shell out to curl.
    import subprocess

    cmd = ["curl", "-sS", "--max-time", str(timeout), "-X", method, url]
    for k, v in headers.items():
        cmd += ["-H", f"{k}: {v}"]
    if body is not None:
        cmd += ["-d", json.dumps(body)]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 10)
    if out.returncode != 0:
        raise RuntimeError(f"curl failed: {out.stderr.strip()[:300]}")
    return json.loads(out.stdout or "{}")


def post(path, token=None, body=None, base=None, timeout=40):
    body = dict(body or {})
    body["base_info"] = base_info()
    return request("POST", f"{base or BASE}/{path}", auth_headers(token), body, timeout)


# ---------- QR login ----------

def get_qrcode():
    # Per protocol: this call carries AuthorizationType + X-WECHAT-UIN but no
    # Authorization and no base_info.
    return request(
        "POST",
        f"{BASE}/ilink/bot/get_bot_qrcode?bot_type=3",
        auth_headers(),
        {"local_token_list": load_local_tokens()},
        timeout=20,
    )


def load_local_tokens():
    acct = load_account()
    if acct and acct.get("bot_token"):
        return [acct["bot_token"]]
    return []


def poll_qrcode_status(qrcode, base=None, verify_code=None):
    url = f"{base or BASE}/ilink/bot/get_qrcode_status?qrcode={urllib.parse.quote(qrcode)}"
    if verify_code:
        url += f"&verify_code={urllib.parse.quote(verify_code)}"
    try:
        return request("GET", url, common_headers(), None, timeout=40)
    except Exception:
        return {"status": "wait"}


# ---------- account storage ----------

def save_account(data):
    with open(ACCOUNT_FILE, "w") as f:
        json.dump(data, f)
    os.chmod(ACCOUNT_FILE, 0o600)


def load_account():
    if os.path.exists(ACCOUNT_FILE):
        with open(ACCOUNT_FILE) as f:
            return json.load(f)
    return None


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"get_updates_buf": ""}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


# ---------- bot API ----------

def notify_start(acct):
    return post("ilink/bot/msg/notifystart", acct["bot_token"], {}, acct.get("baseurl"))


def get_updates(acct, buf):
    return post(
        "ilink/bot/getupdates",
        acct["bot_token"],
        {"get_updates_buf": buf},
        acct.get("baseurl"),
        timeout=45,
    )


def send_text(acct, to_user_id, text, context_token=None):
    msg = {
        "from_user_id": "",
        "to_user_id": to_user_id,
        "client_id": f"muse-{int(time.time()*1000)}-{random.randint(0,9999)}",
        "message_type": 2,
        "message_state": 2,
        "item_list": [{"type": 1, "text_item": {"text": text}}],
    }
    if context_token:
        msg["context_token"] = context_token
    return post("ilink/bot/sendmessage", acct["bot_token"], {"msg": msg}, acct.get("baseurl"))


def extract_text(msg):
    parts = []
    for item in msg.get("item_list") or []:
        if item.get("type") == 1:
            t = (item.get("text_item") or {}).get("text")
            if t:
                parts.append(t)
        elif item.get("type") == 3:
            t = (item.get("voice_item") or {}).get("text")
            if t:
                parts.append(t)
    return "\n".join(parts)


# ---------- media download (CDN + AES-128-ECB) ----------

CDN_BASE = "https://novac2c.cdn.weixin.qq.com/c2c"
MEDIA_DIR = os.path.join(HERE, "media")


def _parse_aes_key(aes_key_b64):
    raw = base64.b64decode(aes_key_b64)
    if len(raw) == 16:
        return raw
    if len(raw) == 32:
        try:
            return bytes.fromhex(raw.decode("ascii"))
        except Exception:
            pass
    raise ValueError(f"unexpected aes_key length {len(raw)}")


def download_media_bytes(media):
    """Fetch encrypted bytes for a CDNMedia dict."""
    import subprocess
    import urllib.parse

    url = media.get("full_url")
    if not url:
        eqp = media.get("encrypt_query_param")
        if not eqp:
            raise ValueError("media has neither full_url nor encrypt_query_param")
        url = f"{CDN_BASE}/download?encrypted_query_param={urllib.parse.quote(eqp)}"
    out = subprocess.run(
        ["curl", "-sS", "--max-time", "60", url], capture_output=True, timeout=70
    )
    if out.returncode != 0:
        raise RuntimeError(f"cdn curl failed: {out.stderr.decode()[:200]}")
    return out.stdout


def decrypt_media(data, key):
    from Crypto.Cipher import AES

    plain = AES.new(key, AES.MODE_ECB).decrypt(data)
    if plain and plain[-1] <= 16:
        plain = plain[: -plain[-1]]
    return plain


def save_item_media(item, message_id):
    """Download+decrypt one media item; return local path or None.
    Item types: 2 image, 4 file, 5 video."""
    t = item.get("type")
    sub = {2: "image_item", 4: "file_item", 5: "video_item"}.get(t)
    if not sub:
        return None
    body = item.get(sub) or {}
    media = body.get("media") or {}
    if not media:
        return None
    # image_item may carry aeskey as hex; otherwise media.aes_key (base64)
    key = None
    if body.get("aeskey"):
        key = bytes.fromhex(body["aeskey"])
    elif media.get("aes_key"):
        key = _parse_aes_key(media["aes_key"])
    data = download_media_bytes(media)
    if key:
        data = decrypt_media(data, key)
    os.makedirs(MEDIA_DIR, exist_ok=True)
    name = body.get("file_name") or f"{message_id}-{t}"
    if t == 2 and "." not in name:
        name += ".jpg"
    path = os.path.join(MEDIA_DIR, name)
    with open(path, "wb") as f:
        f.write(data)
    return path


# ---------- media upload + send (CDN + AES-128-ECB) ----------
# Flow (mirrors Tencent's official implementation):
#   1. POST ilink/bot/getuploadurl with file md5/size + a fresh AES key
#   2. POST the AES-128-ECB encrypted bytes to the CDN upload URL;
#      the response header x-encrypted-param is the download reference
#   3. sendmessage with an image/file/video item pointing at that reference

UPLOAD_MEDIA_TYPES = {"image": 1, "video": 2, "file": 3}


def _encrypt_media(data, key):
    from Crypto.Cipher import AES

    pad = 16 - (len(data) % 16)
    return AES.new(key, AES.MODE_ECB).encrypt(data + bytes([pad]) * pad)


def _cdn_upload(ciphertext, url):
    """POST ciphertext to the CDN; return the x-encrypted-param header."""
    import subprocess
    import tempfile

    with tempfile.NamedTemporaryFile() as hf:
        out = subprocess.run(
            ["curl", "-sS", "--max-time", "120", "-X", "POST",
             "-H", "Content-Type: application/octet-stream",
             "--data-binary", "@-", "-D", hf.name, url],
            input=ciphertext, capture_output=True, timeout=130,
        )
        if out.returncode != 0:
            raise RuntimeError(f"cdn upload curl failed: {out.stderr.decode()[:200]}")
        hf.seek(0)
        headers = hf.read().decode("utf-8", "replace")
    for line in headers.splitlines():
        if line.lower().startswith("x-encrypted-param:"):
            return line.split(":", 1)[1].strip()
    raise RuntimeError(f"cdn upload: no x-encrypted-param in response headers: {headers[:200]}")


def upload_media(acct, to_user_id, path, kind="image"):
    """Upload a local file to the WeChat CDN. Returns the reference dict
    needed to build a media message item."""
    import hashlib
    import secrets
    import urllib.parse

    with open(path, "rb") as f:
        data = f.read()
    rawsize = len(data)
    cipher_size = ((rawsize // 16) + 1) * 16
    filekey = secrets.token_hex(16)
    aeskey = os.urandom(16)
    resp = post("ilink/bot/getuploadurl", acct["bot_token"], {
        "filekey": filekey,
        "media_type": UPLOAD_MEDIA_TYPES[kind],
        "to_user_id": to_user_id,
        "rawsize": rawsize,
        "rawfilemd5": hashlib.md5(data).hexdigest(),
        "filesize": cipher_size,
        "no_need_thumb": True,
        "aeskey": aeskey.hex(),
    }, acct.get("baseurl"))
    upload_url = (resp.get("upload_full_url") or "").strip()
    if not upload_url:
        upload_param = resp.get("upload_param")
        if not upload_param:
            raise RuntimeError(f"getuploadurl returned no upload URL: {str(resp)[:200]}")
        upload_url = (f"{CDN_BASE}/upload?encrypted_query_param="
                      f"{urllib.parse.quote(upload_param)}&filekey={filekey}")
    download_param = _cdn_upload(_encrypt_media(data, aeskey), upload_url)
    return {
        "filekey": filekey,
        "download_param": download_param,
        "aeskey_hex": aeskey.hex(),
        "raw_size": rawsize,
        "cipher_size": cipher_size,
    }


def send_media(acct, to_user_id, path, kind="image", text="",
               context_token=None, file_name=None):
    """Upload a local image/file/video and send it. Optional text goes as
    its own message first: the server rejects a mixed text+media item_list
    with ret -2 "invalid arguments" (verified live 2026-11-21) — the
    official implementation also sends one item per message."""
    if text:
        res = send_text(acct, to_user_id, text, context_token)
        if res.get("ret") not in (0, None):
            return res
    up = upload_media(acct, to_user_id, path, kind)
    media = {
        "encrypt_query_param": up["download_param"],
        # Per the official implementation: base64 of the hex string.
        "aes_key": base64.b64encode(up["aeskey_hex"].encode()).decode(),
        "encrypt_type": 1,
    }
    if kind == "image":
        item = {"type": 2, "image_item": {"media": media, "mid_size": up["cipher_size"]}}
    elif kind == "video":
        item = {"type": 5, "video_item": {"media": media, "video_size": up["cipher_size"]}}
    else:
        item = {"type": 4, "file_item": {
            "media": media,
            "file_name": file_name or os.path.basename(path),
            "len": str(up["raw_size"]),
        }}
    msg = {
        "from_user_id": "",
        "to_user_id": to_user_id,
        "client_id": f"muse-{int(time.time()*1000)}-{random.randint(0,9999)}",
        "message_type": 2,
        "message_state": 2,
        "item_list": [item],
    }
    if context_token:
        msg["context_token"] = context_token
    return post("ilink/bot/sendmessage", acct["bot_token"], {"msg": msg}, acct.get("baseurl"))
