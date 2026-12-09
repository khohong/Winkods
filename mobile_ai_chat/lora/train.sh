#!/usr/bin/env bash
# M4 16GB 기준. iters ≈ train 개수 × 3~5 (기본 600)
set -euo pipefail
ITERS=${ITERS:-600}
BASE=mlx-community/Qwen3-4B-Instruct-2507-4bit
pip install -U mlx-lm
mlx_lm.lora --model $BASE --train --data ~/lora_data --batch-size 1 --num-layers 16 \
  --iters $ITERS --learning-rate 1e-5 --max-seq-length 1024 --adapter-path ~/lora_out/adapters 2>&1 | tee ~/lora_out_train.log
grep -i "val loss" ~/lora_out_train.log | tail -3
