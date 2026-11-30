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
        if urlparse(self.path).path != "/api/demo":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(size))
            text = str(payload.get("text", ""))[:500]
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
            body = json.dumps(response, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ValueError, json.JSONDecodeError) as exc:
            body = json.dumps({"error": str(exc)}).encode()
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, _format, *_args):
        pass


if __name__ == "__main__":
    print("ShopAhead demo: http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
