# SIMCHECK Link v1.03 (01/01/2027)

*[English version](README_simcheck_link_en_v1.03.md)*

Programa de PC para o **SIMCHECK / SIMCHECK PLUS** clássico (firmware 2.54) com o módulo de interface serial. **Ainda não serve para o SIMCHECK II.** Tabajara Labs, www.tabalabs.com.br.

![Pente de 72 pinos no SINGLE BIT](../docs/figuras/simcheck_link_pt_v1.03.png)

## Como usar

1. Encaixe o módulo serial com o SIMCHECK **desligado** e ligue o aparelho. Ele só procura o módulo ao ligar.
2. Dê dois cliques em `SIMCHECK_Link.bat`. Precisa do Python 3; o pyserial ele instala sozinho.
3. Escolha a porta e clique em **Conectar**. Feche antes qualquer programa que use a porta.

Serve o módulo original ou um dos dois de [modulo_serial](../modulo_serial).

Sem o aparelho, **Demonstração** toca gravações de testes reais: oito 4164, um pente de 72 pinos e uma SRAM 62256. Há outras em `gravacoes`; abra pela aba Serial, em **Tocar gravação**.

**Idioma:** o programa abre em português se o Windows estiver em português, e em inglês nos outros casos. Para trocar, use a caixa no canto inferior direito.

## O que tem

| Aba | Para quê |
|---|---|
| Painel | tela do aparelho, teclas ESC, F1, F2 e F3 (na tela ou no teclado), desenho do que está no soquete, tensão, velocidade e etapas |
| Registro | cada teste vira uma ficha; aceita etiqueta e comentário, gera relatório para imprimir e planilha CSV |
| Setup | lê, salva em arquivo e grava o setup; escolhe as etapas a pular |
| Serial | mostra a conversa crua, grava e toca sessões |

O registro fica em `dados`, ao lado do programa.

## Novidades da 1.03

**O desenho acompanha o adaptador.** Cada bit aparece na cor do resultado:

| No SIMCHECK | O programa desenha |
|---|---|
| Bank Adapter | até 9 chips, com a velocidade de cada um |
| Adaptador de 1 chip | o chip, com os pinos de dados |
| Pente de 30 pinos | o pente e os chips |
| 40-BIT PORT | o pente de 72 pinos, bancos, chips, e **os pinos com defeito** |
| Testador de SRAM | a SRAM com os pinos de dados D0 a D7 |

**Ficha do que está sendo testado.** Capacidade, organização, paridade, bancos e linhas RAS, EDO, código Presence Detect e se ele confere com o tamanho, velocidade a frio e a quente, tensões de teste. Para SRAM: número de pinos, acesso Taa e Tace, menor tensão de funcionamento e se ela segura os dados a 2,0 V.

**Telas que o SIMCHECK não manda.** O TEST FLOW inteiro, por exemplo, só aparecia no visor do aparelho. O programa agora remonta essas telas a partir das teclas que você aperta nele. Para ver os valores certos, leia o setup antes, na aba Setup.

**Aviso de teste parcial.** Se o SHORT BASIC estiver ligado no aparelho, o resultado aparece como PASSOU (TESTE PARCIAL).

## Bom saber

- **O número de chips do pente é deduzido.** O SIMCHECK não conta chips; o programa calcula pelo tamanho e pelos bancos. Quando há mais de uma montagem possível, clique no desenho para ver a outra.
- **Use as teclas do programa no TEST FLOW.** Se apertar as do aparelho, o programa não tem como saber qual foi e avisa.
- **Uma tecla leva até 0,6 s para responder.** O aparelho lê a serial a cada 200 ms, e o programa espera 0,45 s entre teclas para não perder nenhuma.
- **"Sem sinal" durante o Page Mode é normal:** o aparelho para de transmitir por alguns segundos.
- **Não aperte ESC durante o bipe de erro:** o aparelho só diz qual chip falhou depois do bipe.
- **Ler ou gravar o setup** manda um ESC antes, para acertar o ritmo com o aparelho. Por isso só funciona em espera (standby).
- **"SERIAL ERROR CHANNEL CLOSED" no aparelho:** ele fechou a serial por ruído ou cabo mexido. Desligue e ligue.
- **Não teste EEPROM nem NVRAM no testador de SRAM:** o teste escreve por cima e apaga o conteúdo.
- `gera_exe.bat` cria um `.exe` para PC sem Python.

## Testes feitos

- **No aparelho:** Bank Adapter com chips de 64K, um pente de 72 pinos (16 MB EDO) no 40-BIT PORT e SRAMs de 32K e 128K. Leitura **e gravação** do setup também foram conferidas num SIMCHECK real.
- **Nos menus:** um robô percorreu 67 telas da ROM 2.54 emulada e comparou o visor com o programa. Sobrou uma diferença: o ON ou OFF do EDO SETUP, que o aparelho não informa e o programa mostra como "?".
- **Nos testes:** 3.448 mensagens comparadas com o visor emulado, 45 diferenças, quase todas de instante (a serial avisa antes de o visor mudar).
- **Ainda não testado com peça real:** pente ou SRAM com defeito, pente com paridade, adaptadores PS/2 e AST.

Licença CC BY-NC 4.0. Sem garantia.
