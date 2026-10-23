"""Servidor MCP do Leonidas para o Hermes Agent (stdio).

Expõe apenas ferramentas somente leitura, reaproveitando leonidas.status.
Não imprimir nada em stdout: o protocolo MCP usa stdout.
"""
from mcp.server.mcpserver import MCPServer

from leonidas.status.itens import ITENS

mcp = MCPServer("leonidas")


@mcp.tool()
def status_ram() -> str:
    """Informa quanto de memória RAM do computador está em uso."""
    medir, falar = ITENS["ram"]
    try:
        return falar(medir())
    except OSError:
        return "Não consegui medir isso agora."


if __name__ == "__main__":
    mcp.run()
