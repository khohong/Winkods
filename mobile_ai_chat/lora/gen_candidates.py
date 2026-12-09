#!/usr/bin/env python3
"""1단계 프롬프트로 후보 생성 → candidates.jsonl. 사람이 좋은 줄만 골라 seed.jsonl에 옮긴다(생성→검수→채택)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server
PROMPTS = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]  # 한 줄에 사용자 발화 하나
with open("candidates.jsonl", "w", encoding="utf-8") as f:
    for p in PROMPTS:
        r = server.lm([{"role": "system", "content": server.build_system()}, {"role": "user", "content": p}])
        f.write(json.dumps({"turns": [[p, r]]}, ensure_ascii=False) + "\n"); print(p, "→", r)
