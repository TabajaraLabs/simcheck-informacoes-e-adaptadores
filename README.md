# SIMCHECK: informações e adaptadores

**[Português](#português)** | **[English](#english)**

![Bank Adapter original](docs/figuras/foto_bank_adapter_frente.jpg)

## Português

O **SIMCHECK** é um testador de memórias dos anos 90, da INNOVENTIONS (Houston, EUA). O fabricante não dá mais suporte a ele, e pouca coisa foi publicada sobre como funciona por dentro.

Este repositório reúne o que foi descoberto por engenharia reversa do firmware 2.54 e de um Bank Adapter original, para quem quer entender, consertar ou montar adaptadores.

### O segredo do pino 31

Todo adaptador fala com o SIMCHECK por um único pino extra do conector:

1. **Identificação:** um resistor de 1k liga o pino 31 a uma linha de dados. A linha escolhida diz qual é o adaptador.
2. **Comando:** um pulso no pino 31 manda o adaptador guardar um código de 5 bits que está em /CAS, /W, /RAS, A10 e A11.

| Resistor do pino 31 até | Adaptador |
|---|---|
| DQ7 (pino 25) | 1 bit |
| DQ6 (pino 23) | 4 bits |
| DQ5 (pino 20) | ZIP |
| DQ4 (pino 16) | Bank Adapter |

### O que tem aqui

| Pasta | Conteúdo | Situação |
|---|---|---|
| [docs/pt](docs/pt) | [Manual do firmware 2.54](docs/pt/SIMCHECK254_manual_v1.06.md) e [guia dos adaptadores](docs/pt/ADAPTADORES_SIMCHECK_v1.07.md), em .md e PDF | em português e inglês |
| [bank_adapter/original](bank_adapter/original) | esquema do Bank Adapter original, redesenhado | alguns contatos dos relés ainda por medir |
| [bank_adapter/novo](bank_adapter/novo) | versão nova, com relés comuns em soquete DIP-16 (KiCad) | roteada e simulada; **ainda não fabricada nem montada** |
| [bank_adapter/simulacao](bank_adapter/simulacao) | emulador que roda a ROM contra a netlist do KiCad | funcionando |
| [adaptador_1e4bits](adaptador_1e4bits) | adaptador DIP de 1 e 4 bits, convertido do Eagle para o KiCad | roteado; ainda não fabricado nesta versão |
| [rom_teste](rom_teste) | [patch IPS](rom_teste/simcheck254_teste_v1.01.ips) e fonte de uma ROM com 6 testes de bancada no lugar da DEMO | testada só em emulação |
| [programa_pc](programa_pc) | **SIMCHECK Link**: programa de PC para o SIMCHECK clássico com o módulo serial (Python) | testado no aparelho |
| [desmontagem](desmontagem) | ferramentas que criam a listagem comentada a partir do seu dump | funcionando |

### SIMCHECK Link

Tela do SIMCHECK no PC, teclas remotas, mapa dos chips, registro dos testes com relatório e planilha, e cópia do setup. Para o SIMCHECK / SIMCHECK PLUS clássico, firmware 2.54; **não serve para o SIMCHECK II**. Abre em português ou inglês, conforme o idioma do sistema. Traz uma demonstração com um teste real gravado, que roda sem o aparelho. Instruções em [programa_pc](programa_pc/LEIA-ME_simcheck_link_v1.02.md).

![SIMCHECK Link](docs/figuras/simcheck_link_pt_v1.02.png)

### Bank Adapter novo

Os relés originais são pequenos e difíceis de achar. Esta versão usa relés DPDT de 5 V e 8 pinos, que cabem em soquetes DIP-16. Na simulação, a ROM original aprovou chips 4164, 41256, 1Mx1 e 4Mx1.

![Bank Adapter novo](docs/figuras/placa_bank_adapter_3d_v1.03.png)

### Adaptador de 1 e 4 bits

A placa de 2018, montada / the 2018 board, assembled:

![Adaptador de 2018](docs/figuras/foto_adaptador_1e4bits_2018.jpg)

A v1.03 no KiCad, roteada de novo / v1.03 in KiCad, rerouted:

![Adaptador de 1 e 4 bits](docs/figuras/placa_1e4bits_3d_v1.03.png)

No cobre de baixo / in the bottom copper:

![Verso do adaptador](docs/figuras/placa_1e4bits_verso_v1.03.png)

A v1.03 é a placa roteada de novo. Desde a v1.02 está corrigido o soquete XU2 (1Mx1, 18 pinos): no desenho de 2018 o pino 16 estava no GND e o /CAS no pino 4; agora o /CAS está no pino 16. Os furos aceitam soquetes ZIF.

### Como usar as ferramentas

O firmware pertence à INNOVENTIONS e **não está aqui**. Você precisa do dump da sua própria EPROM 2.54 (64 KB, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`).

**ROM de teste.** O jeito mais fácil é aplicar o patch [simcheck254_teste_v1.01.ips](rom_teste/simcheck254_teste_v1.01.ips) numa cópia do seu dump, com um programa como o Lunar IPS ou o Floating IPS. O resultado deve ter md5 `1cd28d0587974648f3c4bd74babb2685`. Para compilar a fonte (Python 3 e GNU binutils x86):

```
bash rom_teste/fonte/compila.sh sua_rom.bin simcheck254_teste.bin
```

**Listagem comentada** (Python 3 e `pip install capstone`). Copie o dump para `desmontagem/rom.bin` e rode:

```
cd desmontagem
python3 textos.py
python3 v20dis.py
python3 gera.py
```

**Simulação** (Python 3 e `pip install unicorn`). O primeiro número é o caso, de 0 a 7; a lista está em `casos.py`:

```
cd bank_adapter/simulacao
SIMCHECK_ROM=/caminho/sua_rom.bin python3 simula_rapido.py 0 60
```

### Limites

- Nada aqui foi testado num SIMCHECK real além das medidas e do conserto do Bank Adapter original.
- Cada afirmação dos manuais traz a origem: código, foto, medida, manual ou dedução.
- Guarde a EPROM original antes de experimentar a ROM de teste.

## English

**SIMCHECK** is a 1990s memory tester made by INNOVENTIONS (Houston, USA). The manufacturer no longer supports it, and little has been published about how it works inside.

This repository gathers what was found by reverse engineering firmware 2.54 and an original Bank Adapter, for anyone who wants to understand, repair or build adapters.

### The secret of pin 31

Every adapter talks to SIMCHECK through a single extra pin on the connector:

1. **Identification:** a 1k resistor connects pin 31 to one data line. The line chosen tells which adapter it is.
2. **Command:** a pulse on pin 31 tells the adapter to store a 5-bit code present on /CAS, /W, /RAS, A10 and A11.

| Resistor from pin 31 to | Adapter |
|---|---|
| DQ7 (pin 25) | 1-bit |
| DQ6 (pin 23) | 4-bit |
| DQ5 (pin 20) | ZIP |
| DQ4 (pin 16) | Bank Adapter |

### What is here

| Folder | Contents | Status |
|---|---|---|
| [docs/en](docs/en) | [Firmware 2.54 manual](docs/en/SIMCHECK254_manual_en_v1.06.md) and [adapter guide](docs/en/SIMCHECK_ADAPTERS_en_v1.07.md), as .md and PDF | in Portuguese and English |
| [bank_adapter/original](bank_adapter/original) | redrawn schematic of the original Bank Adapter (English PDF: `_en`) | some relay contacts still to be measured |
| [bank_adapter/novo](bank_adapter/novo) | new version with common relays in DIP-16 sockets (KiCad) | routed and simulated; **not manufactured or built yet** |
| [bank_adapter/simulacao](bank_adapter/simulacao) | emulator that runs the ROM against the KiCad netlist | working |
| [adaptador_1e4bits](adaptador_1e4bits) | 1-bit / 4-bit DIP adapter, converted from Eagle to KiCad | routed; this version not manufactured yet |
| [rom_teste](rom_teste) | [IPS patch](rom_teste/simcheck254_teste_v1.01.ips) and source of a ROM with 6 bench tests in place of the DEMO | tested in emulation only |
| [programa_pc](programa_pc) | **SIMCHECK Link**: PC program for the classic SIMCHECK with the serial module (Python) | tested on a real unit |
| [desmontagem](desmontagem) | tools that create the commented listing from your dump | working |

### SIMCHECK Link

The SIMCHECK screen on your PC, remote keys, a chip map, a test log with report and spreadsheet, and setup backup. For the classic SIMCHECK / SIMCHECK PLUS with firmware 2.54; **it is not for the SIMCHECK II**. It includes a demo with a recorded real test, which runs without the unit. It starts in Portuguese or English, following the system language, and you can switch at any time. Instructions in [programa_pc](programa_pc/README_simcheck_link_en_v1.02.md).

![SIMCHECK Link](docs/figuras/simcheck_link_en_v1.02.png)

### New Bank Adapter

The original relays are small and hard to find. This version uses 5 V, 8-pin DPDT relays that fit DIP-16 sockets. In simulation, the original ROM passed 4164, 41256, 1Mx1 and 4Mx1 chips. The board is pictured above.

### 1-bit / 4-bit adapter

v1.03 is the rerouted board. Socket XU2 (18-pin 1Mx1) is fixed since v1.02: the 2018 design had pin 16 on GND and /CAS on pin 4; now /CAS is on pin 16. The holes take ZIF sockets. The board is pictured above.

### Using the tools

The firmware belongs to INNOVENTIONS and **is not included**. You need a dump of your own 2.54 EPROM (64 KB, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`).

**Test ROM.** The easiest way is to apply the patch [simcheck254_teste_v1.01.ips](rom_teste/simcheck254_teste_v1.01.ips) to a copy of your dump, with a program such as Lunar IPS or Floating IPS. The result should have md5 `1cd28d0587974648f3c4bd74babb2685`. To build it from source (Python 3 and GNU binutils for x86):

```
bash rom_teste/fonte/compila.sh your_rom.bin simcheck254_test.bin
```

**Commented listing** (Python 3 and `pip install capstone`). Copy the dump to `desmontagem/rom.bin` and run:

```
cd desmontagem
python3 textos.py
python3 v20dis.py
python3 gera.py
```

**Simulation** (Python 3 and `pip install unicorn`). The first number is the case, 0 to 7; the list is in `casos.py`:

```
cd bank_adapter/simulacao
SIMCHECK_ROM=/path/your_rom.bin python3 simula_rapido.py 0 60
```

The code comments, the listing and the test ROM messages are in Portuguese; the adapter guide has a table translating the LCD messages.

### Limits

- Nothing here was tested on a real SIMCHECK beyond the measurements and the repair of the original Bank Adapter.
- Every statement in the manuals carries its source: code, photo, measurement, manual or inference.
- Keep the original EPROM before trying the test ROM.

## Licença / License

[CC BY-NC 4.0](LICENSE) - Tabajara Labs.

Projeto independente, sem ligação com a INNOVENTIONS. SIMCHECK é marca do seu dono. / Independent project, not affiliated with INNOVENTIONS. SIMCHECK is a trademark of its owner.
