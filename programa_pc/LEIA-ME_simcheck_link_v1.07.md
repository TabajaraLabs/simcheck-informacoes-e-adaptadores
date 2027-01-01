# SIMCHECK Link v1.07 (01/01/2027) - o que mudou

**Sem Python:** no GitHub há o executável pronto para Windows, `SIMCHECK_Link_v1.07.exe` (gerado em 01/01/2027 pelo `gera_exe.bat`). Por não ser assinado, o Windows ou o antivírus podem avisar.

## Novo na 1.07: aba SIMCHECK II (experimental)
Feita a partir da ROM 1.55 e do programa original, **sem nenhum SIMCHECK II para testar**. O teste foi só contra um aparelho simulado.

1. Escolha a porta lá em cima e use **Conectar o II** (19200 bps). O botão "Conectar" de cima continua sendo o do SIMCHECK clássico.
2. A aba mostra o visor, versão, número de série, tensão, velocidade e o relatório. **Iniciar (F1)** começa o teste.
3. **Demonstração** enche a aba com valores inventados, sem aparelho.
4. Se alguém testar num II de verdade, use **Salvar bytes recebidos** e mande o arquivo: é com ele que se acerta o que estiver errado.

O protocolo está em `SIMCHECK_II_protocolo_v1.01.pdf`.


Tudo da 1.03 continua igual (veja `arquivo/LEIA-ME_simcheck_link_v1.03.pdf` para as abas Painel, Registro, Setup e Serial). Com a **ROM original**, o programa funciona como antes.

## Novo na 1.06

- **O soquete agora é desligado por inteiro depois de cada operação.** Até a 1.05, uma saída continuava ligada e o pino de VCC do chip ficava com 5 V (medido no pino 32, com o LED de energia da SRAM aceso). Só tire o chip com o LED apagado.
- As caixas de família e modelo não aparecem mais em branco.
- Com o aparelho reservado, o rodapé avisa isso em vez de "Sem sinal".

## Correção da 1.05 (a 1.04 apagava o chip)

Na tela inicial, o SIMCHECK testa o chip que estiver no soquete de SRAM, e o teste **apaga o conteúdo**. A 1.04 devolvia o aparelho à tela inicial no fim de cada operação, com o chip ainda lá. Visto nos testes com uma SRAM de 128K: gravação e conferência certas e, logo depois, conteúdo trocado.

Na 1.05 o aparelho fica **reservado** (no monitor da ROM) enquanto a aba "Ler e gravar" está em uso:

1. Comece com o **soquete vazio** e o aparelho na tela inicial.
2. Clique na operação. O programa pede o soquete vazio, reserva o aparelho e só então pede o chip.
3. Faça quantas operações quiser e troque de chip à vontade (entre elas o soquete fica desligado).
4. **Tire o chip** e clique em **Liberar o aparelho**.

Não aperte ESC no aparelho com o chip no soquete: isso o devolve à tela inicial. Enquanto o aparelho está reservado, o Painel e o Setup não conversam com ele.

## Aba Ler e gravar

Precisa da **ROM Tabajara** (T1.00 ou mais nova) e do testador de SRAM encaixado antes de ligar.

- Famílias: NVRAM, relógio com NVRAM, EEPROM paralela, FRAM/nvSRAM e SRAM.
- Ler para arquivo, gravar arquivo e conferir. Antes de gravar, o conteúdo atual é salvo em `dados/copias`.
- Relógio: ler e acertar pelo PC.
- Bateria: só nos chips que têm como informar.
- Retenção em dois passos: **Preparar** (salva o original e grava um padrão), **tirar o chip e esperar**, depois **Conferir** (compara e devolve o original).
- Alinhe o chip na base do soquete: o programa mostra em que pino vai o pino 1.

## Situação dos testes

| Chip | No aparelho | Na aba do programa |
|---|---|---|
| SRAM 128K | 1.04: achado o apagamento ao voltar à tela inicial | 1.05: gravar e conferir 3,5 min depois, igual. 1.06: conferido na bancada em 01/01/2027, "parece estar tudo certo" |
| 62256, DS1225, DS1230 | passaram (pela ponte) | só com aparelho simulado |
| Relógios, EEPROM, FRAM | ainda não | só com aparelho simulado |

Na primeira sessão com uma 62256, uma gravação falhou sem causa conhecida; não se repetiu. Confira sempre o resultado.
