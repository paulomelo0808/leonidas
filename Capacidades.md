# Capacidades do Leonidas

## janelas e programas
- Abre um programa instalado no computador. Exemplo: “abra o Zed”.
- Fecha um programa, citando a aba ou o projeto aberto na pergunta de confirmação. Exemplo: “feche o Chrome”. Pede confirmação.
- Maximiza, minimiza ou restaura a janela de um programa. Exemplo: “maximize o Chrome”.
- Diz se um programa está aberto. Exemplo: “verifique se o Chrome está aberto”.

## arquivos e pastas
- Abre uma pasta no gerenciador de arquivos, sempre na mesma janela, lembrando em qual pasta está. Exemplo: “abra a pasta Downloads”.
- Abre um arquivo com o programa padrão. Exemplo: “abra o arquivo relatório”.
- Volta para a pasta aberta antes, na navegação de pastas. Exemplo: “voltar”.
- Avança para a pasta seguinte, depois de ter voltado. Exemplo: “avançar”.
- Sobe para a pasta que contém a pasta atual. Exemplo: “pasta acima”.
- Copia um arquivo ou pasta para outra pasta; também aceita 'aqui' (a pasta atual) e 'a pasta acima'. Exemplo: “copie o arquivo relatório para Documentos”. Pede confirmação.
- Move um arquivo ou pasta para outra pasta; também aceita 'aqui' (a pasta atual) e 'a pasta acima'. Exemplo: “mova o arquivo relatório para Documentos”. Pede confirmação.
- Manda um arquivo ou pasta para a lixeira, dizendo de qual pasta ele sai. Exemplo: “exclua o arquivo relatório”. Pede confirmação.

## computador
- Informa memória, CPU, disco, internet, IP e processos do computador. Exemplo: “mostre a memória”.

## cérebro
- Anota no cérebro (Obsidian), na nota certa do projeto: decisões, arquitetura, estado atual ou próximos passos; sem nota citada, vai para o Inbox. Exemplo: “próximo passo do Leonidas será configurar visão”.
- Desfaz a última anotação feita nesta execução. Exemplo: “desfaz a última anotação”.

## assistente
- Repete em voz alta o que você pedir. Exemplo: “repita bom dia”.
- Encerra o assistente. Exemplo: “sair”.

## outras
- Abre um programa na pasta atual da navegação; o terminal abre dentro dela. Exemplo: “abra o Zed aqui”.
- Abre um arquivo ou pasta num programa específico. Exemplo: “abra a pasta Leonidas no Zed”.
- Abre a lixeira no gerenciador de arquivos. Exemplo: “abra a lixeira”.
- Compacta um arquivo ou pasta em zip, ao lado do original, até 500 MB. Exemplo: “compacte a pasta Projeto”.
- Copia para a área de transferência o caminho de um arquivo ou pasta. Exemplo: “copie o caminho do arquivo relatório”.
- Copia para a área de transferência o caminho da pasta atual. Exemplo: “copie o caminho da pasta atual”.
- Cria uma pasta ou um arquivo vazio, na pasta atual ou na pasta dita. Exemplo: “crie a pasta Testes dentro de Documentos”.
- Esquece a pasta atual e o histórico da navegação por voz. Exemplo: “esqueça a pasta atual”.
- Esvazia a lixeira de vez, dizendo quantos itens serão apagados. Exemplo: “esvazie a lixeira”. Pede confirmação.
- Extrai um zip ou tar para uma pasta nova ao lado dele, até 500 MB. Exemplo: “extraia o arquivo pacote”.
- Recupera da lixeira o último arquivo ou pasta excluído da pasta pessoal. Exemplo: “recupere o último arquivo excluído”. Pede confirmação.
- Renomeia um arquivo ou pasta. Exemplo: “renomeie o arquivo relatório para Final”. Pede confirmação.

## consultas do Hermes
- status_ram: Informa quanto de memória RAM do computador está em uso.
- status_cpu: Informa o uso atual da CPU (processador) do computador.
- status_disco: Informa quanto espaço livre há no disco do computador.
- status_internet: Informa se o computador está conectado à internet.
- status_ip: Informa o endereço de IP do computador na rede.
- status_processos: Informa os programas que mais usam memória no computador.
- programa_aberto: Informa se um programa está aberto. nome: nome do programa, por exemplo chrome.
- janela_maximizar: Maximiza a janela de um programa. alvo: nome do programa, por exemplo chrome; vazio para a janela em foco.
- janela_minimizar: Minimiza a janela de um programa. alvo: nome do programa, por exemplo chrome; vazio para a janela em foco.
- janela_restaurar: Restaura a janela de um programa ao tamanho normal. alvo: nome do programa, por exemplo chrome; vazio para a janela em foco.
- git_status: Mostra o estado do git dos projetos. projeto: nome do projeto, por exemplo leonidas; sempre informe quando o Paulo citar um projeto, e deixe vazio só para resumir todos.
- arquivo_ler: Lê um arquivo de texto da pasta pessoal, sem alterar nada. nome: nome do arquivo, por exemplo README. pasta: nome da pasta onde ele está, por exemplo leonidas; informe quando souber.
- projeto_estado: Informa o estado atual e os próximos passos de um projeto, lidos do cérebro (notas do Obsidian). projeto: nome do projeto, por exemplo leonidas, reabilita360 ou biovox. Use quando perguntarem como está um projeto ou o que falta fazer; para alterações de código use git_status.
- memoria_buscar: Procura no cérebro (notas do Obsidian) decisões, configurações e anotações feitas antes. consulta: palavras-chave, por exemplo whisper medium. Use para lembrar o que foi decidido ou anotado.
