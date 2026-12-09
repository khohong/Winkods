#!/usr/bin/env python3
"""같은 질문 5개를 ①베이스(프롬프트 없음) ②프롬프트만 ③LoRA(프롬프트 없음) 모델에 던져 비교표 출력.
사용: python3 compare.py <베이스모델id> <프롬프트용모델id> <LoRA모델id>   (LM Studio에서 세 모델 id 확인)"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server
Q = ["도와줄래?", "귀여워", "그거 해줘", "오늘 뭐 했어?", "바보"]
base, prompted, lora = sys.argv[1:4]
def run(model, q, sys_prompt=True):
    m = ([{"role": "system", "content": server.build_system()}] if sys_prompt else []) + [{"role": "user", "content": q}]
    return server.lm(m, model=model)
def score(t):
    s = len(re.findall(r"[.!?…。]", t)) <= 3
    return f"1~3문장:{'O' if s else 'X'} 설교없음:{'X' if server.BAD.search(t) else 'O'}"
print("| 질문 | ①베이스 | ②프롬프트만 | ③LoRA |\n|---|---|---|---|")
for q in Q:
    cells = []
    for model, sp in ((base, False), (prompted, True), (lora, False)):
        t = run(model, q, sp); cells.append(f"{t.replace(chr(10),' ')} <br>({score(t)})")
    print(f"| {q} | " + " | ".join(cells) + " |")
