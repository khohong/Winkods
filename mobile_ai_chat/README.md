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

## 여러 캐릭터
- 캐릭터는 `characters/*.json` (기본: 툴이, 미오). 채팅 화면 상단 드롭다운으로 선택, ＋ 버튼으로 새로 등록(자동으로 JSON 저장).
- 대화 기록·요약·호감도(0~100)는 (세션, 캐릭터)별로 분리 저장. 호감도는 `up_words`/`down_words` 키워드로 변하고, 구간(`tiers`)마다 말투 지시가 system에 들어감.
- JSON 필드: `intro`, `style`(말투 규칙), `rules`(핵심 규칙), `examples`(말투 예시 [사용자, 캐릭터]), `affection`(start/tiers/up_words/down_words).
- 3단계 학습 스크립트(`lora/`)는 기본 캐릭터(툴이)의 프롬프트를 사용.
