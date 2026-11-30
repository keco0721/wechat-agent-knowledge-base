#!/usr/bin/env bash
# 一键安装：检查环境 → 建虚拟环境 → 装依赖 →（可选）安装 systemd 常驻服务
# 用法：
#   ./setup.sh             只装环境和依赖
#   ./setup.sh --service   顺带把守护进程装成 systemd 服务（需要 sudo）
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(pwd)"
BRIDGE="$ROOT/bridge"

echo "==> 检查环境"
command -v python3 >/dev/null || { echo "缺少 python3，请先安装 Python 3.10+"; exit 1; }
command -v curl >/dev/null || { echo "缺少 curl，请先安装 curl"; exit 1; }
PY_VER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || { echo "Python 版本过低（当前 $PY_VER），需要 3.10+"; exit 1; }
echo "    python3 $PY_VER, curl OK"

echo "==> 创建虚拟环境 bridge/.venv"
if [ ! -d "$BRIDGE/.venv" ]; then
  python3 -m venv "$BRIDGE/.venv" || {
    echo "创建 venv 失败。如果是 Debian/Ubuntu，可能需要先装：sudo apt install python3-venv"
    exit 1
  }
fi

echo "==> 安装依赖"
"$BRIDGE/.venv/bin/pip" install -q --upgrade pip
"$BRIDGE/.venv/bin/pip" install -q -r "$BRIDGE/requirements.txt"
echo "    依赖安装完成"

if [ "${1:-}" = "--service" ]; then
  echo "==> 安装 systemd 服务（需要 sudo）"
  UNIT=/etc/systemd/system/wechat-bridge.service
  sed -e "s|/path/to/wechat-agent-knowledge-base|$ROOT|g" \
      -e "s|^User=.*||" \
      "$BRIDGE/wechat-bridge.service.example" | sudo tee "$UNIT" >/dev/null
  # 以当前用户运行，避免 root 权限过大；如需 root，把下一行删掉并在 unit 里写 User=root
  if ! grep -q "^User=" "$UNIT"; then
    sudo sed -i "/^\[Service\]/a User=$(id -un)" "$UNIT"
  fi
  sudo systemctl daemon-reload
  sudo systemctl enable wechat-bridge >/dev/null 2>&1 || true
  echo "    服务已安装并设为开机自启。登录完成后启动它：sudo systemctl start wechat-bridge"
fi

cat <<EOF

安装完成 ✅ 接下来三步：

1) 扫码登录：
   cd bridge
   .venv/bin/python login.py        # 生成二维码内容
   .venv/bin/python render_qr.py    # 把二维码渲染成 qr.png，用微信扫它
   .venv/bin/python poll_login.py   # 等待确认，看到 LOGIN_CONFIRMED 即成功

2) 启动守护进程：
   .venv/bin/python bridge_daemon.py
   （装了 systemd 服务的话：sudo systemctl start wechat-bridge）

3) 给微信里的 ClawBot 联系人发条消息测试，再回复它：
   .venv/bin/python reply.py "收到，这是测试回复"
EOF
