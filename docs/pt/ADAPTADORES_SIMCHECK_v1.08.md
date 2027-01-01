# SIMCHECK: como funcionam os adaptadores (v1.08, 01/01/2027)

*[English version](../en/SIMCHECK_ADAPTERS_en_v1.08.md)*

Certeza de cada informação: **[ROM]** lido no código da ROM 2.54; **[FOTO]** trilhas nas fotos; **[MED]** medido na bancada; **[MAN]** manual; **[INF]** dedução minha, falta conferir.

## 1. O segredo do pino 31

O conector verde é um SIP de 30 pinos comum, mais dois:

| Pino | Nome | Função |
|---|---|---|
| 31 | AUX1 | **saída** do SIMCHECK (bit 4 da porta A0h) |
| 32 | VCC2 | cópia do VCC com limite de corrente menor [MAN] |

O pino 31 faz dois trabalhos, e os dois juntos explicam todos os adaptadores.

### 1.1 Identificar o adaptador (resistor)

No standby, a ROM põe o pino 31 em 0, lê os dados, volta para 1 e lê de novo (rotina C9F9h) [ROM]. Um resistor de 1k entre o pino 31 e **uma** linha de dados faz só essa linha acompanhar:

| Resistor do pino 31 até | Pino do conector | A ROM entende | Mensagem |
|---|---|---|---|
| DQ7 | 25 | adaptador x1 | INSERT 1 CHIP |
| DQ6 | 23 | adaptador x4 | INSERT 1 CHIP |
| DQ5 | 20 | adaptador ZIP | INSERT 1 ZIP |
| DQ4 | 16 | **Bank Adapter** | PUT 1-9 CHIPS |
| nenhum | - | módulo comum | INSERT MODULE |

O que muda, portanto, não é o valor do resistor, e sim **em qual linha de dados ele está ligado**. É o que faz a chave do adaptador DIP de 1 e 4 bits (seção 7): leva o resistor ao DQ7 ou ao DQ6.

### 1.2 Mandar uma ordem ao adaptador (relógio)

Quando o adaptador precisa mudar de configuração, a ROM (rotina E9D1h) põe um código de 5 bits em linhas comuns, com nível parado, e dá um pulso no pino 31. A **subida** do pulso manda o adaptador guardar o código [ROM].

| Bit do código | 4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|
| Linha | /CAS | /W | /RAS | A10 | A11 |
| Pino | 2 | 21 | 27 | 19 | 24 |

## 2. Bank Adapter

![Bank Adapter original](../figuras/foto_bank_adapter_frente.jpg)

### 2.1 Para que tantos relés

Endereços e controles vão a todos os soquetes em paralelo, sem chaveamento. Os relés existem para que **um só soquete** aceite chips de 16 e de 18 pinos, porque quatro furos mudam de função:

| Furo | Repouso: 16 pinos (64K/256K) | Armado: 18 pinos (1M/4M) |
|---|---|---|
| E8 (esquerda, 8º) | **VCC** | endereço |
| D2 (direita, 2º) | **/CAS** | **GND** |
| D4 (direita, 4º) | endereço | **/CAS** |
| E5 (esquerda, 5º) | endereço | A10, só o 4M usa [INF] |

Alimentação não passa por chave lógica comum, daí os relés. O chip de 18 pinos encosta embaixo (pino 1 no 2º furo) justamente para que quase todo o resto coincida: DIN, /W, /RAS e DOUT caem nos mesmos furos.

E8 e D2 usam dois contatos cada, K2 e K3 [INF: dividir a corrente].

### 2.2 O circuito, peça por peça

![parte de controle](../figuras/foto_bank_adapter_controle.jpg)

| Peça | Função | Certeza |
|---|---|---|
| D1 e C2 | alimentam a parte de controle (VX) a partir do VCC | FOTO |
| U1 74HC74 | guarda dois bits do código: A11 (ATIVO) e A10 (18 PINOS) | FOTO, ROM |
| R4 e C1 | zeram o U1 quando o VCC sobe | FOTO |
| T2 e K4 | ATIVO: acende o LED, solta o resistor de identificação do DQ4 e liga o DQ4 ao BIT5 | FOTO |
| T1 e K1-K3 | 18 PINOS: trocam os furos da tabela acima | FOTO |
| R1 | resistor de identificação, 1k | FOTO |

Por isso **LED apagado durante o teste é um aviso importante**: o K4 não armou, ou o LED está sendo segurado.

### 2.3 A sequência de um teste [ROM]

1. Standby com 1,5 V: a ROM vê o resistor no DQ4 e mostra "PUT 1-9 CHIPS".
2. F1: liga 5 V e manda o **código 1** (só A11). O K4 arma e o LED acende. Soquetes no modo de 16 pinos.
3. Se der erro, manda o **código 3** (A11 e A10). Os outros três relés armam e o teste recomeça no modo de 18 pinos (rotina E9B1h).
4. Se falhar de novo, aí sim mostra o erro.

Por isso "NO MEMORY" e "CHECK -W, -RAS, -CAS" são sempre da **segunda** tentativa: com um 4164 ruim, podem aparecer só porque o soquete já estava no modo de 18 pinos. Já os erros de linha de endereço e de bit preso aparecem direto, sem segunda tentativa.

### 2.4 Um defeito real

Na placa das fotos, uma gota de solda unia as pernas de baixo de R2 e R3. O VCC chegava à base do T1 pelo resistor do LED: o T1 ligava sozinho, os três relés iam para 18 pinos assim que entravam os 5 V, e a base segurava o LED em uns 0,7 V. A simulação com essa ponte reproduz os sintomas: LED sempre apagado e "ERROR: NO MEMORY". Tirada a gota, o defeito sumiu. Sem a ponte: "BASIC TEST OK, 64Kx1".

### 2.5 Os capacitores com jumper

![verso com os capacitores](../figuras/foto_bank_adapter_verso.jpg)

Os cinco conjuntos do verso são filtros para chips antigos sensíveis a ruído [MAN]. O manual manda desligá-los nos chips modernos. Provável motivo [INF]: o furo filtrado é o E8, que com 1M/4M vira endereço, e um capacitor ali estragaria o sinal.

## 3. Os outros adaptadores

| Adaptador | Como a ROM o reconhece | Como deve funcionar |
|---|---|---|
| x1 e x4 DIP (INN-8448-1 e -2) | resistor em DQ7 ou DQ6 [ROM] | só ligações; um soquete para cada pinagem |
| PLCC/SOJ (-6) | igual; as chaves escolhem x1 ou x4 [MAN] | os LEDs que acendem no teste indicam um circuito com o pino 31 [INF] |
| ZIP (-7) | resistor em DQ5; decide x1 ou x4 vendo quais bits respondem (CB08h) [ROM] | quatro soquetes, só ligações [INF] |
| PS/2 de 72 pinos (-3) | sem resistor; descoberto durante o teste (F0A5h) [ROM] | recebe o código e liga **um byte por vez** aos 8 bits do SIMCHECK |
| AST (-10) | sem resistor; testado em F1A5h pelas respostas aos códigos 6, 4, 2, 1Fh e 1 [ROM] | igual ao PS/2, com modo de paridade |
| x16, 40 pinos (-12) | muda o bit 0 do código e vê se o bit PD3 acompanha (E724h) [ROM] | escolhe entre os dois bytes |
| PS/2 de 30 pinos, Mac IIfx, /CAS único | não são detectados: parecem módulo comum | mudança de pinagem, só ligações |
| 40-BIT PORT, DIMM, DRAM CARD | pelo conector de 50 pinos, 8255 em 888h-88Bh [ROM] | 8255 próprio para largura e tensão |

### 3.1 Códigos do adaptador PS/2 [ROM; nomes dos bytes INF]

| Bits | Significado |
|---|---|
| 3 e 2 | qual dos 4 bytes (0 a 3) |
| 1 | qual dos 2 bancos |
| 0 | desliga todos os bytes |
| 4 | em vez da memória, ler os pinos de identificação PD1-PD4 do módulo, em DQ1-DQ4 |

### 3.2 Roteiro de conserto para qualquer adaptador

1. **Mensagem errada no standby:** resistor de identificação ou pino 31. Use o teste 4 da ROM.
2. **Mensagem certa e teste falha:** o código não está sendo guardado. Veja VCC no CI do adaptador e o pulso do pino 31 no relógio dele.
3. **Só um bit falha:** a linha de dados daquele bit, ou o relé que passa por ela.
4. **Todos falham com erro de endereço:** use o teste 3 (ponta de prova) para seguir a linha.

## 4. ROM de teste

É a ROM 2.54 com a **DEMO (tecla F3) trocada por 6 testes**. O resto do código não mudou. O standby mostra "F3=TESTE 32 PINO".

O repositório traz só o código dos testes, e a ROM completa sai do dump da **sua** EPROM 2.54 (64 KB, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`). Há dois caminhos.

**Com o patch (mais fácil):** aplique `rom_teste/simcheck254_teste_v1.01.ips` numa cópia do dump, com qualquer programa de patch IPS, como o Lunar IPS ou o Floating IPS. O formato IPS não confere o arquivo de entrada: compare o md5 antes e depois.

**Compilando a fonte**, com Python 3 e o GNU binutils para x86:

```
bash rom_teste/fonte/compila.sh sua_rom.bin simcheck254_teste.bin
```

Nos dois casos o resultado deve ter md5 `1cd28d0587974648f3c4bd74babb2685`.

**Só foi testada em emulação, ainda não num aparelho.** Guarde a EPROM original.

No menu: F1 entra, F2 passa ao próximo, ESC volta. Do teste 1 ao 6, menos no 4, os 5 V ficam ligados.

| Teste | O que faz | Teclas |
|---|---|---|
| 1 SAÍDAS | excita **um pino por vez**, do 1 ao 32; os outros ficam parados | F1/F2 muda o pino; F3: piscando, fixo em 0, fixo em 1 |
| 2 ENTRADAS DQ | mostra ao vivo DQ0-7 e a paridade, e o pino que está em 0 | F1 muda o nível do pino 31 |
| 3 PONTA DE PROVA | diz o **nome do sinal** que você está tocando | começa com a ponta solta e F1 |
| 4 IDENTIFICA | mostra em qual DQ está o resistor | - |
| 5 RELÉS | manda os códigos 0, 1 e 3 e confere se o K4 soltou o resistor | F1 passa ao próximo código |
| 6 RAM | testa os 9 soquetes sem parar, mostra os chips bons, ruins e a linha de endereço | F3 troca 16/18 pinos |

**Teste 3:** ligue um fio com **resistor de 1k** no pino 3 (DQ0) do conector e use a outra ponta para tocar nos pontos da placa. O LCD mostra, por exemplo, "P11 A4". Reconhece A0-A11, /CAS, /RAS, /W e AUX1, e também GND. Com VCC ou ponta solta aparece "SOLTA / VCC".

**Teste 6:** `+` bom, `F` ruim, `-` sem resposta. A linha 2 mostra "BOM VOLTA 0012", "LINHA A4 (P11)", "ERRO DE DADOS" ou "NENHUM RESPONDE". Nos chips de 18 pinos ele testa só os primeiros 64K; a indicação "256K" ali quer dizer apenas que A8 funciona.

### 4.1 Para montar uma placa de LEDs

| Sinais | Nível | Como mostrar |
|---|---|---|
| /CAS, /RAS, /W, A10, A11, AUX1 | parado de verdade | LED simples com resistor |
| A0-A9 | pulsos curtos, válidos só na descida de /RAS e de /CAS | osciloscópio disparado por /RAS, ou um latch (74HC574) antes dos LEDs |
| DQ0-DQ7 e DP | pulsos durante a escrita, o pino escolhido em 0 | osciloscópio disparado por /W |
| /CASP (28) | [INF] | conferir no osciloscópio |

## 5. Bank Adapter novo

Pasta `bank_adapter/novo`. Mesma lógica e mesmo formato da original.

![placa em 3D](../figuras/placa_bank_adapter_3d_v1.03.png)

![desenho da placa](../figuras/placa_bank_adapter_v1.03.png)

Verso, com os textos no cobre:

![verso da placa](../figuras/placa_bank_adapter_verso_v1.03.png)

| Qtde | Peça |
|---|---|
| 9 | soquete ZIF de 20 pinos (o desenho é do 3M/Textool 220-3342, o da original) |
| 4 | relé DPDT 5 V de 8 pinos (HK19F-DC5V, G5V-2) e soquete DIP-16 |
| 1 | 74HC74 e soquete DIP-14 |
| 2 | BC337 |
| 1 / 2 | 1N5817 / 1N4148 |
| 3 / 1 / 1 | 1k / 330 / 10k |
| 10 / 1 | 100 nF / 10 uF |
| 1 / 1 | LED âmbar 5 mm / barra de 32 pinos |

- **Relé:** no datasheet do HK19F, as bobinas de 5 V vão de 56 a 167 ohms e armam com até 3,75 V. Prefira 125 ohms (0,20 W) ou 167 ohms (0,15 W). As de 56 ou 70 ohms puxam corrente demais.
- **Conta:** com 125 ohms e D1 Schottky chegam uns 4,5 V à bobina. Os quatro relés armados puxam uns 145 mA do VCC de teste. A original puxa uns 90 a 110 mA. O limite do SIMCHECK eu não conheço: com 167 ohms fica igual à original.
- **Confira a pinagem do relé com o ohmímetro** antes de soldar: bobina 1-16; 4-6 e 13-11 fechados em repouso.
- **Furos dos ZIF:** 1,0 mm, iguais aos da barra de pinos. Os pinos do soquete ZIF são mais grossos que os de um CI.
- **Medidas:** o contorno saiu das fotos, com o conector como régua (erro de uns 2 mm). Imprima em 1:1 e ponha sobre a original antes de mandar fazer.
- O J1 é uma barra reta para baixo, como na original.
- **Roteada desde a v1.02** por roteador automático (Freerouting): sinais de 0,3 mm, vias de 0,9/0,45 mm e malha de GND nas duas faces. O DRC não tem erros nem ligações faltando, só um aviso de serigrafia na borda.
- **Ainda não foi fabricada nem montada.**

### 5.1 Resultado da simulação

A ROM original rodou contra a **netlist exportada do KiCad**, com relés, transistores e latch interpretados a partir dela. É simulação lógica: não cobre ruído nem tempos dos relés.

| Placa | Chips | Resultado |
|---|---|---|
| nova | 1 e 9 x 4164 | BASIC TEST OK, 64Kx1 e 64Kx9 |
| nova | 1 x 41256 | BASIC TEST OK, 256Kx1 |
| nova | 5 x 1Mx1 | BASIC TEST OK, 1Mx5 (tentou 16 pinos e passou sozinha para 18) |
| nova | 1 x 4Mx1 | BASIC TEST OK, 4Mx1 |
| nova | nenhum | ERROR: NO MEMORY (certo) |
| original | 1 x 4164 | BASIC TEST OK, 64Kx1 |
| original com a gota de solda | 1 x 4164 | ERROR: NO MEMORY, LED sempre apagado |

## 6. O que falta conferir na placa original

- **Contatos de K1-K3:** a troca de E8, D2 e D4 decorre da pinagem dos chips; a de E5 é dedução. Falta saber em qual pino do relé cada uma está. Nas fotos, K1.7, K2.2 e K3.2 estão na mesma trilha, o que não bate com o meu desenho.
- Endereços que não foram medidos: E5, E6, E7, E9, D7, D9, D10.
- Valores de R3 (330 ou 390) e R4 (parece 10k).

## 7. Adaptador DIP de 1 e 4 bits

Pasta `adaptador_1e4bits`. Testa um chip por vez e é só de ligações: quatro soquetes, um resistor e uma chave. O projeto é de 2018, feito no Eagle, e foi convertido para o KiCad com as mesmas posições. Na v1.03 as trilhas foram refeitas por roteador automático (Freerouting), com malha de GND nas duas faces. O traçado de 2018, com o XU2 já corrigido, é o da v1.02, em `arquivo`.

![adaptador de 1 e 4 bits](../figuras/placa_1e4bits_3d_v1.03.png)

Verso, com os textos no cobre:

![verso do adaptador](../figuras/placa_1e4bits_verso_v1.03.png)

| Soquete | Chip | Chave |
|---|---|---|
| XU1 | 16 pinos x1: 4164, 41256 | 1 Bit |
| XU2 | 18 pinos x1: 1Mx1 | 1 Bit |
| XU3 | 18 pinos x4: 4464 | 4 Bit |
| XU4 | 20 pinos x4: 44256, 1Mx4 | 4 Bit |

- **Nomes das linhas de dados:** neste esquema vão de DQ1 a DQ8, e no resto do guia de DQ0 a DQ7. O DQ8 daqui é o DQ7 de lá.
- **XU2 corrigido na v1.02:** o desenho de 2018 tinha o pino 16 no GND e o /CAS no pino 4, e assim um 1Mx1 não funciona. Agora o **/CAS está no pino 16 e o pino 4 fica livre**. Quem montou a placa de 2018 deve fazer a mesma mudança com corte de trilha e fio. A v1.01 está em `arquivo`.
- **Mudança em relação ao Eagle:** os furos dos soquetes passaram de 0,81 para 1,016 mm, o mesmo da barra de pinos, para aceitar soquetes ZIF.
- **Conferência:** fora a correção do XU2, as ligações são iguais às do Eagle. Esquema e placa batem nos 109 pinos, e o DRC não tem erros nem ligações faltando, só avisos de serigrafia e de biblioteca. A v1.03 ainda não foi fabricada.

## 8. 40-BIT PORT: conector de 90 pinos (J3)

O 40-BIT PORT (INN-8484) é o acessório que transforma o SIMCHECK em SIMCHECK PLUS e testa SIMM de 72 pinos. O conector J3 tem duas fileiras: ímpares de um lado, pares do outro.

| Pino | Sinal | Pino | Sinal | | Pino | Sinal | Pino | Sinal |
|---|---|---|---|---|---|---|---|---|
| 1 | `+5` | 2 | `WE_1` | | 47 | `DQ19` | 48 | `DQ20` |
| 3 | `X36/-X40` | 4 | `WE_3` | | 49 | `GND` | 50 | `-CAS0` |
| 5 | `NC1` | 6 | `NC2` | | 51 | `A10_CAS2` | 52 | `A11_CAS3` |
| 7 | `GND` | 8 | `DQ0` | | 53 | `-CAS1` | 54 | `-RAS0` |
| 9 | `DQ1` | 10 | `DQ2` | | 55 | `-RAS1` | 56 | `DQ21` |
| 11 | `DQ3` | 12 | `DQ4` | | 57 | `-WA` | 58 | `VSS/NC` |
| 13 | `DQ5` | 14 | `DQ6` | | 59 | `DQ22` | 60 | `DQ23` |
| 15 | `DQ7` | 16 | `VDD` | | 61 | `DQ24` | 62 | `DQ25` |
| 17 | `-CASP` | 18 | `A0` | | 63 | `DQ26` | 64 | `DQ27` |
| 19 | `A1` | 20 | `A2` | | 65 | `DQ28` | 66 | `DQ29` |
| 21 | `A3` | 22 | `A4` | | 67 | `DQ30` | 68 | `DQ31` |
| 23 | `A5` | 24 | `A6` | | 69 | `VDD` | 70 | `DQ32` |
| 25 | `OE_A10` | 26 | `DQ8` | | 71 | `DQ33` | 72 | `DQ34` |
| 27 | `DQ9` | 28 | `DQ10` | | 73 | `DQ35` | 74 | `DQ36` |
| 29 | `DQ11` | 30 | `DQ12` | | 75 | `DQ37` | 76 | `DQ38` |
| 31 | `DQ13` | 32 | `DQ14` | | 77 | `PRD1` | 78 | `PRD2` |
| 33 | `DQ15` | 34 | `A7` | | 79 | `PRD3` | 80 | `PRD4` |
| 35 | `DQ16` | 36 | `VDD` | | 81 | `DQ39` | 82 | `GND` |
| 37 | `A8` | 38 | `A9` | | 83 | `AUX1` | 84 | `A10` |
| 39 | `-RAS3` | 40 | `-RAS2` | | 85 | `AUX2` | 86 | `A11` |
| 41 | `DQ17` | 42 | `DQ18` | | 87 | `WE_4` | 88 | `WE_5` |
| 43 | `GND` | 44 | `VDD` | | 89 | `WE_2` | 90 | `+5` |
| 45 | `GND` | 46 | `VDD` | |  |  |  |  |

- **Nomes:** `-` na frente quer dizer ativo em nível baixo. São os 40 bits de dados (DQ0 a DQ39), 12 linhas de endereço, quatro -RAS, quatro -CAS e o -CASP.
- **Pinos com duas funções:** 51 (`A10` ou `-CAS2`), 52 (`A11` ou `-CAS3`), 25 (`-OE` ou `A10`) e 3 (módulo x36 ou x40). [INF, pelo nome]
- **PRD1 a PRD4:** os pinos de detecção de presença do SIMM de 72 pinos.
- **Origem:** pinagem passada pela INNOVENTIONS ao autor. Confira com o multímetro antes de ligar qualquer coisa.

## 9. Testador de SRAM: portas e pinagem [ROM]

Módulo ligado ao conector de 50 pinos, com um soquete ZIF de 32 pinos. Usado num aparelho em 01/01/2027 com uma 62256 e uma SRAM de 128K x 8.

**O teste grava no chip inteiro.** Não ponha ali NVRAM, EEPROM, FRAM ou SRAM com bateria cujo conteúdo interesse.

O chip fica direto na memória do V20, numa janela de 32 KB no segmento 4000h. As linhas chegam ao soquete fora de ordem, e as que faltam vêm de um 8255 em 888h-88Bh, que também cuida da tensão e da rota dos pinos.

| Porta | Bits | Função |
|---|---|---|
| 888h (A) | 0-4 | liga o caminho dos dados, ativo em 0: 1Eh = x8, 19h = x4 com /OE, 15h = x4, 0Dh = x1, 1Fh = desligado |
| | 5 | usado para detectar o chip |
| | 6-7 | rota dos pinos: 80h = 28 e 32 pinos, C0h = 24 pinos, 00h ou 40h = x4 e x1 |
| 889h (B) | 0-3 | código da tensão (0 a 9: 6,5 / 5,5 / 5,0 / 4,5 / 3,7 / 3,5 / 3,3 / 3,1 / 2,2 / 2,0 V) |
| | 4 | desliga a alimentação do chip |
| | 5-7 | tempo de acesso |
| 88Ah (C) | 0, 1, 2, 5, 3, 4 | pinos 26, 27, 28, 29, 30 e 32 do soquete: endereço ou alimentação [INF]. 10h = 32 pinos, 18h = 28, 14h = 24, 12h = 22, 11h = 20 |
| | 6-7 | 80h = /OE parado em 1; C0h = mede o tempo de acesso |
| 88Bh | | controle do 8255 |

Pinos do soquete de 32 para chips x8 (os menores encostam embaixo, com o pino 16 no GND):

| No chip | A0 | A1 | A2 | A3 | A4 | A5 | A6 | A7 | A8 | A9 | A10 | A11 | A12 | A13 | A14 | A15 | A16 | A17 | A18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pino | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 27 | 26 | 23 | 25 | 4 | 28 | 3 | 31 | 2 | 30 | 1 |
| Vem de | A0 | A1 | A2 | A3 | A4 | A5 | A10 | A11 | C1 | C0 | A6 | A8 | A7 | C2 | A9 | A13 | A12 | C3 | A14 |

"Vem de": A = linha de endereço do V20; C = bit da porta 88Ah.

Dados D0-D2 em 13-15 e D3-D7 em 17-21; /CE em 22, /OE em 24, /WE em 29 e GND em 16.

**Resultados no aparelho:**

| Chip | Tempo de acesso | Tensão mínima | Retenção a 2,0 V |
|---|---|---|---|
| 62256 | 65 ns | 3,1 V, a 115 ns | não |
| 128K x 8 | 61 ns | 3,1 V, a 81 ns | sim |

## 10. Módulo serial

O módulo serial (INN-8448-11) tem pasta própria: [modulo_serial](../../modulo_serial). Lá estão o circuito, a GAL que substitui a PEEL protegida, duas placas novas (uma igual à original e outra com um Pico 2) e a caixa impressa em 3D.
