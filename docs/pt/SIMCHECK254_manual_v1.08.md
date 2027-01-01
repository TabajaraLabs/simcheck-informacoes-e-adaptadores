# SIMCHECK 2.54 - Manual de funções e periféricos (v1.07)

*[English version](../en/SIMCHECK254_manual_en_v1.07.md)*

Análise de uma EPROM do SIMCHECK com firmware 2.54 (65.536 bytes, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`), cruzada com o manual original do SIMCHECK/SIMCHECK PLUS.

**Como ler as marcas:** **[ROM]** = lido no código; **[MAN]** = dito pelo manual do fabricante; **[APARELHO]** = visto num aparelho de verdade; **[INF]** = dedução minha, ainda não confirmada na placa. O código foi lido e, em parte, executado em emulação.

A EPROM não está neste repositório: o firmware pertence à INNOVENTIONS.

## 1. Identificação

| Item | Valor |
|---|---|
| Aparelho | SIMCHECK / SIMCHECK PLUS (INNOVENTIONS, Houston TX). Não é o SIMCHECK II |
| Firmware | versão 2.54, escrito por David Y. Feinstein, 17/09/97 09:24:45 [ROM] |
| CPU | NEC V20 a 10 MHz, 0/1 wait state [MAN] |
| EPROM | 64 KB (27C512), soquete U8 [MAN] |
| RAM | 2 KB ou 8 KB, o firmware detecta [ROM] |
| Display | LCD 16x2, compatível HD44780 |
| PAL | U9 = SIMPAL12; placa inferior versão C ou mais nova [ROM][MAN] |

O byte 0000h da EPROM vale 88h. No boot, a rotina `Verifica_PAL_U9` (FD8Dh) lê esse byte através de CS; se não vier 88h, o aparelho fica em laço mostrando que a PAL ou a placa inferior está errada. [ROM]

O V20 executa o conjunto 8086/80186 e tem instruções próprias (prefixo 0Fh). Nenhuma instrução exclusiva NEC apareceu no código rastreado, então a listagem pode ser lida como 80186. [ROM]

## 2. Visão geral do hardware

| Bloco | Componente | Para que serve |
|---|---|---|
| Processador | V20 | roda todo o teste |
| Temporizador | 82C54 | base de tempo e bipes |
| Interface paralela | 8255 nº 1 | LCD, teclas, alto-falante, tensão |
| Interface de expansão | 8255 nº 2 | porta de 40 bits e adaptadores |
| Serial | SCC2691 (módulo de interface serial) | comunicação com PC |
| Memória de configuração | EEPROM I²C | guarda o TEST SETUP |
| Temporização da DRAM | latches + PAL + linhas de atraso | gera -RAS, -CAS, -CAS9, -W |
| Fonte programável | 2 reguladores de 1,5 a 6,5 V [MAN] | alimenta o módulo sob teste |

O manual informa ainda: adaptador 9 VDC 1 A, atraso do multiplexador de endereços em passos de 2,5 ns, síntese de atrasos de ±5 ns e tempo de acesso de 150 a 20 ns em passos de 5 ns. [MAN]

## 3. Mapa de memória [ROM]

| Endereço (segmento:deslocamento) | Conteúdo |
|---|---|
| 0000:0000-03FF | tabela de interrupções (256 vetores, todos para F000:AB6C) |
| 0000:0400-04FF | pilha (SS=0040h, SP=0100h) |
| 0000:0500-08FF | variáveis |
| 0000:0700-0719 | cópia em RAM da configuração da EEPROM |
| 4000:xxxx e 8000:xxxx | janelas de acesso à DRAM sob teste |
| 4200, 4500, 5000, 6000, 7000, B000 | outros segmentos usados por testes específicos (função não analisada) |
| F000:0000-FFFF | EPROM; reset em FFF0 salta para F000:8000 |

A rotina `DUT_Copia256K` (BBAAh) copia 256 KB entre as janelas 4000h e 8000h, no sentido escolhido por AL.

## 4. Portas de entrada e saída [ROM]

| Porta | Dispositivo | Uso |
|---|---|---|
| 00h | 82C54 contador 0 | divide por 100 |
| 01h | 82C54 contador 1 | divide por 10000: interrupção periódica |
| 02h | 82C54 contador 2 | tom do alto-falante |
| 03h | 82C54 controle | 36h (c0), 70h (c1), B6h (c2) |
| 20h | latch de controle 1 | linhas de teste da DRAM |
| 40h | latch de controle 2 | alimentação do DUT, tipo de ciclo |
| 60h | latch de temporização | código da tabela de velocidade |
| A0h | 8255 A | código de tensão e bits de alimentação |
| A1h | 8255 B | barramento de dados do LCD |
| A2h | 8255 C | teclas (bits 4-7) e controle do LCD (bits 0-2) |
| A3h | 8255 controle | modo 88h; liga/desliga bits isolados de C |
| 080h, 181h, 282h, 383h, 484h, 585h | SCC2691 | o byte alto é o número do registrador |
| 888h, 889h, 88Ah, 88Bh | 8255 nº 2 | A, B, C e controle |
| 1090h | linhas I²C (módulo serial) | EEPROM |
| 189Bh / 1898h | linhas I²C (modo "handler") | inicializada com E0h no boot |

Os latches são só de escrita, por isso o firmware mantém uma **sombra** em RAM: 501h (porta 20h), 502h (40h), 503h (60h), 504h (A0h).

### 4.1 Porta C do 8255 (A2h/A3h)

| Bit | Sinal | Observação |
|---|---|---|
| PC0 | LCD R/W | |
| PC1 | LCD RS | 0 = comando, 1 = dado |
| PC2 | LCD E | pulso de habilitação |
| PC3 | porta do alto-falante | escrever 7 em A3h liga, 6 desliga |
| PC4 | tecla F1 | ativo em nível baixo |
| PC5 | tecla F2 | ativo em nível baixo |
| PC6 | tecla F3 | ativo em nível baixo |
| PC7 | tecla ESC | ativo em nível baixo |

### 4.2 Latch da porta 20h

Lido no código (rotinas C0A5h-C430h e telas do diagnóstico) e coerente com a emulação da ROM.

| Bits | Função |
|---|---|
| 1 e 0 | /RAS: `11` normal; `10` forçado em 0; `00` forçado em 1; `01` normal com o A9 acompanhando a janela |
| 2 | 0 = /CAS normal; 1 = /CAS parado no nível dado pelo bit 0 da porta 40h |
| 3 | seleciona a outra metade de A9 (PA18*); a tela "Clk:1 / Clk:2" também usa este bit |
| 4 | 0 = /W normal; 1 = /W parado no nível dado pelo bit 1 da porta 40h |
| 5 | ligado nas velocidades mais lentas (índice 0Bh em diante) |
| 6 | 0 = caminho da paridade (/CASP), que chega em D0; 1 = bits 1 a 8 |
| 7 | C320h, C335h e C34Ah desligam, ligam e alternam; função não descoberta |

### 4.3 Latch da porta 40h

| Bits | Função |
|---|---|
| 0 | nível do /CAS forçado: 1 = pino em 0 |
| 1 | nível do /W forçado: 1 = pino em 1 |
| 2 e 3 | ligados em `DUT_Liga_40h`, desligados no standby [INF: alimentação das expansões] |
| 4 e 5 | A10, nas duas fases do endereço |
| 6 e 7 | A11, nas duas fases do endereço |

**Porta A0h:** bits 0-2 = tensão; bit 3 = 1 desliga o Vdd (cai para 1,5 V); bit 4 = **AUX1, pino 31**.

**Endereços no conector:** A0-A7 saem dos bits n e n+8 do endereço; A8 de PA16 e PA17; A9 da janela (4000h ou 8000h) e do bit 3 da porta 20h.

O protocolo com os adaptadores está no [guia dos adaptadores](../pt).

### 4.4 Temporizador e tempo

O contador 0 divide por 100 e o contador 1 por 10000. A rotina do relógio soma **0,2 s** a cada interrupção [ROM]; logo a interrupção é de 200 ms, o que indica clock de 5 MHz no 82C54 [INF].

Sons: `Som_Erro` (divisores 96h e FFh), `Som_Bip` (1Eh), `Som_BipAgudo` (14h).

## 5. LCD e caracteres gráficos

Inicialização: comando 38h quatro vezes, 0Ch, 06h. Limpar = 01h. Posição = 80h + endereço (a segunda linha começa em C0h). [ROM]

O firmware carrega 8 caracteres próprios na CGRAM (`LCD_CarregaCGRAM`, 64 bytes). Há dois conjuntos; os desenhos abaixo foram gerados dos bytes da ROM.

**Conjunto A (C025h)** - barra de progresso, seta e visto:

![conjunto A](../figuras/cgram_A_v1.01.png)

**Conjunto B (C065h)** - "relógio/temporizador" girando, setas e visto:

![conjunto B](../figuras/cgram_B_v1.01.png)

O manual chama a animação de teste de "graphic display". Os rótulos embaixo de cada desenho são meus.

## 6. Textos embaralhados

A maioria das mensagens está cifrada na EPROM, por isso não aparece num editor hexadecimal. A rotina `LCD_Imprime` (BDE9h) funciona assim [ROM]:

1. Se o primeiro byte é **DFh**, o texto é cifrado, com chave inicial 62h. Senão, é texto puro.
2. Para cada byte: `caractere = byte - chave`; depois `chave = chave - 2`.
3. O texto termina em 00h ou 7Dh (`}`).
4. 5Eh (`^`) seguido de um dígito N insere N espaços.
5. Depois de 16 caracteres passa para a linha 2; o máximo é 32.

Em Python, o miolo é: `c = (b - k) & 0xFF; k = (k - 2) & 0xFF`. O apêndice traz as mensagens de erro e de aviso; `desmontagem/textos.py` decifra todas a partir do dump da sua EPROM.

## 7. Teclado e máquina de estados

A única interrupção (`ISR_Unica`, AB6Ch) faz, a cada 200 ms: recarrega o temporizador, incrementa contadores, atualiza o relógio, lê teclas e serial e chama a rotina apontada pela variável **532h**. [ROM] Cada tela grava ali o seu tratador, e é assim que F1/F2/F3 mudam de função.

| Código em AL | Tecla | Valor lido em A2h (nibble alto) |
|---|---|---|
| 1 | F1 | E0h |
| 2 | F2 | D0h |
| 3 | F3 | B0h |
| 4 | ESC | 70h |

Os tratadores costumam fazer `mov sp,100h; sti; jmp`: abandonam o que estava rodando e recomeçam no novo estado.

### 7.1 Fase de teste (variável 60Eh, também enviada ao PC)

| Valor | Fase |
|---|---|
| 00h | standby |
| 10h | BASIC |
| 20h | EXTENSIVE |
| 21h a 28h | subfases: cycling, page, voltage bounce, march, relative refresh, relative spikes, chip-heat, F.T. |
| 30h | SINGLE BIT |
| 40h | AUTO-LOOP |
| 60h | demonstração |
| 80h | menu F2 |
| FFh | diagnóstico |

A correspondência entre 21h-28h e os nomes vem da ordem das flags "skip" que o código consulta antes de cada uma. [INF]

## 8. Funções do aparelho (árvore de menus)

### 8.1 Boot [ROM]

1. Programa os 8255 e zera latches.
2. Testa a RAM com AA55h e descobre se há 2 KB ou 8 KB ("Selftest: OK 2K/8K" ou "BAD RAM code 100").
3. Inicializa LCD, 82C54 e vetores; confere a PAL.
4. Detecta a serial, carrega a CGRAM, procura testador de SRAM e adaptadores.
5. Carrega o setup da EEPROM e entra em standby.

### 8.2 Standby

Mensagem padrão "INSERT MODULE" / "F1=BASIC TEST". Conforme o adaptador detectado muda para TEST DRAM CARD, TEST 72-P DIMM, TEST 168P DIMM, TEST 144P DIMM, INSERT PS2 SIMM, INSERT AST SIMM, INSERT X16 SIMM, INSERT 1 ZIP, INSERT 1 CHIP, PUT 1-9 CHIPS, POWER BOOK TEST, PUT SRAM MODULE ou USE 40-BIT PORT. [ROM]

| Tecla | Ação |
|---|---|
| F1 | teste BASIC (8320h) |
| F2 | menu de configuração (B68Ah) |
| F3 | demonstração (E425h) |
| ESC | volta ao standby (em qualquer tela) |

### 8.3 Menu F2

"F1=TEST SETUP F2=DIAGNOSTIC / F3=TEST FLOW".

**TEST SETUP (F1)** - força tamanho, tipo e velocidade:

| Tela | Opções |
|---|---|
| 1 | F1 = AUTO, F2 = S.SIMM/40-BIT, F3 = MORE |
| 2 | F1 = AST, F2 = STATIC RAM, F3 = MORE |
| 3 | F1 = EDO (liga/desliga), F2 = LIMITS, F3 = PS2 |
| LIMITS | F1 = SOFT ERRORS, F2 = R.REF, F3 = R.SP |
| S.SIMM/40-BIT | F1 = STANDARD SIMM, F2 = 40-BIT PORT |

Valor forçado aparece com prefixo `@`; limite de velocidade, com `^`. AUTO (ou desligar e ligar) volta ao automático. [MAN]

**TEST FLOW (F3)**: F1 = SET BASIC (NORMAL ou SHORT/PARTIAL), F2 = SET EXTENSIVE (liga/desliga cada etapa: BASIC, V.C., PAGE, V.B., MARCH, R.R., R.S., C.H., F.T., LONG), F3 = CUSTOMIZATION. Ao final: F1 = REVIEW, F2 = SAVE (grava na EEPROM), F3 = RESET.

### 8.4 Diagnóstico (código secreto)

No standby: **F2, F2** (aparece "ENTER CODE FOR DIAGNOSTIC MODE") e depois **F2, F1, F3**. Confirmado no código (B6D5h, B6F8h, B722h) e no manual (seção 4.5 e apêndice G).

| Tecla | Função |
|---|---|
| F1 | VOL/SPD CYCLE: percorre as 8 tensões e os 15 índices de velocidade, bom para osciloscópio |
| F2 | DATA PATH: testes de janelas de memória (PA18/PA19), forçamento de -CAS, -RAS, -CAS9, -W, Clk:1/2, CAS RD/CAS WR/NO CAS |
| F3 | SUPERVISOR: F1 = ON, F2 = OFF |

### 8.5 Modo supervisor

- Mostra em hexadecimal o padrão que falhou. [MAN]
- Acrescenta após a velocidade a tabela usada: espaço = tabela 0, `.` = tabela 1, `:` = tabela 2. [MAN][ROM]
- Em módulos de 1M marca cada chip como P (fast page) ou N (nibble). [MAN]
- Após um erro, F2 permite "CONTINUE (ERROR)". [MAN][ROM]
- F3 nesta tela alterna a variável 683h; não descobri o efeito.

## 9. Modos de teste

| Modo | Como entrar | O que faz |
|---|---|---|
| BASIC | F1 no standby | detecta tamanho, tipo, velocidade, erros de ligação, endereçamento e bits defeituosos |
| EXTENSIVE | automático 5 s após o BASIC, ou F1 | variação de tensão, page mode, voltage bounce, march, refresh e spikes relativos, chip-heat |
| AUTO-LOOP | após o EXTENSIVE | padrões variados sem fim, para defeitos de sensibilidade a padrão |
| SINGLE BIT | F3 após o BASIC | testa chip por chip e informa a velocidade de cada um |
| DEMO | F3 no standby | apresentação |

Teclas durante os testes: F1 pula a espera ou a etapa; F2 durante o BASIC abre o "SPEED OVERRIDE F2=UP F3=DOWN"; ESC aborta. Bits com defeito são marcados com `F`. [MAN][ROM]

Algoritmos [MAN, apêndice D]: MARCH, CHECKER, WALKING 0, WALKING 1 e "surround disturb", com padrões diferentes a cada repetição. Os laços dos testes (voltage cycling, page mode, bounce, march, refresh, spikes, chip-heat, F.T. e auto-loop) estão explicados em [Como o SIMCHECK testa memória](SIMCHECK_como_funcionam_os_testes_v1.01.md).

Os resultados de "Relative Refresh" e "Relative Spikes" são **comparativos**, obtidos fora de especificação: número maior é melhor, e não geram erro. [MAN]

## 10. Tensão e velocidade [ROM]

Código de tensão (nibble baixo da porta A0h):

| Código | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Normal (V) | 6,5 | 5,5 | 5,0 | 4,5 | 4,5 | 4,0 | 3,8 | 3,6 |
| Porta de 40 bits (V) | 6,5 | 5,5 | 5,0 | 4,5 | 3,5 | 3,3 | 3,2 | 3,0 |
| Testador de SRAM (V) | 6,5 | 5,5 | 5,0 | 4,5 | 3,7 | 3,5 | 3,3 | 3,1 |

O testador de SRAM tem ainda os códigos 8 (2,2 V) e 9 (2,0 V, usado no teste de retenção). As tabelas estão em C7B9h, C7E1h e 6B87h.

São os rótulos que o firmware mostra; vale conferir com multímetro. Há ainda a escolha "SELECT TEST VOLT F1=5V F2=3.3V".

Velocidade: o índice seleciona um byte numa de três tabelas, enviado à porta 60h (`Define_Velocidade`, C8DDh).

| Tabela | Endereço | 16 valores (hex) |
|---|---|---|
| 0 | C950h | 00 00 09 11 19 4C 54 5C 64 6C 9C A5 AD DD E5 ED |
| 1 | C960h | 00 00 08 12 42 4A 52 5A 62 95 9D A4 AD DD E5 ED |
| 2 | C970h | 00 00 09 11 19 4C 54 5C 8C 94 9C A5 AD DD E5 ED |
| DIMM | 6B2Fh | 00 01 09 11 19 21 29 59 61 69 99 A1 A9 D9 E1 E9 |

Os textos de velocidade ficam em C50Eh (0 a 150 ns de 10 em 10) e C556h (0, 5, 15 ... 145). A relação exata índice-nanossegundo ainda não foi mapeada. O manual diz que o tempo de acesso é medido a 4,5 V.

## 11. EEPROM de configuração [ROM]

Protocolo I²C feito por software ("bit-bang"); endereço A0h para escrita e A1h para leitura.

| Endereço | Conteúdo |
|---|---|
| 0 | assinatura BFh (sem ela: "NVRAM WAS NOT DETECTED" / "SETUP FAILED") |
| 1 a 26 | copiados para a RAM 700h-719h |
| RAM 700h | tamanho forçado (61h = automático) |
| RAM 701h | número de bits |
| RAM 702h | velocidade (61h = automática) |
| RAM 703h, 704h, 707h, 709h | opções de tipo de módulo |
| RAM 705h, 706h | tabela de Presence Detect escolhida |
| RAM 708h | 1 = a velocidade de 702h é só limite |
| RAM 70Ah | 1 = BASIC curto (teste parcial) |
| RAM 70Bh-713h | flags de pular: BASIC, V.C., PAGE, V.B., MARCH, R.R., R.S., C.H., F.T. |
| RAM 714h | 1 = usar a 40-BIT PORT |
| RAM 715h | sem uso encontrado |
| RAM 716h | 1 = teste de EDO ligado |
| RAM 717h-719h | limites de soft errors, Relative Refresh e Relative Spikes (0 = sem limite) |

Lido num aparelho com o setup de fábrica: `61 01 61 00 00 00 10`, e o resto em zero (700h a 714h). [APARELHO]

## 12. Comunicação serial com o PC

O manual diz que o protocolo é proprietário e não o publica; o que segue saiu do código e foi conferido em 01/01/2027 conversando com um aparelho de verdade (**[APARELHO]**). Conector DB9: pino 2 TxD, pino 3 RxD, pino 5 GND [MAN]. São **9600 bps, 8N1**. [ROM][APARELHO]

O programa [SIMCHECK Link](../../programa_pc) usa este protocolo.

### 12.1 PC para o SIMCHECK

| Byte | Efeito |
|---|---|
| `0` | ESC |
| `1` | F1 |
| `2` | F2 |
| `3` | F3 |
| `{L` | responde `*` e a fase atual (60Eh) |
| `{S` | só em standby: responde `*`, recebe 22 bytes (para 700h a 715h), devolve cada byte **somado de 1**, grava na EEPROM e responde `*` no fim [APARELHO] |
| `{R` | só em standby: envia `*`, 21 bytes de 700h, `C` e a soma de 8 bits [APARELHO] |

Fora do standby, `{S` devolve o código da fase e `{R` devolve `{`.

**Atenção (defeito no firmware):** se depois de `{` vier um byte diferente de `L`, `S` ou `R`, o código em 0147h-0153h entra em laço sem saída (o `jne` de 0153h volta para 0147h com o mesmo AL). O aparelho trava até ser desligado. O mesmo acontece se a leitura cair **entre** o `{` e a letra. Por isso os dois devem ir juntos e longe do instante da leitura: mande um ESC, veja quando a resposta começa e envie o comando no meio de um dos intervalos de 200 ms seguintes. Conferido byte a byte na ROM; o travamento não foi provocado no aparelho.

**Ritmo.** O aparelho lê **um byte a cada 200 ms** (medido: 200,07 ms) e o SCC2691 guarda poucos bytes. Mande uma tecla por vez, com uns 0,45 s entre elas. No `{S`, cada byte tem prazo de uma fração de segundo.

### 12.2 SIMCHECK para o PC

Registros terminados em CR (0Dh). Nem tudo leva a posição no LCD: nos campos soltos (`s`, `t`, `z`, `d`) ela depende da fase. O relógio (`t`) sai da interrupção e **pode cair no meio de outra mensagem**.

| Letra | Conteúdo |
|---|---|
| `a` | posição do cursor (80h = linha 1, C0h = linha 2), seguida do texto |
| `b` | conjunto de símbolos carregado (`1` ou `2`), repetido |
| `c` | evento: `00` limpa a tela no standby, `11` limpa a linha 2, `88` tela com um valor ou modelo do setup, `55` fim de uma volta do SINGLE BIT, `44` fim do AUTO-LOOP |
| `d` | mapa de bits: símbolo (+30h) e quantidade (+30h); símbolo 7 = certo. Com a 40-BIT PORT a quantidade **não** é o número de chips |
| `e` | código de erro, repetido: `1` sem memória, `2` ligação, curto ou endereço, `3` bit com defeito, `4` limite de velocidade, `5` Presence Detect |
| `f` | soft errors, em binário, repetido |
| `g` | mapa dos bits no display, a partir da coluna 8: `F` = defeito, `_` ou 07h = sem defeito |
| `k`, `r` | Relative Spikes e Relative Refresh, repetidos |
| `l`, `x` | início e fim de fase (60Eh, em binário), repetida |
| `m` | módulo, repetido: `0` SIMM de 30 pinos, `1` PS/2, `2` AST, `3` x16, `5` chips no adaptador, `6` 40-BIT PORT, `7` SRAM |
| `q` | SINGLE BIT: bit (+30h) e estado: `?` testando, 07h certo, `F` defeito |
| `s` | velocidade, por exemplo `105nS` |
| `t` | tempo: `t0:05.0` inteiro, `t.2` só os décimos, `t00` zera |
| `u` | parte do módulo em teste, em texto: `B1>Byte1` (banco e byte) ou `D00-08` (PS/2) |
| `v` | código da tensão (seção 10), repetido; `voo` = desligada |
| `w` | texto de tela inteira |
| `y` | contador do AUTO-LOOP ou do bit |
| `z` | tamanho, por exemplo `64Kx8` |

`e4` e `e5` só foram vistos no código. `e1`, `e2` e `e3` apareceram no emulador, com memória ausente, em curto e com um bit ruim.

### 12.3 O que aparece no LCD e não sai pela serial [ROM]

O texto só é copiado para a serial enquanto a variável 641h vale 1. Foram conferidos, um a um, os 290 pontos do código que escrevem no LCD, rodando cada um no emulador: de 297 textos, **252 sempre saem, 29 nunca saem** e 16 dependem do caminho. Os que nunca saem:

| Tela | Onde |
|---|---|
| todo o menu TEST FLOW | 08E5h a 09F3h |
| ON/OFF do EDO SETUP | 0C70h |
| escolha X36/X40 | 1389h |
| "SPEED DRIFT" | 980Fh |
| "CONTINUE (ERROR)" | AE96h |
| "now switching..." | E338h |
| "SIZE IS .. NOT .." | A0F8h |
| "STATIC RAM TESTER IS ON" | 5B5Bh |
| "READING:", "Code", "40:", "OK" e a seta do tamanho | 337Ah, 6101h, B5ECh, B675h, B658h |
| mensagens de erro da partida | FDC8h, FDE9h, FE08h |
| letras N e P do MODE | FC8Ah, FCB8h |

O SIMCHECK Link desenha essas telas por conta própria, seguindo as teclas.

## 13. Expansões e adaptadores

- **40-BIT PORT** (SIMM de 72 pinos): detectada escrevendo DFh/FDh no 8255 nº 2 e lendo de volta. [ROM]
- **Adaptadores DIMM, cartão DRAM, PS/2, AST, x16, ZIP, x1/x4 e DIP**: mudam a mensagem de standby. [ROM]
- **Testador de SRAM**: detectado no boot; tem tratadores de tecla próprios (região 5800h-6D60h). As portas e a pinagem do soquete estão na seção 9 do [guia dos adaptadores](ADAPTADORES_SIMCHECK_v1.08.md). [ROM][APARELHO]
- **Soquete SIP ZIF de 32 pinos**: pino 31 = AUX1, pino 32 = espelho do Vdd. [MAN]
- **Medição de corrente:** pontos de teste com 1 V = 1 A. [MAN]
- Ao testar com o 40-BIT PORT, o firmware indica o chip como `Bn>Byte k` e lista os pinos de cada byte (textos 5162h-528Eh). [ROM][MAN]

### 13.1 Conector de expansão de 50 pinos [MAN]

| Pinos | Sinal | Pinos | Sinal |
|---|---|---|---|
| 1, 2 | 9 V não regulado | 29-36 | PD0-PD7 |
| 3, 4 | +5 V | 37 | GND |
| 5 | GND | 38 | -CAS9 |
| 6-18 | endereços multiplexados MA0-MA11 (6=MA0, 15=MA8, 18=MA11) | 39 | -WR |
| 19 | IO/-M | 40, 41 | -W, +W |
| 20, 21 | PA0, PA1 | 42 | -CAS |
| 22 | -RD | 43 | GND |
| 23 | -RCIIR | 44 | -RAS |
| 24 | CS_TIM | 45 | DATA_LD |
| 25 | PIO1 | 46 | RESET |
| 26 | REG4 (tensão) | 47 | GND |
| 27 | GND | 48, 49 | PCK, INTR |
| 28 | -SIMR | 50 | GND |

A atribuição individual dos pinos 7 a 14 não foi capturada do PDF: confira na página original antes de soldar qualquer coisa.

## 14. Principais rotinas

Os nomes são meus; a listagem que `desmontagem/gera.py` cria usa os mesmos.

| Endereço | Nome | Nota |
|---|---|---|
| 00CCh | Serial_Envia | AL -> SCC2691 |
| 00E3h | Serial_EnviaHex |  |
| 0117h | Serial_EnviaString |  |
| 012Fh | Serial_ComandoChave | comandos {L {S {R  (ATENCAO: laco infinito se vier outro byte) |
| 015Dh | Serial_RecebeSetup | {S |
| 01BCh | Serial_EnviaSetup | {R |
| 01FBh | Serial_TeclaRemota | '0'=ESC '1'=F1 '2'=F2 '3'=F3 '{'=comando |
| 026Bh | Serial_Recebe |  |
| 029Ah | PC_Msg_Fase | l |
| 02E1h | PC_Msg_Erro | e |
| 033Ch | PC_Msg_Tipo | m |
| 0397h | PC_Msg_LimpaTela | w |
| 03ABh | PC_Msg_PosCursor | a |
| 03C4h | PC_Msg_CGRAM | b |
| 03E1h | PC_Msg_Texto | g |
| 03F5h | PC_Msg_Fim | CR |
| 0409h | PC_Msg_Evento | c |
| 051Ah | I2C_Start |  |
| 0533h | I2C_EnviaByte |  |
| 054Fh | I2C_RecebeByte |  |
| 057Bh | I2C_Stop |  |
| 058Dh | NVRAM_Carrega | assinatura BFh; 26 bytes para 0700h |
| 0616h | NVRAM_GravaByte | AL=end. AH=dado |
| 065Ch | NVRAM_SalvaSetup |  |
| 06BAh | I2C_SCL1 |  |
| 06DEh | I2C_SCL0 |  |
| 0706h | I2C_SDA1 |  |
| 072Ah | I2C_SDA0 |  |
| 07A2h | I2C_LeSDA |  |
| 09B8h | Menu_MostraSkip |  |
| 0CA2h | DUT_Liga_40h | bits 2-3 da porta 40h = 1 |
| 0CB7h | DUT_Desliga_40h | bits 2-3 da porta 40h = 0 |
| 1270h | Detecta_Porta40Bits | eco DFh/FDh no 8255 de expansao |
| 359Ch | Detecta_AdaptadorDIMM |  |
| 5941h | SRAM_Detecta |  |
| 5ACBh | Tecla_SRAM |  |
| 5B40h | SRAM_Modo |  |
| 8000h | RESET_Inicio | portas, teste de RAM, vetores, LCD, autoteste |
| 817Dh | Voltar_Standby | destino do ESC; reinicia a pilha |
| 81A6h | LacoStandby |  |
| 82EFh | Standby_Animacao | seta piscando |
| 8320h | Teste_BASIC | F1 no standby |
| 8B30h | Teste_EXTENSIVE |  |
| 908Bh | Teste_March |  |
| 92BAh | Teste_RelRefresh |  |
| 9346h | Teste_RelSpikes |  |
| 9478h | Teste_AutoLoop | fase 40h |
| 98C1h | Teste_BitUnico |  |
| A6B3h | Tela_Tamanho_z |  |
| A766h | Tela_Setup |  |
| AB6Ch | ISR_Unica | timer 200 ms: relogio, teclado e serial. Todos os 256 vetores apontam aqui |
| AC0Ah | Tecla_Standby | AL: 1=F1 2=F2 3=F3 4=ESC |
| AC6Fh | Tecla_DuranteBasico_ini |  |
| AC8Fh | Tecla_DuranteBasico | F2 = speed override |
| AE4Fh | Tecla_Generica | F1 acelera, F2 retarda, ESC sai |
| AED2h | Tecla_PosErro | F2 = continuar em modo supervisor |
| B022h | Tecla_MenuF2 | F1=Test Setup F2=Diagnostico F3=Test Flow |
| B68Ah | Menu_F2 |  |
| B6D5h | Codigo_Diag_1 | espera F2 |
| B6F8h | Codigo_Diag_2 | espera F1 |
| B722h | Codigo_Diag_3 | espera F3 |
| B759h | Tecla_MenuDiag | F1=Vol/Spd F2=Data path F3=Supervisor |
| B843h | Tecla_DataPath |  |
| B88Eh | Tecla_Diag_B88E |  |
| B8F7h | Tecla_Supervisor | F1=liga F2=desliga F3=alterna [683h] |
| BBAAh | DUT_Copia256K | 4000h <-> 8000h |
| BC7Eh | LCD_Dado | BH; espelha na serial |
| BCB7h | LCD_ComandoRapido |  |
| BCCCh | LCD_Comando |  |
| BCE3h | LCD_Inicializa |  |
| BD29h | PortaB_Saida | 8255 modo 88h |
| BD4Fh | LCD_Limpa |  |
| BD96h | LCD_PosCursor | CL = endereco DDRAM |
| BDBCh | LCD_CarregaCGRAM | BX = tabela de 64 bytes |
| BDDFh | LCD_ImprimeE_PC |  |
| BDE9h | LCD_Imprime | DS:DX; DFh = texto cifrado |
| BEF2h | Relogio_Zera |  |
| BF0Eh | Relogio_Conta | +0,2 s por interrupcao |
| BFB2h | Atraso_CX |  |
| BFB5h | Atraso_AX |  |
| BFC1h | Espera_Ticks | AL x 200 ms |
| BFD4h | Menu_Alterna2Telas | DX e CX |
| C0F9h | RAS_Normal |  |
| C125h | CAS9_Inativo |  |
| C14Bh | CAS9_Ativo |  |
| C174h | CAS_Inativo |  |
| C195h | CAS_Ativo |  |
| C1B6h | W_PeloHardware |  |
| C1CBh | W_Ativo |  |
| C1ECh | W_Inativo |  |
| C222h | RAS_Ativo |  |
| C24Eh | Vdd_Bit3_Zera |  |
| C298h | Vdd_Bit3_Liga |  |
| C36Eh | Sel_Ciclo_40h | CL -> bits 4-7 da porta 40h |
| C432h | Mostra_Velocidade |  |
| C66Dh | Define_Tensao | AL = codigo |
| C75Dh | Mostra_Tensao |  |
| C809h | Som_Tom | PIT canal 2, divisor AL |
| C81Ah | Som_Erro |  |
| C84Dh | Som_Bip |  |
| C863h | Som_BipAgudo |  |
| C8DDh | Define_Velocidade | AL = indice -> porta 60h |
| C9ABh | Verifica_LimiteVelocidade |  |
| E0A0h | Diag_VoltVelocidade | varre 8 tensoes x 15 velocidades |
| E119h | Diag_DataPath |  |
| E237h | Diag_Supervisor |  |
| E2C1h | Diag_Sinais | forca -CAS/-RAS/-CAS9/-W |
| E311h | Diag_PA18_PA19 |  |
| E410h | Diag_PedeCodigo |  |
| E425h | Demo | F3 no standby |
| E666h | Demo_Tela |  |
| F101h | ChipHeat_Sub |  |
| F38Ch | Teste_VoltBounce |  |
| F67Ch | Teste_March_Pre |  |
| FAA3h | Teste_PageMode |  |
| FD8Dh | Verifica_PAL_U9 | CS:0000 deve ser 88h |

## 15. O que ficou em aberto

- Laços internos dos testes (march, refresh, spikes, medição de velocidade, detecção de tamanho).
- Bit 7 da porta 20h e bits 2-3 da porta 40h.
- Acessos em 2F73h, FBE3h e FD66h a outras portas.
- Boa parte das variáveis de RAM.

Para fechar os latches, o caminho curto é o modo de diagnóstico F2 (DATA PATH) com o osciloscópio nos pinos 38, 40, 42 e 44 do conector de 50 pinos.

## Apêndice - mensagens de erro e de aviso

Endereço na EPROM, linha 1 e linha 2 do LCD. O firmware completa os espaços em branco com o valor encontrado.

```
3B3C  CONTINUE (ERROR)
3C49  BYTE TEST FAULT
3F02  ERROR: 256K      | BYTE TEST FAULT
3F21  ERROR: 1M        | BYTE TEST FAULT
4093  ERROR:           | WRONG SIZE
40B7  ERROR: ONLY 64K! | CHECK PIN A8
40D7  ERROR: LINE A8   | IN
40ED  ERROR: LINE A9   | IN
4103  ERROR: LINE A10  | IN
4119  ERROR: LINE      | IN
4136  LIMIT:SOFT ERR>
4147  LIMIT:REL.REF.<
4158  LIMIT:R.SPIKES<
4169  ERROR:STUCK BITS | IN BANK:
4183  ERROR:ADDR. LINE | IN BANK:
419D  ERROR:WRONG SIZE | IN BANK:
41B7  ERROR: SHORT/S   | AT:
41CC  ERROR: SOFTWARE  | CODE 2
41E4  ERROR: ADDRESS   | LINES OF BIT 9
4204  ERROR:BIT 9 SIZE | CHECK A8-A11
4222  ERROR:AST PARITY | BITS FAILURE
4240  ERROR:CHECK PAR- | ITY BIT 17,26,35
4262  ERROR:x16 MODULE | UNEQUAL BYTES
4281  ERROR:x16 MODULE | -WRONG SIZE
42E2  MODE ERROR: ONLY |  PART IS EDO
4300  ERROR: SOME EDO  |     IN
4315  ERROR: MISSING   | EDO IN
434F  ERROR: -OE STUCK | AT ZERO
4368  TOTAL FAILURE
437D  ERROR:           | DATA BIT/S SHORT
4397  ERROR:           | BAD/SHORTED BITS
4400  ERROR: CHECK -W  | OR -RAS LINES
4421  ERROR: CHECK -W, | -RAS, -CAS LINES
446D  ERROR: PRESENT   | DETECT MISMATCH
44C1  ERROR:  PRD=     | BUT SET_PRD=
4659  ERROR: SPEED IS  | ABOVE LIMIT
46AD  Warning:A9 short | to A10 (P18-P19)
46CF  Warning:A9 short | to A11 (P18-P24)
46F1  Warning:A10short | to A11 (P19-P24)
4E5F  ERROR: NOT A PS2 | OR CHECK -CAS1/3
4E81  ERROR:NOT 30-PIN | MODULE OR A CHIP
4EA3  ERROR:NOT AN AST | OR CHECK -CAS3
4EC3  WARNING: short - | CAS-CAS9 (P2-28)
4EE5  ERROR: NOT 1Mx18 | OR CHECK A10
50F0  Selftest: error  | BAD RAM code 100
5112  ERROR:           | ADDRESS LINES
512B  ERROR: NO MEMORY |   OR MAJOR FAULT
514D  ERROR:           | NO MEMORY
5382  SETUP ERROR:  NO | 40-BIT PORT!
53A2  ERROR:x40 MODULE | WITH N/C PIN-48
53C3  ERROR:STUCK PAR- | ITY BITS W/O CAS
53E5  ERROR:ADDRESS IN | ALL MODULE OR b5
5407  ERROR:NO RAM IN  | DATA BYTES b1-b4
5429  ERROR IN
5434  SOFTWARE TRAP:   | UNKNOWN COMMAND
54DC  SERIAL ERROR     | CHANNEL CLOSED!
5550  WARNING:   NVRAM | WAS NOT DETECTED
5571  WARNING:   NVRAM | SETUP FAILED!
```
