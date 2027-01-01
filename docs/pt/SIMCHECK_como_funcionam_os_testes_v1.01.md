# Como o SIMCHECK testa memória

*Por que cada teste existe, como ele é feito e como funciona. Firmware 2.54 do SIMCHECK / SIMCHECK PLUS (INNOVENTIONS). Tabajara Labs, janeiro de 2027.*

Isto foi tirado da desmontagem da ROM. Os laços principais foram depois rodados num emulador do aparelho, para ver o que cada um realmente escreve, lê e faz com a alimentação. Cada seção diz o quanto foi conferido. Nada aqui foi medido com osciloscópio, e a ROM Tabajara 2.55 não mudou os testes.

## 1. Antes dos testes: como uma DRAM falha

Cada bit de uma DRAM é um **capacitor minúsculo** com um transistor servindo de chave. Carregado vale um estado, descarregado vale o outro. Três consequências explicam quase todos os testes:

1. **O capacitor vaza.** Se ninguém ler e regravar a célula de tempos em tempos (o *refresh*), o bit se perde. Calor aumenta o vazamento.
2. **A carga é pequena.** Para ler, um amplificador compara a célula com uma referência. Tensão instável ou ruído podem fazer a comparação dar errado.
3. **As células são vizinhas e organizadas em linhas e colunas.** O endereço entra em duas metades (sinal **RAS** para a linha, **CAS** para a coluna). Pode haver bit preso, célula que muda quando a vizinha é escrita, linha de endereço aberta ou em curto.

Por isso um chip pode passar num teste simples e travar o micro meia hora depois. O SIMCHECK vai apertando as condições.

## 2. A sequência

| Ordem | Na tela | O que procura |
|---|---|---|
| 1 | BASIC | chip ausente, ligações, tamanho, largura, velocidade, bits mortos |
| 2 | VOLTAGE-CYCLING | falhas que só aparecem numa tensão ou num tipo de ciclo |
| 3 | FAST PAGE MODE | o modo de acesso rápido dentro de uma linha |
| 4 | VOLT-BOUNCE | célula que não aguenta a tensão mudar entre gravar e ler |
| 5 | MARCH UP/DOWN | bit preso, endereçamento e interferência entre endereços |
| 6 | Rel. Refresh | quanto tempo a célula segura o dado |
| 7 | Rel. Spikes | quanta agressão na alimentação o chip aguenta |
| 8 | CHIP-HEAT | aquece o chip pelo próprio uso |
| 9 | F.T. | confere de novo, com o chip quente |
| depois | AUTO-LOOP | repete sem parar, variando padrões e tensão |

O BASIC roda com F1. O bloco de 2 a 9 é o **EXTENSIVE**. No menu de configuração dá para pular qualquer etapa.

Os "padrões" citados abaixo são valores de 16 bits em hexadecimal. Por exemplo, `55AA` alterna 0 e 1 entre bits vizinhos (um xadrez), e `F00F` alterna de quatro em quatro.

## 3. BASIC

**Por que:** antes de testar a fundo é preciso saber se há memória ali, de que tamanho, quantos bits e quão rápida. Também pega os defeitos grosseiros.

**Como é testado:**

- **Há alguém respondendo?** Enche 64 KB com zeros e lê. Se tudo voltar como 1, nada respondeu.
- **Tamanho e endereços:** grava marcas diferentes em endereços que só se separam por um bit de endereço. Se uma aparece em cima da outra, aquele bit não existe naquele chip, ou a linha está com problema.
- **Largura:** descobre quantos bits respondem e se há bit de paridade.
- **Velocidade:** começa num ciclo rápido, grava e lê um trecho; se errar, passa para o ciclo seguinte, mais lento, até passar. Faz isso a 5,0 V e a 4,5 V e fica com o pior resultado.

**Como funciona:** memória que não existe não devolve o que foi gravado, e um bit de endereço inexistente faz dois endereços caírem na mesma célula. A velocidade é uma busca: o menor tempo em que o dado ainda volta certo.

*Conferência: presença e busca de velocidade lidas no código. Tamanho e largura entendidos só em linhas gerais.*

## 4. VOLTAGE-CYCLING

**Por que:** um chip marginal pode funcionar a 5,0 V e falhar a 4,5 ou 5,5 V, que são os limites de uma fonte de 5 V com 10% de tolerância.

**Como é testado:** a ROM tem uma **tabela de passos**, uma para cada família de tamanho. Cada passo diz três coisas: a tensão (4,5, 5,0 ou 5,5 V), o padrão de bits e o tipo de ciclo. Em módulos pequenos são uns 12 passos, com padrões como `0000`, `FEFE`, `55AA`, `CC33`, `FFFF`, `F00F`, `C33C`, cada um numa tensão. Em módulos grandes são menos passos, cada um repetido com quatro temporizações.

Em cada passo a tensão é ajustada, a memória é preenchida, copiada em blocos de um lado para o outro (nos módulos pequenos há também uma pausa de poucos milissegundos) e por fim comparada com o padrão.

**Como funciona:** a cópia em blocos usa a instrução de repetição do processador, que lê e escreve sem intervalo. Se uma célula devolver um bit errado no meio do caminho, o erro segue junto na cópia e aparece na comparação final.

*Conferência: tensões, padrões e ordem observados no emulador. O que cada "tipo de ciclo" muda eletricamente não foi decifrado, porque depende da lógica em PAL do aparelho.*

## 5. FAST PAGE MODE

**Por que:** placas usam o modo de página para ler várias colunas seguidas sem repetir o endereço da linha. Um chip pode funcionar em acesso normal e falhar nesse modo.

**Como é testado:** linha por linha, grava 256 colunas com valores de 0 a 255, conferindo. Depois trava o **RAS** em nível ativo (a linha fica "aberta") e lê as 256 colunas variando só a coluna.

**Como funciona:** como cada coluna tem um valor diferente, uma troca de coluna, um atraso ou uma linha que não se mantém aberta aparecem na hora. A tela acusa o erro com uma letra e a posição.

*Conferência: lido no código. O teste é pulado em módulos pequenos e em alguns tipos.*

## 6. VOLT-BOUNCE

**Por que:** é o caso que o voltage cycling não cobre. Lá se grava e se lê na mesma tensão. Na vida real a fonte pode estar num valor quando o dado é gravado e em outro quando ele é lido, quando um drive ou um motor puxa corrente.

**Como é testado:** com o padrão `55AA`, em cada bloco de 256 mil endereços:

1. grava a **5,5 V** e confere a **4,5 V**;
2. grava a **4,5 V** e confere a **5,5 V**.

![Voltage bounce](teste_bounce_pt.png)

**Como funciona:** a carga guardada na célula depende da tensão na hora da escrita, e a referência do amplificador depende da tensão na hora da leitura. Gravar alto e ler baixo, ou o contrário, é o pior casamento possível dentro da faixa.

Módulos com paridade ganham passadas extras para o nono bit. Em memória de 64K muito lenta o teste é dispensado (a tela avisa `NO V.B.-SLOW 64K`). Há ainda uma rotina adicional para certos SIMMs de 72 pinos, que não foi estudada.

*Conferência: sequência de tensões, gravações e comparações observada no emulador.*

## 7. MARCH UP/DOWN

**Por que:** é o teste clássico de memória. Pega bit preso em 0 ou 1, bit que não consegue mudar, endereços trocados ou repetidos e escrita que altera outra posição.

**Como é testado:** a 5,0 V, enche tudo com `55AA` e faz quatro passadas:

| Passada | Sentido | Em cada posição: lê e confere | e grava |
|---|---|---|---|
| 1 | subindo | `55AA` | `AA55` |
| 2 | subindo | `AA55` | `55AA` |
| 3 | descendo | `55AA` | `AA55` |
| 4 | descendo | `AA55` | `55AA` |

Entre os blocos, o programa varre a memória lendo posições espaçadas, para manter o refresh.

**Como funciona:** cada posição é lida **antes** de ser sobrescrita. Se uma escrita anterior tiver estragado uma posição mais à frente, a "marcha" chega lá e encontra o valor errado. Subir e descer é o que permite pegar interferência nos dois sentidos. Cada bit é visto em 0 e em 1.

Módulos com paridade ganham uma passada com `FFFE`, e módulos de alguns tipos uma com `CC33`.

*Conferência: as quatro passadas observadas no emulador.*

## 8. Rel. Refresh

**Por que:** mede a folga de retenção. Um chip pode estar dentro da especificação e mesmo assim segurar a carga muito menos que os outros, o que é sinal de envelhecimento ou de fabricação ruim.

**Como é testado:** grava o padrão, **espera sem fazer nada** e confere. Se passar, dobra a espera e repete, até 8 vezes. As esperas valem 128, 256, 512 e assim por diante até 16384 unidades de atraso, o que dá de cerca de um décimo de segundo até mais de 10 segundos. O chip normalmente só precisa garantir alguns milissegundos.

**Como funciona:** a nota é o número mostrado na tela. **1** quer dizer que falhou já na primeira espera; **9**, que passou em todas. É uma nota comparativa: não gera erro, a não ser que você configure um limite mínimo (`LIMIT:REL.REF.<`).

O teste olha só os primeiros 256 mil endereços, como amostra.

*Conferência: esperas observadas no emulador. A duração em segundos é estimada pelo laço e pelo clock do processador, não medida.*

## 9. Rel. Spikes

**Por que:** avalia quanto ruído na alimentação o chip suporta sem perder o que está guardado.

**Como é testado:** são 9 níveis. Em cada um, grava o padrão, sacode a alimentação N vezes (N é o número do nível), volta a 5,0 V e confere.

| Nível | A alimentação alterna entre | Duração de cada degrau (unidades) |
|---|---|---|
| 1 a 3 | 3,6 V e 5,5 V | 1, 3, 5 |
| 4 e 5 | **Vdd cortado** e 5,5 V | 7, 9 |
| 6 a 9 | **Vdd cortado** e **6,5 V** | 11, 13, 15, 47 |

![Rel. Spikes](teste_spikes_pt.png)

**Como funciona:** cada nível é mais violento que o anterior: mais pulsos, mais longos e com maior excursão. Para no primeiro nível que estragar o dado. A nota vai de 1 a 9, quanto maior melhor, e também aceita limite (`LIMIT:R.SPIKES<`).

Os níveis altos saem **de propósito** da especificação (6,5 V e alimentação cortada). É um teste de comparação entre chips. O corte leva o Vdd a algo em torno de 1,5 V, valor que vem da análise do hardware e não foi medido.

*Conferência: níveis, tensões e durações observados no emulador. Os desenhos são esquemáticos, sem escala de tempo.*

## 10. CHIP-HEAT (o "heat soak")

**Por que:** muita falha só aparece com o chip quente, porque o calor aumenta o vazamento e muda os atrasos internos.

**Como é testado:** o aparelho não tem resistência nem forno. Ele **faz o chip trabalhar sem parar**: copia blocos de 256 KB de um lado para o outro, em sequência, por cerca de **20 segundos**, e na maioria dos tamanhos por mais 20 segundos com outro tipo de ciclo.

**Como funciona:** DRAM consome energia principalmente quando é acessada. Acesso contínuo é o maior consumo possível, e o chip se aquece sozinho. Durante o aquecimento **nada é conferido**: a verificação vem em seguida, no F.T.

*Conferência: laço de cópia observado no emulador; os 100 "tiques" de 200 ms de cada fase foram lidos no código. A temperatura atingida não foi medida. Alguns tipos de módulo usam uma variante com até quatro fases.*

## 11. F.T. (verificação final)

**Por que:** aproveitar o chip ainda quente.

**Como é testado:** a 4,5 V, mede a velocidade de novo e roda mais uma volta de padrões.

**Como funciona:** chip quente e tensão baixa é a combinação em que ele fica mais lento. Se era marginal, é aqui que aparece.

*Conferência: lido no código.*

## 12. AUTO-LOOP

**Por que:** alguns defeitos dependem do **conteúdo**: a célula só erra com certa combinação de valores ao redor. Esses só aparecem insistindo, às vezes por horas.

**Como é testado:** passadas sem fim, até você apertar ESC.

- A tensão alterna entre 4,5 e 5,5 V a cada 16 passadas.
- As passadas pares e ímpares usam dois geradores diferentes: um repete blocos de vários tamanhos com o valor e o seu inverso; o outro monta um desenho de 16 palavras, escolhendo em cada uma o padrão ou o inverso, e espalha pela memória.
- Depois de conferir, inverte tudo e repete.

**Como funciona:** ao mudar o tamanho dos blocos e o desenho, cada célula acaba vendo muitas vizinhanças diferentes. A tela mostra o número da volta (`LOOP#`).

*Conferência: estrutura lida no código.*

## 13. O que ainda não foi estudado

- O teste de bit único (F3), que testa chip por chip.
- Os tipos de ciclo programados na lógica do aparelho.
- As variantes para SIMMs de 72 pinos, porta de 40 bits, DIMMs, EDO e o testador de SRAM.
- Medições no osciloscópio para confirmar tempos e tensões no aparelho real.

## 14. Trechos comentados

Citação parcial, para fins didáticos, do firmware 2.54 do SIMCHECK / SIMCHECK PLUS, cujos direitos pertencem a INNOVENTIONS / seu autor, David Y. Feinstein. Os nomes e comentários são nossos.

### O coração do march

```
928F  prox: cmp [di], bx          ; lê o que deveria estar lá (BX)
            jne  erro             ; diferente? achou o defeito
            stosw                 ; grava o novo valor (AX) e anda
            dec  cx
            jne  prox             ; próxima posição
```

### Volt-bounce

```
904E  Define_Tensao(1) + enche    ; 5,5 V: grava o bloco
      Define_Tensao(3) + confere  ; 4,5 V: confere
      enche                       ; grava de novo a 4,5 V
      Define_Tensao(1) + confere  ; 5,5 V: confere
```

### A espera que dobra (Rel. Refresh)

```
92EA  call enche                  ; grava o padrão
92F4  mov  ax, bx
92F6  call Atraso_AX              ; espera BX unidades, sem tocar na memória
92FD  call confere                ; confere
9300  jne  fim                    ; errou: fim
9302  inc  cl                     ; passou: sobe a nota
9304  cmp  cl, 0Ah
9307  je   fim
9309  rol  bx, 1                  ; dobra a espera
930B  jmp  92EA
```

### Um pulso do Rel. Spikes

```
937C  cmp  ch, 4                  ; níveis 1 a 3 ou 4 em diante?
9381  call Vdd_corta              ; 4+: corta o Vdd
9387  al=7: Define_Tensao         ; 1 a 3: 3,6 V
938C  mov  ax, bx
938E  call Atraso_AX              ; largura do degrau
9391  mov  al, 0
9393  cmp  ch, 5                  ; 6,5 V se o nível passa de 5
9396  ja   939A
9398  mov  al, 1                  ; senão 5,5 V
939A  call Define_Tensao
939F  call Atraso_AX
93A2  dec  cl
93A4  jne  937C                   ; repete N vezes (N = nível)
```

## Para quem quiser conferir (endereços na EPROM 2.54)

| Rotina | Endereço |
|---|---|
| Sequência do EXTENSIVE | 8B30h |
| Voltage cycling | 88E7h |
| Page mode | FAA3h |
| Volt-bounce | 8F55h |
| March | 908Bh |
| Rel. Refresh | 92BAh |
| Rel. Spikes | 9346h |
| Chip-heat | F101h e 9407h |
| F.T. | 868Eh |
| Auto-loop | 9478h |
| Presença e velocidade | D342h e D5F5h |
