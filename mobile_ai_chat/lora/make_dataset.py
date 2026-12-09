#!/usr/bin/env python3
"""seed.jsonl(사람이 검수한 대화) → ~/lora_data/{train,valid}.jsonl (90/10).
seed 한 줄: {"turns":[["도와줄래?","*팔짱* 하아... 또?"],["귀여워","뭐야 갑자기."]]}
- 설교/면책/장문(>200자) 및 개인정보(전화번호·이메일) 패턴은 자동 제외.
"""
import json, os, random, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from server import build_system  # 같은 시스템 프롬프트 사용

BAD = re.compile(r"(저는\s*AI|AI\s*(라서|로서)|인공지능|죄송|도와드리|말씀드리|\d{2,3}-\d{3,4}-\d{4}|[\w.]+@[\w.]+)")
src = sys.argv[1] if len(sys.argv) > 1 else "seed.jsonl"
out = os.path.expanduser("~/lora_data"); os.makedirs(out, exist_ok=True)
rows = []
for line in open(src, encoding="utf-8"):
    t = json.loads(line)["turns"]
    if any(BAD.search(a) or len(a) > 200 for _, a in t): continue
    m = [{"role": "system", "content": build_system()}]
    for u, a in t: m += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    rows.append({"messages": m})
random.seed(0); random.shuffle(rows)
k = max(1, len(rows) // 10)
for name, part in (("valid", rows[:k]), ("train", rows[k:])):
    with open(f"{out}/{name}.jsonl", "w", encoding="utf-8") as f:
        for r in part: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"전체 {len(rows)} → train {len(rows)-k} / valid {k}  (최소 100개 권장)")
