import asyncio
import json
from types import SimpleNamespace as NS

from chatbotbsi import agent, guard, tools
from chatbotbsi.marketplace import MockMarketplace


def run(name, args, channel="shopee", buyer="buyer-1"):
    content, is_error = tools.execute(MockMarketplace(), channel, buyer, name, args)
    return json.loads(content), is_error


def test_stock_per_channel():
    assert run("check_stock", {"sku": "BSI-TB-750"})[0]["stock"] == 0
    assert run("check_stock", {"sku": "BSI-TB-750"}, channel="tiktok")[0]["stock"] == 7


def test_order_of_other_buyer_hidden():
    assert run("get_order", {"order_id": "SP-1001"})[1] is False
    assert run("get_order", {"order_id": "SP-1001"}, buyer="orang-lain")[1] is True


def test_bad_input_is_error_not_crash():
    assert run("check_stock", {})[1] is True
    assert run("tidak_ada", {})[1] is True


def test_mask_pii():
    out = guard.mask_pii("wa 0812-3456-7890, a@b.co, nik 3171234567890001, pesanan SP-1001")
    assert "3456" not in out and "a@b.co" not in out and "317123" not in out
    assert "SP-1001" in out


def test_escalation_skips_model():
    market = MockMarketplace()
    chat = agent.Conversation(None, market, "shopee", "buyer-1")
    assert "TKT-0001" in chat.reply("Saya mau lapor polisi")
    assert chat.reply("halo") is None
    assert len(market.tickets) == 1
    assert guard.escalation_reason("tumblernya ada stok?") is None


class FakeSessions:
    """Meniru satu giliran: agent memanggil check_stock, lalu menjawab."""

    def __init__(self):
        self.sent = []
        self.events = self

    def create(self, **kwargs):
        return NS(id="sesn_1")

    def list(self, session_id):
        return []

    def send(self, session_id, events):
        self.sent.extend(events)

    def stream(self, session_id):
        events = [
            NS(id="e1", type="agent.custom_tool_use", name="check_stock",
               input={"sku": "BSI-TB-500"}, evaluated_permission="allow"),
            NS(id="e2", type="session.status_idle", stop_reason=NS(type="requires_action")),
            NS(id="e3", type="agent.message",
               content=[NS(type="text", text="Ready, Kak.")]),
            NS(id="e4", type="session.status_idle", stop_reason=NS(type="end_turn")),
        ]

        class Stream:
            def __enter__(self):
                return iter(events)

            def __exit__(self, *exc):
                return False

        return Stream()


def test_agent_loop_runs_tool(monkeypatch):
    monkeypatch.setattr(agent, "setup", lambda c: {"agent_id": "a", "environment_id": "e"})
    sessions = FakeSessions()
    client = NS(beta=NS(sessions=sessions))
    chat = agent.Conversation(client, MockMarketplace(), "shopee", "buyer-1")
    assert chat.reply("tumbler 500 ada?") == "Ready, Kak."
    result = [e for e in sessions.sent if e["type"] == "user.custom_tool_result"]
    assert json.loads(result[0]["content"][0]["text"])["stock"] == 12


def test_mcp_server_lists_tools():
    from chatbotbsi.mcp_server import server
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert {"check_stock", "get_order"} <= names
