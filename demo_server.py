"""Local, dependency-free streaming demo: python demo_server.py"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from evaluate import Tools
from search import load_catalogue
from shop_ahead import Agent

ROOT = Path(__file__).resolve().parent
CATALOGUE = {p["product_id"]: p for p in load_catalogue()}
SESSIONS = {}


def new_session():
    tools = Tools()
    agent = Agent(tools)
    agent.start("live-demo")
    return {"tools": tools, "agent": agent, "words": [], "last": {}, "committed": None, "final": None}


def replay(session, words):
    session.update(new_session())
    for word in words:
        advance(session, word)


def advance(session, word):
    result = session["agent"].observe(word) or {}
    if result.get("commit"):
        session["committed"] = result["commit"]
    session["words"].append(word)
    session["last"] = {
        "word": word,
        "filters": result.get("filters", {}),
        "confidence": result.get("confidence", 0),
        "candidate_count": len(session["agent"].last_candidates),
        "decision": "commit" if session["committed"] else "wait",
        "product_id": session["committed"],
    }


def send_json(handler, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlparse(self.path).path != "/":
            self.send_error(404)
            return
        page = (ROOT / "demo.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        route = urlparse(self.path).path
        if route not in ("/api/demo", "/api/live", "/api/finish"):
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(size))
            text = str(payload.get("text", ""))[:500]
            if route in ("/api/live", "/api/finish"):
                session_id = str(payload.get("session_id", ""))
                if not session_id:
                    raise ValueError("Missing demo session.")
                if session_id not in SESSIONS:
                    SESSIONS[session_id] = new_session()
                session = SESSIONS[session_id]
                if route == "/api/live":
                    complete_words = text.split()
                    if text and not text[-1].isspace():
                        complete_words = complete_words[:-1]
                    if complete_words[:len(session["words"])] == session["words"]:
                        for word in complete_words[len(session["words"]):]:
                            advance(session, word)
                    elif complete_words != session["words"]:
                        replay(session, complete_words)
                    last = dict(session["last"])
                    if not last:
                        last = {"word": "", "filters": {}, "confidence": 0, "candidate_count": 0,
                                "decision": "wait", "product_id": None}
                    last.update({"searches": session["tools"].searches,
                                 "product": CATALOGUE.get(session["committed"]),
                                 "typing": "" if not text or text[-1].isspace() else text.split()[-1]})
                    send_json(self, 200, last)
                    return
                completed_words = text.split()
                if completed_words[:len(session["words"])] == session["words"]:
                    for word in completed_words[len(session["words"]):]:
                        advance(session, word)
                elif completed_words != session["words"]:
                    replay(session, completed_words)
                product_id = session["agent"].finish() or session["committed"]
                session["final"] = product_id
                send_json(self, 200, {"product_id": product_id, "product": CATALOGUE.get(product_id),
                                      "searches": session["tools"].searches})
                return
            words = text.split()
            if not words:
                raise ValueError("Enter a shopping request first.")
            tools = Tools()
            agent = Agent(tools)
            agent.start("demo")
            trace = []
            for word in words:
                result = agent.observe(word) or {}
                committed = result.get("commit")
                trace.append({
                    "word": word,
                    "filters": result.get("filters", {}),
                    "confidence": result.get("confidence", 0),
                    "candidate_count": len(agent.last_candidates),
                    "decision": "commit" if committed else "wait",
                    "product_id": committed,
                })
            product_id = agent.finish()
            response = {"trace": trace, "product": CATALOGUE.get(product_id), "product_id": product_id,
                        "searches": tools.searches}
            send_json(self, 200, response)
        except (ValueError, json.JSONDecodeError) as exc:
            send_json(self, 400, {"error": str(exc)})

    def log_message(self, _format, *_args):
        pass


if __name__ == "__main__":
    print("ShopAhead demo: http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
