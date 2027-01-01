# SIMCHECK Link v1.01 (01/01/2027)

Programa de PC para o **SIMCHECK / SIMCHECK PLUS** clássico com o módulo de interface serial. **Não serve para o SIMCHECK II.** Tabajara Labs, www.tabalabs.com.br.

## Como usar

1. Encaixe o módulo serial com o SIMCHECK **desligado** e ligue o aparelho. Ele só procura o módulo ao ligar.
2. Dê dois cliques em `SIMCHECK_Link.bat`. Precisa do Python 3; o pyserial ele instala sozinho.
3. Escolha a porta e clique em **Conectar**. Feche antes a ponte ou outro programa que use a porta.

Sem o aparelho, **Demonstração** toca a gravação de um teste real com oito 4164.

## O que tem

| Aba | Para quê |
|---|---|
| Painel | tela do aparelho, teclas ESC, F1, F2 e F3 (na tela ou no teclado), mapa dos chips, tensão, velocidade e etapas |
| Registro | cada teste vira uma ficha; aceita etiqueta e comentário, gera relatório para imprimir e planilha CSV |
| Setup | lê, salva em arquivo e grava o setup; escolhe as etapas a pular |
| Serial | mostra a conversa crua, grava e toca sessões |

O registro fica em `dados`, ao lado do programa.

## Bom saber

- **Uma tecla leva até 0,6 s para responder.** O aparelho lê a serial a cada 200 ms, e o programa espera 0,45 s entre teclas para não perder nenhuma.
- **"Sem sinal" durante o Page Mode é normal:** o aparelho para de transmitir por alguns segundos.
- **O chip 9 (paridade)** só aparece em módulos x9.
- **Ler ou gravar o setup** manda um ESC antes: serve para acertar o ritmo com o aparelho. Por isso só funciona em espera (standby).
- **"SERIAL ERROR CHANNEL CLOSED" no aparelho:** ele fechou a serial por ruído ou cabo mexido. Desligue e ligue.
- `gera_exe.bat` cria um `.exe` para PC sem Python.

## Testes feitos

- A tela foi comparada com o LCD da ROM 2.54 rodando em emulador: 3.448 mensagens, com 48 diferenças, quase todas de instante (a serial avisa antes de o LCD mudar).
- Leitura do setup: 25 de 25 num aparelho simulado que trava se o ritmo estiver errado, e 1 gravação conferida.
- As rotinas de tecla e de leitura do setup já funcionaram no aparelho real pela ponte. **Este programa ainda não foi ligado nele, e a gravação de setup nunca foi feita no aparelho real.**
