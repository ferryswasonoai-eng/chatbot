"""Agen berbasis Claude Managed Agents: satu session per percakapan pembeli."""

import json
import time
from pathlib import Path

import anthropic

from . import guard, tools

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".chatbotbsi.json"
MODEL = "claude-opus-5-6"
HANDOFF_REPLY = ("Baik Kak, saya teruskan ke admin kami ya supaya bisa ditangani langsung. "
                 "Nomor tiketnya {ticket}.")
FALLBACK_REPLY = "Maaf Kak, saya sambungkan ke admin dulu ya."


def setup(client):
    """Buat agent dan environment sekali, simpan ID-nya."""
    if STATE.exists():
        return json.loads(STATE.read_text())
    agent = client.beta.agents.create(
        name="ChatbotBSI",
        model=MODEL,
        system=(ROOT / "prompts" / "system.md").read_text(),
        tools=[{"type": "custom", **t, "permission_policy": {"type": "always_allow"}}
               for t in tools.TOOLS],
    )
    env = client.beta.environments.create(
        name="chatbotbsi", config={"type": "cloud", "networking": {"type": "limited"}})
    state = {"agent_id": agent.id, "environment_id": env.id}
    STATE.write_text(json.dumps(state))
    return state


class Conversation:
    """Satu pembeli di satu channel. Simpan objek ini per ID percakapan marketplace."""

    def __init__(self, client, market, channel, buyer_id):
        self.client, self.market = client, market
        self.channel, self.buyer_id = channel, buyer_id
        self.session_id = None
        self.handed_off = False
        self._done = {}  # event_id -> hasil tool, agar satu panggilan tidak dijalankan dua kali

    def reply(self, text):
        """Return balasan untuk pembeli, atau None jika sudah dipegang admin."""
        if self.handed_off:
            return None
        reason = guard.escalation_reason(text)
        if reason:
            ticket = self.market.create_ticket(
                self.channel, self.buyer_id, "lainnya",
                f"ESKALASI {reason}: {guard.mask_pii(text)}")
            self.handed_off = True
            return HANDOFF_REPLY.format(ticket=ticket["ticket_id"])
        answer = self._ask(guard.mask_pii(text))
        if answer or self.handed_off:
            return answer or FALLBACK_REPLY
        # Tidak ada jawaban (timeout atau ditolak): benar-benar serahkan ke admin.
        self.market.create_ticket(self.channel, self.buyer_id, "lainnya", "BOT TIDAK MENJAWAB")
        self.handed_off = True
        return FALLBACK_REPLY

    def _ask(self, text):
        sessions = self.client.beta.sessions
        if self.session_id is None:
            state = setup(self.client)
            self.session_id = sessions.create(
                agent=state["agent_id"],
                environment_id=state["environment_id"],
                async_tools={"type": "enabled"},
            ).id
        # Event giliran sebelumnya tidak ikut dihitung.
        seen = {e.id for e in sessions.events.list(self.session_id)}
        message = {"type": "user.message", "content": [{"type": "text", "text": text}]}
        parts = []
        deadline = time.monotonic() + 120
        sent = False
        while time.monotonic() < deadline:
            try:
                with sessions.events.stream(self.session_id) as stream:
                    if not sent:
                        sessions.events.send(self.session_id, events=[message])
                        sent = True
                    history = [e for e in sessions.events.list(self.session_id)
                               if e.processed_at]
                    for events in (history, stream):
                        for event in events:
                            if event.id in seen:
                                continue
                            seen.add(event.id)
                            if self._handle(event, parts):
                                return "\n".join(parts).strip()
            except anthropic.APIConnectionError:
                pass  # sambung ulang
            time.sleep(1)
        return "\n".join(parts).strip()

    def _handle(self, event, parts):
        """Return True jika giliran selesai."""
        if event.type == "agent.custom_tool_use" and event.evaluated_permission == "allow":
            self._run_tool(event)
        elif event.type == "agent.message":
            parts.extend(b.text for b in event.content if b.type == "text")
        elif event.type == "session.status_idle":
            return event.stop_reason.type != "requires_action"
        return event.type == "session.status_terminated"

    def _run_tool(self, event):
        if event.id not in self._done:
            self._done[event.id] = tools.execute(
                self.market, self.channel, self.buyer_id, event.name, event.input)
            if event.name == "handoff_to_human" and not self._done[event.id][1]:
                self.handed_off = True
        content, is_error = self._done[event.id]
        self.client.beta.sessions.events.send(self.session_id, events=[{
            "type": "user.custom_tool_result",
            "custom_tool_use_id": event.id,
            "content": [{"type": "text", "text": content}],
            "is_error": is_error,
        }])
