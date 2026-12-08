#!/usr/bin/env bash
set -euo pipefail

# Sync this medical-writing-style directory to one or more target skill directories.
# Defaults to --dry-run (preview only). Pass --apply to perform actual sync.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

APPLY=0
TARGETS=()

usage() {
  cat <<EOF
用法:
  bash scripts/sync_skills.sh [--apply] <目标目录1> [目标目录2 ...]

说明:
  - 默认以 dry-run 模式运行，仅显示将要同步或删除的文件差异。
  - 传入 --apply 后才会实际写入目标目录。
  - 为防止误删无关目录，目标目录名必须为 medical-writing-style。

示例:
  bash scripts/sync_skills.sh ~/.codex/skills/medical-writing-style
  bash scripts/sync_skills.sh --apply ~/.codex/skills/medical-writing-style ~/.copilot/skills/medical-writing-style
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply)
      APPLY=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      TARGETS+=("$1")
      shift
      ;;
  esac
done

if [[ ${#TARGETS[@]} -eq 0 ]]; then
  usage
  exit 1
fi

for raw_target in "${TARGETS[@]}"; do
  target="${raw_target%/}"
  base="$(basename "$target")"
  if [[ "$base" != "medical-writing-style" ]]; then
    echo "错误: 为安全起见，目标目录名必须为 medical-writing-style，当前为: $target" >&2
    exit 2
  fi

  src_real="$(cd "$SOURCE_DIR" && pwd -P)"
  if [[ -d "$target" ]]; then
    dst_real="$(cd "$target" && pwd -P)"
    if [[ "$src_real" == "$dst_real" ]]; then
      echo "跳过源目录自身: $target"
      continue
    fi
  fi

  RSYNC_FLAGS=(-av --delete --exclude='.git' --exclude='.DS_Store' --exclude='__pycache__' --exclude='*.pyc')
  if [[ $APPLY -eq 0 ]]; then
    RSYNC_FLAGS+=(--dry-run --itemize-changes)
    echo "=== [DRY-RUN] 预览同步: ${SOURCE_DIR} -> ${target} ==="
  else
    mkdir -p "$target"
    echo "=== [APPLY] 正在同步: ${SOURCE_DIR} -> ${target} ==="
  fi

  rsync "${RSYNC_FLAGS[@]}" "${SOURCE_DIR}/" "${target}/"
done

if [[ $APPLY -eq 0 ]]; then
  echo ""
  echo "提示: 以上为 dry-run 预览，未修改任何文件。确认无误后加 --apply 执行。"
fi
