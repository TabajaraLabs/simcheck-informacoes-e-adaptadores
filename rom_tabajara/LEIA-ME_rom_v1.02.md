# ROM Tabajara para o SIMCHECK 2.55 (firmware 2.54 remendado)

Versão atual: **2.55** (compilação T1.02, 01/01/2027). Gravar numa 27C512 e colocar em U8.

O firmware é da INNOVENTIONS e **não é distribuído**. Aqui estão só o patch [simcheck255_tabajara_T1.02.ips](simcheck255_tabajara_T1.02.ips) e o código-fonte.

## Como montar a sua

1. Leia a sua EPROM 2.54 (64 KB, md5 `fe029bedc1bc7f9c304a8c39dcd44d08`) e guarde a original.
2. Aplique o patch numa cópia (Lunar IPS ou Floating IPS).
3. Confira o md5 do resultado: `222c9344ad9537466a344addebc6fa64` (soma de 16 bits E800).

Para montar pela fonte (Python 3 e GNU binutils x86): `python3 fonte/monta_t.py sua_rom.bin saida.bin saida.ips`

## O que muda em relação à 2.54

- F3 na tela inicial: testes de bancada do conector de 32 pinos e do Bank Adapter, no lugar da DEMO.
- `{L` pela serial responde a versão; `{M` entra num monitor (só na tela inicial). O visor mostra `TABAJARA MONITOR / ESC = EXIT`.
- Um `{` sozinho ou com letra desconhecida não trava mais o aparelho.
- Erro de linha na serial não fecha mais o canal até desligar.
- Telas que não saíam pela serial agora saem.
- A abertura mostra `SIMCHECK Ver2.55`, sem atraso extra. Os textos ficam só em inglês.

## Monitor

Quadro de 9 bytes (comando, offset, segmento, quantidade, extra, soma zero): identificar, ler, gravar, portas, chamar rotina, mudar a velocidade (até 38400) e sair. O lado do PC está em [ponte/simmon.py](../ponte/simmon.py).

## Testado e não testado

- No aparelho, com a 2.55: identificação, monitor, e leitura e gravação no soquete de SRAM pelo SIMCHECK Link 1.06.
- **Ainda não conferido no aparelho:** os testes de bancada do F3 nesta versão e as telas antigas com o módulo de 72 pinos.
- O monitor usa a RAM livre a partir de 0800h (o aparelho tem 8 KB).
