"""Server MCP (stdio) untuk tool toko, dipakai klien MCP lain: python -m chatbotbsi.mcp_server

channel dan buyer_id diambil dari environment variable proses, bukan dari model.
"""

import os

from mcp.server import MCPServer

from . import tools
from .marketplace import MockMarketplace

server = MCPServer("chatbotbsi-store")
market = MockMarketplace()


def _run(name, **args):
    content, _ = tools.execute(
        market, os.environ.get("CHATBOTBSI_CHANNEL", "shopee"),
        os.environ.get("CHATBOTBSI_BUYER", "buyer-1"), name, args)
    return content


@server.tool()
def search_products(query: str) -> str:
    """Cari produk di katalog toko."""
    return _run("search_products", query=query)


@server.tool()
def check_stock(sku: str) -> str:
    """Cek stok dan harga terkini satu SKU."""
    return _run("check_stock", sku=sku)


@server.tool()
def get_order(order_id: str) -> str:
    """Lihat status pesanan milik pembeli ini."""
    return _run("get_order", order_id=order_id)


@server.tool()
def create_complaint_ticket(category: str, summary: str, order_id: str = "") -> str:
    """Catat komplain. category: barang_rusak, salah_kirim, belum_sampai, refund, lainnya."""
    return _run("create_complaint_ticket", category=category, summary=summary, order_id=order_id)


if __name__ == "__main__":
    server.run()
