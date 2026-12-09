#!/usr/bin/env bash
set -euo pipefail
BASE=mlx-community/Qwen3-4B-Instruct-2507-4bit
mlx_lm.fuse --model $BASE --adapter-path ~/lora_out/adapters --save-path ~/lora_out/fused
[ -d ~/llama.cpp ] || git clone https://github.com/ggml-org/llama.cpp ~/llama.cpp
pip install -r ~/llama.cpp/requirements.txt
python3 ~/llama.cpp/convert_hf_to_gguf.py ~/lora_out/fused --outfile ~/lora_out/ttulk.gguf --outtype f16
[ -x ~/llama.cpp/build/bin/llama-quantize ] || (cd ~/llama.cpp && cmake -B build && cmake --build build --config Release -j)
~/llama.cpp/build/bin/llama-quantize ~/lora_out/ttulk.gguf ~/lora_out/ttulk-Q4_K_M.gguf Q4_K_M
echo "→ ~/.lmstudio/models/<폴더>/ 에 ttulk-Q4_K_M.gguf 복사 후 LM Studio 새로고침"
