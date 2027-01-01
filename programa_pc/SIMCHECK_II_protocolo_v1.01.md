# Protocolo serial do SIMCHECK II (ROM 1.55) - v1.01, 01/01/2027

Levantado por leitura da ROM 1.55 e do programa original 2.10 (`sim2e.exe`). **Nunca testado num aparelho.**
"ROM" = as rotinas de transmissão da própria ROM foram rodadas num emulador; "leitura" = só lido no código.

## Linha serial
19200 bps, 8 bits, sem paridade. O programa original configura 2 stop bits e liga o RTS.

## Do PC para o aparelho
| Envio | Efeito | Como se sabe |
|---|---|---|
| `{V` + v v + CR | responde `v v CR`, com a versão da ROM (0x9B = 1.55). v = 0xD1 (programa 2.09) | ROM |
| `{N` + v v + CR | responde com a mensagem `[n` (número de série) | ROM |
| `[r0` CR | responde `[a` (versão) e passa a espelhar o que faz | leitura (resposta: ROM) |
| `[r1` CR | o mesmo que apertar F1 | leitura |
| `[r4d1` CR | mostra a versão do programa no visor e segue como F1 (ROM 0x80 ou mais) | leitura |
| `[r2` / `[r3` | entra e sai do ajuste remoto | leitura, não usado no nosso programa |
| `[r1xx`, `[r2xx`, `[r5xx`, `[r6xx` | ajustes remotos (tipo, velocidade e outros) | só parte entendida, não usado |

A ROM trata `{` e `[` no mesmo receptor.

## Do aparelho para o PC
Cada mensagem é `[`, uma letra, dados de tamanho conhecido e CR. Os dados são binários (pode haver 0x0D no meio).

| Mensagem | Dados | Significado | Como se sabe |
|---|---|---|---|
| `[a` | 1 byte | versão da ROM (155 = 1.55) | ROM |
| `[n` | 2 bytes (baixo, alto) e às vezes 1 a mais | número de série | ROM |
| `[v` | 1 byte | tensão: V = byte x 0,02 + 1,22; 0 = desligada | ROM + programa |
| `[s` | ns (1), valor (2, baixo primeiro) | velocidade; o segundo valor não foi identificado | ROM + programa |
| `[u` | 2 bytes de sinalizadores, 2 de profundidade | módulo detectado (bits não decodificados) | ROM |
| `[f` | 2 bytes (alto, baixo) | frequência em MHz | leitura |
| `[x` | 1 byte | estado do teste (valores não decodificados) | ROM |
| `[e` | 1 byte | código de evento (idem) | ROM |
| `[z` | linha (1 ou 2), tamanho, texto com zero no fim | linha do visor | ROM |
| `[l` | tamanho, texto | linha para o relatório | ROM |

Texto fora de mensagens é relatório. No programa original, 0x1C vira `:`, e 0x1D e `~` são ignorados.

## O que falta saber
- Se o aparelho aceita os comandos colados ou precisa de pausa entre os bytes.
- O significado dos valores de `[x`, `[e` e dos bits de `[u`, e a ordem em que as mensagens chegam num teste real.
- Quais teclas, além de F1, podem ser acionadas pela serial.
