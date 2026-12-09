import os

LM_URL = os.environ.get("LM_URL", "http://127.0.0.1:1234/v1")
MODEL = os.environ.get("LM_MODEL", "qwen-3.6-annihilated")  # 빈 문자열이면 /v1/models 첫 번째 모델 사용
HOST = os.environ.get("HOST", "0.0.0.0")  # 폰에서 접속하려면 0.0.0.0
PORT = int(os.environ.get("PORT", "8000"))
DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "chat.db"))

# 2단계: 샘플링 파라미터
SAMPLING = {
    "temperature": 0.9,
    "top_p": 0.95,
    "top_k": 40,
    "repeat_penalty": 1.05,      # llama.cpp 계열 이름
    "repetition_penalty": 1.05,  # OpenAI 호환 별칭 (서버가 모르는 키는 무시)
    "presence_penalty": 0.3,
    "max_tokens": 200,
    "stop": ["\n사용자:", "\n["],
}

# 1단계 추가: 요약
RECENT_TURNS = 8        # system에 붙이지 않고 그대로 보내는 최근 턴 수(user+assistant = 1턴)
SUMMARY_EVERY = 20      # 이만큼 턴이 쌓일 때마다 이전 내용 요약 갱신
REGEN_TRIES = 2         # 설교/면책 감지 시 재생성 횟수
