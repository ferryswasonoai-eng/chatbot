"""Simulator chat di terminal: python -m chatbotbsi.cli shopee"""

import sys

from .bot import Conversation
from .marketplace import MockMarketplace


def main():
    channel = sys.argv[1] if len(sys.argv) > 1 else "shopee"
    chat = Conversation(MockMarketplace(), channel, "buyer-1")
    while True:
        try:
            text = input("Pembeli: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text:
            print("Bot:", chat.reply(text) or "(dipegang admin)")


if __name__ == "__main__":
    main()
