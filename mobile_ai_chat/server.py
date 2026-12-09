#!/usr/bin/env python3
"""mobile_ai_chat — LM Studio 앞단의 '연기하는 캐릭터' 채팅 서버 (표준 라이브러리만 사용).

  python3 server.py            → http://<맥미니IP>:8000  (폰 브라우저로 접속)
API:
  POST /api/chat   {"session":"s1","message":"도와줄래?"} → {"reply": "..."}
  GET  /api/history?session=s1
"""
import json, os, re, sys, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import config, db

HERE = os.path.dirname(os.path.abspath(__file__))
PERSONA = json.load(open(os.path.join(HERE, "persona.json"), encoding="utf-8"))

# 설교/면책 감지 → 폐기 후 재생성
BAD = re.compile(r"(저는\s*AI|AI\s*(라서|로서|어시스턴트)|인공지능|언어\s*모델|죄송(합니다|해요)|도와드리|말씀드리|드리겠습니다|입니다\.|습니다[.!?]?$)")
THINK = re.compile(r"<think>.*?</think>", re.S)


def build_system(summary=""):
    s = PERSONA["system_template"].format(name=PERSONA["name"])
    if summary:
        s += "\n\n[지금까지의 상황 요약]\n" + summary
    return s


def lm(messages, **over):
    body = {"model": get_model(), "messages": messages, **config.SAMPLING, **over}
    req = urllib.request.Request(config.LM_URL + "/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        txt = json.load(r)["choices"][0]["message"]["content"]
    return THINK.sub("", txt).strip()


_model = config.MODEL
def get_model():
    global _model
    if not _model:
        with urllib.request.urlopen(config.LM_URL + "/models", timeout=10) as r:
            _model = json.load(r)["data"][0]["id"]
    return _model


def maybe_summarize(session, hist):
    """사용자 턴이 SUMMARY_EVERY의 배수가 될 때, 최근 N턴 이전 내용을 요약."""
    users = sum(1 for m in hist if m["role"] == "user")
    if users == 0 or users % config.SUMMARY_EVERY:
        return
    old = hist[:-config.RECENT_TURNS * 2]
    if not old:
        return
    prev, _ = db.get_summary(session)
    text = "\n".join(f"{'사용자' if m['role']=='user' else PERSONA['name']}: {m['content']}" for m in old)
    prompt = (f"이전 요약: {prev or '없음'}\n\n대화:\n{text}\n\n"
              "지금까지 상황을 한 문장으로 요약해줘. 요약만 출력.")
    try:
        s = lm([{"role": "user", "content": prompt}], temperature=0.3, max_tokens=120, stop=None)
        if s:
            db.set_summary(session, s, old[-1]["id"])
    except Exception as e:
        print("summary failed:", e, file=sys.stderr)


def chat(session, message):
    db.add(session, "user", message)
    hist = db.history(session)
    summary, _ = db.get_summary(session)
    recent = hist[-config.RECENT_TURNS * 2:]
    msgs = [{"role": "system", "content": build_system(summary)}] + \
           [{"role": m["role"], "content": m["content"]} for m in recent]
    reply = ""
    for _ in range(config.REGEN_TRIES + 1):
        reply = lm(msgs)
        reply = re.sub(rf"^{re.escape(PERSONA['name'])}\s*:\s*", "", reply)
        if reply and not BAD.search(reply):
            break
    db.add(session, "assistant", reply)
    maybe_summarize(session, db.history(session))
    return reply


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/api/history":
            s = urllib.parse.parse_qs(u.query).get("session", ["default"])[0]
            return self._send(200, [{"role": m["role"], "content": m["content"]} for m in db.history(s)])
        if u.path in ("/", "/index.html"):
            return self._send(200, open(os.path.join(HERE, "static", "index.html"), "rb").read(), "text/html")
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/chat":
            return self._send(404, {"error": "not found"})
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            self._send(200, {"reply": chat(b.get("session", "default"), b["message"])})
        except Exception as e:
            self._send(500, {"error": str(e)})


if __name__ == "__main__":
    db.init()
    print(f"serving on http://{config.HOST}:{config.PORT}  → LM Studio {config.LM_URL}")
    ThreadingHTTPServer((config.HOST, config.PORT), H).serve_forever()
