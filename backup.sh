#!/usr/bin/env bash
# 备份到 GitHub：一次提交 + 推送，历史只追加不覆盖，任何一次改动都能 git revert。
#
# 用法:
#   tools/backup.sh "polish: 说明这次改了什么"
#
# 凭据（二选一）:
#   1) 环境变量 GITHUB_TOKEN（推荐，配好 credential helper 后直接用）
#   2) ~/.git-credentials 或 git config --global credential.helper store
set -euo pipefail

cd "$(dirname "$0")/.."

MSG="${1:-chore: update $(date +%F %H:%M)}"

git add -A
if git diff --cached --quiet; then
  echo "工作区没有改动，跳过提交"
  exit 0
fi

git commit -m "$MSG"
git -c http.version=HTTP/1.1 push origin main

echo "已推送 -> $(git log --oneline -1)"
echo "回退上一次改动: git revert --no-edit HEAD   （或 git reset --hard HEAD~1 后再推）"
