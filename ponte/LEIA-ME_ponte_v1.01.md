# Ponte serial do SIMCHECK

Ferramenta de linha de comando usada para desenvolver e testar: registra tudo o que passa pela serial (9600 8N1) e executa os comandos de arquivos `.txt` colocados em `serial\envio`. Com a ROM Tabajara, fala também com o monitor e com o soquete do testador de SRAM. Para uso normal, prefira o [SIMCHECK Link](../programa_pc).

| Arquivo | O que faz |
|---|---|
| `ponte_simcheck_v2.py` / `.bat` | a ponte (os comandos estão no começo do `.py`) |
| `simmon.py` | o protocolo do monitor |
| `soquete.py` | o soquete de SRAM, pela 8255 |
| `chips.py` | tabela de memórias e operações |

Precisa de Python 3 e `pip install pyserial`. Feche a ponte antes de abrir o SIMCHECK Link: os dois usam a mesma porta.

**Cuidado:** ao voltar para a tela inicial, o aparelho testa o chip que estiver no soquete de SRAM e apaga o conteúdo. Tire o chip antes de `mon sai`.
