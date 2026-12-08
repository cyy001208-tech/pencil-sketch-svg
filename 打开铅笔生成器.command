#!/bin/zsh
set -eu
skill_root="${0:A:h}"
for pencil_python in "$skill_root/.venv/bin/python" "$(command -v python3 || true)"; do
  if [[ -x "$pencil_python" ]] && "$pencil_python" -c 'import sys, fontTools, numpy; assert sys.version_info >= (3, 9)' >/dev/null 2>&1; then
    exec "$pencil_python" "$skill_root/scripts/serve_generator.py" "$@"
  fi
done
print -u2 '请先按 README.md 中的步骤安装 Python 3.9+、NumPy 和 fontTools，然后再打开生成器。'
read -r 'pencil_ack?按回车键退出。' || true
exit 1
