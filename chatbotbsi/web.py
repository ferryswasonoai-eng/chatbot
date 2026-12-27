"""Mockup chat di browser: python -m chatbotbsi.web lalu buka http://127.0.0.1:8000"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from . import aggregator
from .bot import Conversation
from .marketplace import CHANNELS, MockMarketplace
from .relay import Relay

PAGE = Path(__file__).parent / "static" / "index.html"
market = MockMarketplace()
chats = {}
relay = Relay()
DASHBOARD = PAGE.with_name("dashboard.html")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html")
        elif self.path == "/dashboard":
            self._send(200, DASHBOARD.read_bytes(), "text/html")
        elif self.path == "/api/dashboard":
            items = aggregator.monthly_estimates(aggregator.load())
            body = {"products": aggregator.top_products(items),
                    "sellers": aggregator.top_sellers(items),
                    "relay": list(relay.requests.values())}
            self._send(200, json.dumps(body).encode())
        else:
            self._send(404, b"{}")

    def do_POST(self):
        # Content-Type JSON wajib, agar halaman situs lain tidak bisa mengirim diam-diam.
        if self.path not in ("/chat", "/supplier") or self.headers.get("Content-Type") != "application/json":
            return self._send(404, b"{}")
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 4000)
            data = json.loads(self.rfile.read(length))
            if self.path == "/supplier":
                if not isinstance(data["ada"], bool):
                    raise ValueError("ada")
                reply = relay.answer(data["id"], data["ada"])
                return self._send(200, json.dumps({"reply": reply}).encode())
            channel, text = data["channel"], str(data["text"])
            if channel not in CHANNELS:
                raise ValueError(channel)
        except (ValueError, KeyError, TypeError):
            return self._send(400, b"{}")
        chat = chats.setdefault(channel, Conversation(market, channel, "buyer-1", relay))
        body = {"reply": chat.reply(text), "tickets": len(market.tickets)}
        self._send(200, json.dumps(body).encode())


if __name__ == "__main__":
    print("http://127.0.0.1:8000")
    HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
