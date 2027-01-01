# SIMCHECK Link v1.02 (01/01/2027)

*[English version](README_simcheck_link_en_v1.02.md)*

Programa de PC para o **SIMCHECK / SIMCHECK PLUS** clássico com o módulo de interface serial. **Não serve para o SIMCHECK II.** Tabajara Labs, www.tabalabs.com.br.

## Como usar

1. Encaixe o módulo serial com o SIMCHECK **desligado** e ligue o aparelho. Ele só procura o módulo ao ligar.
2. Dê dois cliques em `SIMCHECK_Link.bat`. Precisa do Python 3; o pyserial ele instala sozinho.
3. Escolha a porta e clique em **Conectar**. Feche antes qualquer programa que use a porta.

Sem o aparelho, **Demonstração** toca a gravação de um teste real com oito 4164.

**Idioma:** o programa abre em português se o Windows estiver em português, e em inglês nos outros casos. Para trocar, use a caixa no canto inferior direito.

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
- **Não aperte ESC durante o bipe de erro:** o aparelho só diz qual chip falhou depois do bipe.
- **Ler ou gravar o setup** manda um ESC antes: serve para acertar o ritmo com o aparelho. Por isso só funciona em espera (standby).
- **"SERIAL ERROR CHANNEL CLOSED" no aparelho:** ele fechou a serial por ruído ou cabo mexido. Desligue e ligue.
- `gera_exe.bat` cria um `.exe` para PC sem Python. O da v1.01 foi gerado e abriu no Windows do autor.

## Testes feitos

- **No aparelho:** a v1.01 foi usada pelo autor num SIMCHECK real, com Bank Adapter e chips de 64K, inclusive com um chip em falta ou com defeito, que o programa apontou pelo número.
- **No emulador:** a tela foi comparada com o LCD da ROM 2.54: 3.448 mensagens, 48 diferenças, quase todas de instante (a serial avisa antes de o LCD mudar).
- **Setup:** a leitura foi conferida no aparelho. A gravação só foi conferida num aparelho simulado: **salve o seu setup em arquivo antes de gravar**.
- A v1.02 muda o idioma e os avisos; a comunicação é a mesma da v1.01.

Licença CC BY-NC 4.0. Sem garantia.
