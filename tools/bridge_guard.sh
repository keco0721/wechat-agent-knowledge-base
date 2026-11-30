#!/usr/bin/env bash
# 桥接守护进程健康检查：发现 bridge_daemon.py 没在跑就把它拉起来。
# 设计成给 cron 每分钟调用一次：正常时完全安静，只有真出问题才输出/记录。
#
#   * * * * * /path/to/tools/bridge_guard.sh >> /path/to/bridge/guard.log 2>&1
#
# 恢复策略（按顺序）：
#   1. 装了 systemd 服务（wechat-bridge）→ systemctl start 它
#   2. 没装服务 → 用 venv 的 python 以 nohup 方式直接拉起守护进程
#
# 可用环境变量 BRIDGE_DIR 覆盖桥所在目录（默认是本脚本上级目录的 bridge/）。
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BRIDGE_DIR="${BRIDGE_DIR:-$ROOT/bridge}"
PY="$BRIDGE_DIR/.venv/bin/python"
[ -x "$PY" ] || PY="python3"

# 只认本项目这个路径下的守护进程，避免机器上别的同名进程干扰判断
PATTERN="$BRIDGE_DIR/bridge_daemo[n].py"
if pgrep -f "$PATTERN" >/dev/null 2>&1; then
  exit 0  # 正在运行，安静退出
fi

echo "[guard $(date '+%Y-%m-%d %H:%M:%S')] 守护进程不在运行，尝试恢复"

if systemctl list-unit-files wechat-bridge.service >/dev/null 2>&1 \
   && systemctl list-unit-files wechat-bridge.service | grep -q wechat-bridge; then
  if systemctl start wechat-bridge 2>/dev/null || sudo -n systemctl start wechat-bridge 2>/dev/null; then
    echo "[guard] 已通过 systemd 拉起 wechat-bridge"
    exit 0
  fi
  echo "[guard] systemd 拉起失败，改走 nohup 兜底"
fi

cd "$BRIDGE_DIR"
nohup "$PY" "$BRIDGE_DIR/bridge_daemon.py" >> daemon.log 2>&1 &
sleep 2
if pgrep -f "$PATTERN" >/dev/null 2>&1; then
  echo "[guard] 已用 nohup 拉起守护进程"
else
  echo "[guard] 恢复失败：守护进程仍未运行，请手动检查 $BRIDGE_DIR/daemon.log"
  exit 1
fi
