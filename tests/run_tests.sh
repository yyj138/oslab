#!/usr/bin/env bash
# 编译并运行全部核对测试（在项目根目录或任意位置执行均可）
set -e
cd "$(dirname "$0")/.."
make
python3 tests/verify.py ./vm