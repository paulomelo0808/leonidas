"""Servidor MCP do Leonidas para o Hermes Agent (stdio).

Expõe apenas ferramentas somente leitura, reaproveitando leonidas.status.
Não imprimir nada em stdout: o protocolo MCP usa stdout.
"""
from mcp.server.mcpserver import MCPServer

from leonidas.status.itens import ITENS

mcp = MCPServer("leonidas")


def _status(item: str) -> str:
    medir, falar = ITENS[item]
    try:
        return falar(medir())
    except OSError:
        return "Não consegui medir isso agora."


@mcp.tool()
def status_ram() -> str:
    """Informa quanto de memória RAM do computador está em uso."""
    return _status("ram")


@mcp.tool()
def status_cpu() -> str:
    """Informa o uso atual da CPU (processador) do computador."""
    return _status("cpu")


@mcp.tool()
def status_disco() -> str:
    """Informa quanto espaço livre há no disco do computador."""
    return _status("disco")


@mcp.tool()
def status_internet() -> str:
    """Informa se o computador está conectado à internet."""
    return _status("internet")


@mcp.tool()
def status_ip() -> str:
    """Informa o endereço de IP do computador na rede."""
    return _status("ip")


@mcp.tool()
def status_processos() -> str:
    """Informa os programas que mais usam memória no computador."""
    return _status("processos")


if __name__ == "__main__":
    mcp.run()
