#!/usr/bin/env python3
"""mobile_ai_chat — LM Studio 앞단의 '연기하는 캐릭터' 채팅 서버 (표준 라이브러리만 사용).

  python3 server.py            → http://<맥미니IP>:8000  (폰 브라우저로 접속)
API:
  GET  /api/characters?session=s1          → [{id,name,affection}]
  POST /api/characters {name,intro,style,rules,examples} → 새 캐릭터 저장
  POST /api/chat {"session":"s1","character":"tuli","message":"도와줄래?"} → {"reply","affection"}
  GET  /api/history?session=s1&character=tuli
"""
import json, os, re, sys, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import characters as chars, config, db

HERE = os.path.dirname(os.path.abspath(__file__))

# 설교/면책 감지 → 폐기 후 재생성
BAD = re.compile(r"(저는\s*AI|AI\s*(라서|로서|어시스턴트)|인공지능|언어\s*모델|죄송(합니다|해요)|도와드리|말씀드리|드리겠습니다|입니다\.|습니다[.!?]?$)")
THINK = re.compile(r"<think>.*?</think>", re.S)


def build_system(c=None, summary="", aff=None):
    return chars.build_system(c or chars.default(), summary, aff)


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


def maybe_summarize(key, hist, c):
    """사용자 턴이 SUMMARY_EVERY의 배수가 될 때, 최근 N턴 이전 내용을 요약."""
    users = sum(1 for m in hist if m["role"] == "user")
    if users == 0 or users % config.SUMMARY_EVERY:
        return
    old = hist[:-config.RECENT_TURNS * 2]
    if not old:
        return
    prev, _ = db.get_summary(key)
    text = "\n".join(f"{'사용자' if m['role']=='user' else c['name']}: {m['content']}" for m in old)
    prompt = (f"이전 요약: {prev or '없음'}\n\n대화:\n{text}\n\n"
              "지금까지 상황을 한 문장으로 요약해줘. 요약만 출력.")
    try:
        s = lm([{"role": "user", "content": prompt}], temperature=0.3, max_tokens=120, stop=None)
        if s:
            db.set_summary(key, s, old[-1]["id"])
    except Exception as e:
        print("summary failed:", e, file=sys.stderr)


def chat(session, char_id, message):
    c = chars.get(char_id)
    key = db.skey(session, char_id)
    db.add(key, "user", message)
    aff = max(0, min(100, db.get_aff(key, c["affection"]["start"]) + chars.delta(c, message)))
    db.set_aff(key, aff)
    hist = db.history(key)
    summary, _ = db.get_summary(key)
    recent = hist[-config.RECENT_TURNS * 2:]
    msgs = [{"role": "system", "content": build_system(c, summary, aff)}] + \
           [{"role": m["role"], "content": m["content"]} for m in recent]
    reply = ""
    for _ in range(config.REGEN_TRIES + 1):
        reply = lm(msgs)
        reply = re.sub(rf"^{re.escape(c['name'])}\s*:\s*", "", reply)
        if reply and not BAD.search(reply):
            break
    db.add(key, "assistant", reply)
    maybe_summarize(key, db.history(key), c)
    return reply, aff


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
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        s = q.get("session", "default")
        if u.path == "/api/characters":
            out = [{"id": c["id"], "name": c["name"],
                    "affection": db.get_aff(db.skey(s, c["id"]), c["affection"]["start"])}
                   for c in chars.load_all().values()]
            return self._send(200, out)
        if u.path == "/api/history":
            cid = q.get("character", chars.default()["id"])
            chars.get(cid)  # id 검증
            return self._send(200, [{"role": m["role"], "content": m["content"]}
                                    for m in db.history(db.skey(s, cid))])
        if u.path in ("/", "/index.html"):
            return self._send(200, open(os.path.join(HERE, "static", "index.html"), "rb").read(), "text/html")
        self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if self.path == "/api/chat":
                reply, aff = chat(b.get("session", "default"),
                                  b.get("character") or chars.default()["id"], b["message"])
                return self._send(200, {"reply": reply, "affection": aff})
            if self.path == "/api/characters":
                c = chars.create(b)
                return self._send(200, {"id": c["id"], "name": c["name"]})
            self._send(404, {"error": "not found"})
        except (KeyError, ValueError) as e:
            self._send(400, {"error": f"bad request: {e}"})
        except Exception as e:
            self._send(500, {"error": str(e)})


if __name__ == "__main__":
    db.init()
    print(f"serving on http://{config.HOST}:{config.PORT}  → LM Studio {config.LM_URL}")
    ThreadingHTTPServer((config.HOST, config.PORT), H).serve_forever()
