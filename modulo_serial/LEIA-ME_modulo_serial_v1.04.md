# Módulo serial do SIMCHECK (INN-8448-11, PCB-DF-792, VER B)

*[English version](README_serial_module_en_v1.04.md)*

Versão 1.04 - 01/01/2027 - Tabajara Labs

![o módulo original, fechado](fotos/modulo_fechado.jpg)

Este módulo faz duas coisas: liga o SIMCHECK ao PC por uma porta serial e guarda o TEST SETUP. Para usar com o PC há o programa [SIMCHECK Link](../programa_pc).

Levantado pelas fotos da placa (frente e verso), pela ROM 2.54 e pelo Apêndice I do manual. **A GAL16V8 no lugar da PEEL funcionou no aparelho em 01/01/2027** (seção 5). Medido com multímetro: só U2.15 com U3.14. Na coluna "Como sei": **F** = trilha vista nas fotos; **D** = o trecho passa embaixo de um CI e foi deduzido; **P** = ligação padrão do datasheet.

![frente da placa](fotos/frente_retificada.jpg)

## 1. Peças

| Ref. | Peça | Função |
|---|---|---|
| U1 | 24C01A | EEPROM do TEST SETUP |
| U2 | PEEL18CV8 "SERPAL" (protegida) | decodificação e linhas I²C |
| U3 | SCC2691AC1N24 | UART |
| U4 | MAX232CPE | níveis RS-232 |
| cristal | marcado 368CS27 (deve ser 3,6864 MHz) | relógio da UART |
| C4-C7 | tântalos | bomba de carga do MAX232 |
| D1, R4 | diodo e resistor para V- | saída TxD em "OU" |
| R1 | resistor para +5 V | pull-up do SDA |
| LED1 / LED2 | verde / vermelho | recepção / transmissão |
| R5, D2 | não montados | |

## 2. Conector de 50 vias

Os pinos ímpares ficam na face dos componentes e os pares na face da solda. Confere com o manual: todos os GNDs (5, 13, 27, 37, 43, 47, 50) chegam à mesma trilha.

| Pino | Sinal | Vai para | Como sei |
|---|---|---|---|
| 3, 4 | +5V | alimentação | F |
| 5, 13, 27, 37, 43, 47, 50 | GND | terra | F |
| 8 | MA2 | U3.6 (A2) | F |
| 9 | MA3 | U2.2 | F |
| 10 | MA4 | U2.3 | F |
| 17 | MA10 | U2.5 | D |
| 20 | PA0 | U3.8 (A0) | D |
| 21 | PA1 | U3.7 (A1) | D |
| 22 | -RD | U2.8 e U3.1 (RDN) | D |
| 26 | REG4 | U2.6 | D |
| 29 a 36 | PD0 a PD7 | U3.22 a U3.15 (D0 a D7) | F/D |
| 39 | -WR | U3.23 (WRN) e U2.7 | F/D |
| 40 | -W | U2.4 | F |
| 46 | RESET | U3.11 | D |

Os outros pinos não são usados aqui, nem a interrupção (49).

## 3. Pinos da PEEL

| Pino | Sinal | Como sei |
|---|---|---|
| 1 | ligado ao pino 14 [deve ser o relógio dos registros] | D |
| 2, 3, 4, 5 | MA3, MA4, -W, MA10 | F/D |
| 6, 7, 8 | REG4, -WR, -RD | D |
| 9 | TxD da UART (U3.3), que também vai ao MAX232 | F/D |
| 10, 20 | GND, +5V | F |
| 11 | RxD (saída 9 do MAX232), que também vai à U3.2 | F/D |
| 12 | SCL da EEPROM | D |
| 13 | SDA da EEPROM, que também vai à U3.5 (MPI) | D |
| 14 | vai ao pino 1 | F/D |
| 15 | seleção da UART (U3.14, CEN) | medido |
| 16, 17 | sem trilha encontrada | D |
| 18 | LED2 vermelho | D |
| 19 | LED1 verde | D |

As deduções se apoiam em duas coisas: na face dos componentes as trilhas não podem se cruzar, e cada sinal precisa chegar a algum lugar para a ROM funcionar.

## 4. Como funciona

O SIMCHECK já decodifica o bloco 80h-9Fh num sinal só, o REG4. Dentro dele a PEEL separa:

| Porta | MA4 | MA3 | Destino |
|---|---|---|---|
| 80h, 181h ... 585h | 0 | 0 | UART |
| 1090h | 1 | 0 | linhas I²C da EEPROM |
| 1898h / 189Bh | 1 | 1 | outro módulo ("handler"), não este |

O endereço vem repetido no byte alto porque as linhas MA são multiplexadas: trazem primeiro A0-A7 e depois A8-A15. Com os dois bytes iguais, o sinal não muda no meio do ciclo.

Na porta 1090h o **dado não importa**: escrever põe a linha em 1 e ler põe em 0. Quem escolhe a linha são o -W e o MA10, que a ROM prepara antes pelas portas 20h e 40h:

| -W | MA10 | Linha |
|---|---|---|
| 0 | tanto faz | SCL |
| 1 | 0 | SDA |
| 1 | 1 | habilita (1) ou solta (0) o SDA |

O SDA é lido pela entrada MPI da UART, no bit 6 da porta 585h.

**Saída TxD:** a saída 7 do MAX232 passa pelo D1 e o R4 puxa a linha para V-. Assim a saída só empurra para cima.

**Para que serve a EEPROM:** é ela que guarda o TEST SETUP com o aparelho desligado (tamanho, velocidade, testes a pular, limites). Ao ligar, a ROM copia o conteúdo para a RAM. Sem o módulo, o SIMCHECK funciona, mas volta ao setup de fábrica a cada vez que é ligado. O manual diz o mesmo (p. 80). Na placa com o Pico 2, quem guarda é a flash do próprio Pico.

## 5. GAL16V8 no lugar da PEEL

`gal/SERPAL_GAL16V8_v1.01.jed` entra no mesmo soquete, na mesma posição. **Não é cópia da PEEL**: são equações novas que atendem à ROM. Serve GAL16V8 comum (Lattice, Philips, National), de qualquer velocidade.

| Simulado com a ROM 2.54 e a 24C01A | Resultado |
|---|---|
| ligar | "SIMCHECK SETUP!", 22 bytes lidos iguais aos da EEPROM |
| gravar setup com `{S` | 21 de 22 bytes iguais; o 9º (708h) a própria ROM zera em 068Bh |
| disputa no SDA | nenhuma |
| UART selecionada por engano em 1090h | nenhuma vez |
| controle: MA10 invertido | "NVRAM WAS NOT DETECTED" |
| controle: -W invertido | "NVRAM WAS NOT DETECTED" |

**No aparelho (01/01/2027):** a continuidade U2.15 - U3.14 bipou e, com a GAL gravada com este JED, o módulo "funcionou 100%", segundo o dono. Isso confirma na prática os sinais que o JED usa. Seguem como dedução: o pino 1 ligado ao 14 e os pinos 16 e 17 sem trilha, que não fazem falta para a GAL.

### Ensaio

1. Desligado, com o soquete da U2 vazio: conferir continuidade entre **U2 pino 15 e U3 pino 14**. Se não bipar, parar.
2. Encaixar a GAL com o chanfro para o lado do DB9 e ligar.
3. Deve aparecer "SIMCHECK SETUP!", o LED verde aceso e o vermelho piscando de vez em quando.

Se aparecer "NVRAM WAS NOT DETECTED", a UART está certa e o erro está em SCL, SDA, -W ou MA10. Se a mensagem de NVRAM nem aparecer e o PC não receber nada, o erro está na seleção da UART.

## 6. As duas placas novas

Projeto próprio, com passagem de 50 vias: um conector **macho** de cada lado e o circuito no meio. Os dois conectores são iguais, pino a pino, então tanto faz qual vai no SIMCHECK e qual vai no periférico. As duas têm o mesmo contorno (100 x 92 mm), os mesmos furos (M3) e os LEDs no mesmo lugar: cabem na mesma caixa.

![placa clone](figuras/serial_clone_3d_v1.00.png)

![placa com o Pico 2](figuras/serial_pico2_3d_v1.00.png)

| | `placa_clone/` | `placa_pico2/` |
|---|---|---|
| Circuito | o do módulo original, com GAL16V8 | só um Pico 2, 1 diodo, 2 LEDs e 2 resistores |
| Ligação com o PC | DB9 fêmea, cabo direto | USB do Pico (aparece como porta COM) |
| Lógica testada no aparelho | sim (a GAL, no módulo original) | **não**, só em simulação |
| DRC do KiCad | sem erros nem ligações faltando; 17 avisos de serigrafia | sem erros nem ligações faltando; 21 avisos |
| Placa fabricada | não | não |

Arquivos de cada pasta: esquema (e PDF), placa **roteada** pelo Freerouting, Gerbers num zip e placa `_sem_rotas`, com tudo posicionado, para rotear à mão.

**Por que há tantas trilhas cruzadas:** com conectores de 90° em lados opostos, um fica girado 180° em relação ao outro, e os 50 fios chegam em ordem invertida.

### Lista de peças: clone

| Ref. | Peça |
|---|---|
| J1, J2 | IDC 50 vias macho, com caixa, 90 graus |
| J3 | DB9 fêmea para placa, 90 graus |
| U1 | 24C01 ou 24C02 |
| U2 | GAL16V8 com o JED `SERPAL_GAL16V8_v1.01` (ou a PEEL original) |
| U3 | SCC2691AC1N24 (DIP-24 estreito) |
| U4 | MAX232 |
| Y1, C8, C9 | cristal 3,6864 MHz e 2 x 22 pF |
| C1, C2, C3 | 100 nF |
| C4 a C7 | 10 uF x 25 V |
| D1 | 1N4148 |
| R1 / R4 | 10k / 4k7 |
| R2, R3 | 470 |
| LED1, LED2 | 3 mm, verde (RX) e vermelho (TX) |

### Lista de peças: Pico 2

| Ref. | Peça |
|---|---|
| J1, J2 | IDC 50 vias macho, com caixa, 90 graus |
| U1 | Raspberry Pi **Pico 2** (o Pico comum não aceita 5 V) |
| D1 | 1N5817 (não trocar por fio) |
| R1, R2 | 330 |
| LED1, LED2 | 3 mm, verde (RX) e vermelho (TX) |

## 7. Firmware do Pico 2

`firmware_pico2/simcheck_serial_v1.00.uf2`: segure BOOTSEL, ligue na USB e copie o arquivo para a unidade que aparece.

Um núcleo só cuida do barramento. O outro cuida da USB, dos LEDs e de guardar o setup na flash. Sem setup gravado, ele começa com o de fábrica.

O binário foi executado num Cortex-M33 emulado, ligado à ROM 2.54 num V20 emulado: a ROM achou o módulo, e `{R` e `{S` funcionaram. Do -RD até o dado pronto são de 16 a 24 instruções (cerca de 0,1 a 0,2 us a 150 MHz, estimado). O SCC2691 original tem tempo de acesso dessa mesma ordem.

**O que só o aparelho responde:** se o Pico acorda antes de o SIMCHECK procurar o módulo, se ele responde a tempo no barramento real e se os 3,3 V de saída bastam.

### Ensaio com fios, antes de fabricar

| Pico 2 | Sinal | Pino do slot |
|---|---|---|
| GP0 a GP7 | PD0 a PD7 | 29 a 36 |
| GP8, GP9 | PA0, PA1 | 20, 21 |
| GP10, GP11, GP12 | MA2, MA3, MA4 | 8, 9, 10 |
| GP13 | MA10 | 17 |
| GP14 | -W | 40 |
| GP15 | REG4 | 26 |
| GP16 | -RD | 22 |
| GP17 | -WR | 39 |
| GP18 | RESET | 46 |
| GP19, GP20 | LED vermelho, LED verde (com 330 em série) | |
| GND | GND | 5 |
| VSYS, pelo 1N5817 (faixa para o Pico) | +5V | 3 |

Os pinos 1 e 2 do slot têm **9 V sem regulagem**. Não encostar neles.

## 8. Caixa impressa em 3D

![caixa explodida](figuras/serial_caixa_explodida_v1.00.png)

`caixa_3d/`: base, tampa e **um painel de frente por versão**. Mede 106 x 99,6 x 31 mm e fecha com **4 parafusos M3 x 16** por baixo. Eles passam pelos furos da placa e rosqueiam na tampa.

| Arquivo | Quando usar |
|---|---|
| `base_v1.00.stl`, `tampa_v1.00.stl` | sempre (já na posição de imprimir, sem suporte) |
| `painel_clone_v1.00.stl` | placa clone: DB9 e LEDs |
| `painel_pico_soldado_v1.00.stl` | Pico 2 soldado com a barra de pinos normal |
| `painel_pico_soquete_v1.00.stl` | Pico 2 em soquete de 8,5 mm |

**Montagem:** encaixe o painel no DB9 (ou nos LEDs), desça placa e painel juntos na base, com o painel na ranhura, ponha a tampa e aparafuse.

Conferido com os modelos 3D do KiCad: nenhuma peça toca a caixa, a placa desce livre, a tampa desce livre, e os plugues de 50 vias, DB9 e USB alcançam os conectores. **Ainda não foi impressa.** Conectores de outra marca podem ter medidas diferentes: compare antes.

## 9. Arquivos

`fotos/` (originais, retificadas e o módulo fechado), `figuras/` (desenhos), `gal/` (JED e fonte), `simulacao/` (simuladores e resultados), `ferramentas/` (scripts que geram os esquemas e posicionam as placas). O `roda.py` e o `roda_pico.py` dependem do emulador que está em `bank_adapter/simulacao` e da sua ROM.
