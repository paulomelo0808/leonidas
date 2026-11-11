"""Servidor MCP do Leonidas para o Hermes Agent (stdio).

Expõe apenas ferramentas de leitura e ações reversíveis, reaproveitando o
código do Leonidas. Não expõe fechar, mover nem apagar.
Não imprimir nada em stdout: o protocolo MCP usa stdout.
"""
import subprocess

from mcp.server.mcpserver import MCPServer

from leonidas.arquivos.leitura import texto as arquivo_texto
from leonidas.memoria.busca import texto as busca_texto
from leonidas.memoria.capacidades import texto as capacidades_texto
from leonidas.memoria.estado import texto as estado_texto
from leonidas.projetos.git_status import texto as git_texto
from leonidas.skills.janelas import janela
from leonidas.skills.status import app_aberto
from leonidas.status.itens import ITENS

mcp = MCPServer("leonidas")


def _status(item: str) -> str:
    medir, falar = ITENS[item]
    try:
        return falar(medir())
    except OSError:
        return "Não consegui medir isso agora."


def _janela(acao: str, alvo: str) -> str:
    try:
        return janela(acao, alvo.strip() or None)
    except (OSError, subprocess.SubprocessError):
        return "Não consegui controlar as janelas agora."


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


@mcp.tool()
def programa_aberto(nome: str) -> str:
    """Informa se um programa está aberto. nome: nome do programa, por exemplo chrome."""
    try:
        return app_aberto(nome)
    except (OSError, subprocess.SubprocessError):
        return "Não consegui verificar isso agora."


@mcp.tool()
def janela_maximizar(alvo: str = "") -> str:
    """Maximiza a janela de um programa. alvo: nome do programa, por exemplo chrome; vazio para a janela em foco."""
    return _janela("maximizar", alvo)


@mcp.tool()
def janela_minimizar(alvo: str = "") -> str:
    """Minimiza a janela de um programa. alvo: nome do programa, por exemplo chrome; vazio para a janela em foco."""
    return _janela("minimizar", alvo)


@mcp.tool()
def janela_restaurar(alvo: str = "") -> str:
    """Restaura a janela de um programa ao tamanho normal. alvo: nome do programa, por exemplo chrome; vazio para a janela em foco."""
    return _janela("restaurar", alvo)


@mcp.tool()
async def leo_sobre(assunto: str = "") -> str:
    """Explica o que o Leonidas consegue fazer, com exemplos de frases, lido do código real. assunto: opcional, por exemplo arquivos, janelas, cérebro ou fechar; vazio dá o resumo. Use sempre que perguntarem o que você consegue ou sabe fazer, ou como pedir algo, antes de dizer que não tem uma ferramenta."""
    ferramentas = [(t.name, t.description or "") for t in await mcp.list_tools()]
    return capacidades_texto(assunto, ferramentas)


@mcp.tool()
def git_status(projeto: str = "") -> str:
    """Mostra o estado do git dos projetos. projeto: nome do projeto, por exemplo leonidas; sempre informe quando o Paulo citar um projeto, e deixe vazio só para resumir todos."""
    try:
        return git_texto(projeto)
    except (OSError, subprocess.SubprocessError):
        return "Não consegui consultar o git agora."


@mcp.tool()
def arquivo_ler(nome: str, pasta: str = "") -> str:
    """Lê um arquivo de texto da pasta pessoal, sem alterar nada. nome: nome do arquivo, por exemplo README. pasta: nome da pasta onde ele está, por exemplo leonidas; informe quando souber."""
    try:
        return arquivo_texto(nome, pasta)
    except OSError:
        return "Não consegui ler o arquivo agora."


@mcp.tool()
def projeto_estado(projeto: str) -> str:
    """Informa o estado atual e os próximos passos de um projeto, lidos do cérebro (notas do Obsidian). projeto: nome do projeto, por exemplo leonidas, reabilita360 ou biovox. Use quando perguntarem como está um projeto ou o que falta fazer; para alterações de código use git_status."""
    try:
        return estado_texto(projeto)
    except OSError:
        return "Não consegui consultar o cérebro agora."


@mcp.tool()
def memoria_buscar(consulta: str) -> str:
    """Procura no cérebro (notas do Obsidian) decisões, configurações e anotações feitas antes. consulta: palavras-chave, por exemplo whisper medium. Use para lembrar o que foi decidido ou anotado."""
    try:
        return busca_texto(consulta)
    except OSError:
        return "Não consegui consultar o cérebro agora."


if __name__ == "__main__":
    mcp.run()
