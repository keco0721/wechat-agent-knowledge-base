#!/usr/bin/env bash
# 知识库自动同步：知识库文件夹有改动时，自动 git 提交并推送。
# 用法：
#   ./kb_sync.sh /path/to/knowledge-base          同步一次
#   # 放进 crontab 每 10 分钟跑一次：
#   # */10 * * * * /path/to/tools/kb_sync.sh /path/to/knowledge-base >> /tmp/kb_sync.log 2>&1
#
# 前提：知识库已是一个 git 仓库且配好远程（如 GitHub 私有仓库）。
# 没有改动时什么都不做；不是 git 仓库或推送失败会明确报错，不会假装成功。
set -uo pipefail

KB="${1:-}"
if [ -z "$KB" ] || [ ! -d "$KB" ]; then
  echo "用法：$0 /path/to/knowledge-base"
  exit 1
fi
cd "$KB"

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "错误：$KB 不是 git 仓库。先 git init 并配好远程再同步。"
  exit 1
fi

if [ -z "$(git status --porcelain)" ]; then
  echo "无改动，跳过。"
  exit 0
fi

git add -A
git commit -q -m "知识库自动同步 $(date '+%Y-%m-%d %H:%M')"
# 先按上游推；没设上游时自动绑定当前分支再推
if git push -q 2>/tmp/kb_sync_push_err || git push -q -u origin HEAD 2>>/tmp/kb_sync_push_err; then
  echo "已提交并推送：$(git log -1 --oneline)"
else
  echo "错误：本地已提交，但推送失败：$(cat /tmp/kb_sync_push_err)"
  exit 1
fi
