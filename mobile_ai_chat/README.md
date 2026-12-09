# mobile_ai_chat (툴툴 캐릭터 채팅)
맥미니에서 `~/mobile_ai_chat`으로 두고 사용한다.

```bash
# 0) 모델 확인
curl -s http://127.0.0.1:1234/v1/models | python3 -m json.tool
# 1·2단계: 프롬프트(persona.json) + 샘플링(config.py) 이미 적용됨
python3 server.py   # 기본 모델 qwen-3.6-annihilated (다른 모델: LM_MODEL=모델id python3 server.py)      # 폰: http://<맥미니IP>:8000
```
- 기존 대화 DB가 있으면 `db.py`의 스키마에 맞춰 옮기거나 `DB_PATH`로 분리(기존 데이터는 삭제하지 않는다).
- 설교/면책 응답은 자동 폐기 후 최대 2회 재생성, 20턴마다 요약을 system에 삽입(최근 8턴 유지).
- 3단계(선택): `lora/gen_candidates.py` → 사람 검수 → `seed.jsonl` → `make_dataset.py` → `train.sh` → `fuse_quantize.sh` → `compare.py`.
