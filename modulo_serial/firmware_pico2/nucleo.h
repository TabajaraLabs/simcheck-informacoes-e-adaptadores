// Nucleo do modulo serial do SIMCHECK: UART SCC2691 + EEPROM 24C01A, sem nada do Pico.
// Tabajara Labs, 01/01/2027. Roda inteiro na RAM, no nucleo 1.
#pragma once
#include <stdint.h>
#include <stdbool.h>
#ifndef RAPIDO
#define RAPIDO static inline __attribute__((always_inline))
#endif
#define RX_N 256          // PC -> SIMCHECK
#define TX_N 4096         // SIMCHECK -> PC
typedef struct {
    volatile uint8_t rx[RX_N], tx[TX_N];
    volatile uint32_t rx_e, rx_s, tx_e, tx_s;   // entrada e saida das filas
    uint8_t mr[2]; uint32_t mr_i;               // MR1, MR2 e o ponteiro
    // linhas I2C do lado do SIMCHECK (o que a PEEL guardava)
    uint8_t scl, sdaq, oe;
    // 24C01A
    uint8_t m[128];
    uint8_t e_scl, e_sda, e_out, est, n, b, end, rw, r, nack;
    volatile uint32_t gravacoes;                // sobe a cada byte gravado
} nucleo_t;
extern nucleo_t N;
enum { I_PARADO, I_DISP, I_END, I_DADO, I_LE };

RAPIDO void ee_nivel(uint8_t scl, uint8_t sda) {
    if (N.e_scl && scl) {                                   // SDA mudou com SCL alto: START ou STOP
        if (N.e_sda && !sda) { N.est = I_DISP; N.n = 0; N.b = 0; N.e_out = 1; }
        else if (!N.e_sda && sda) { N.est = I_PARADO; N.e_out = 1; }
    } else if (!N.e_scl && scl) {                           // subida do SCL
        if (N.est == I_LE) { if (N.n == 8) { N.nack = sda; N.n = 9; } }
        else if (N.est != I_PARADO) {
            if (N.n < 8) { N.b = (uint8_t)(N.b << 1 | sda); N.n++; }
            else if (N.n == 8) N.n = 9;
        }
    } else if (N.e_scl && !scl) {                           // descida do SCL
        if (N.est == I_LE) {
            if (N.n == 9) {
                N.n = 0;
                if (N.nack) { N.est = I_PARADO; N.e_out = 1; }
                else { N.r = N.m[N.end]; N.end = (N.end + 1) & 127; N.e_out = N.r >> 7 & 1; }
            } else { N.n++; N.e_out = N.n < 8 ? N.r >> (7 - N.n) & 1 : 1; }
        } else if (N.est != I_PARADO) {
            if (N.n == 8) {
                if (N.est == I_DISP && (N.b >> 4) != 0xA) { N.est = I_PARADO; N.e_out = 1; }
                else N.e_out = 0;                           // ACK
            } else if (N.n == 9) {
                N.e_out = 1; N.n = 0;
                if (N.est == I_DISP) { N.rw = N.b & 1; N.est = N.rw ? I_LE : I_END; }
                else if (N.est == I_END) { N.end = N.b & 127; N.est = I_DADO; }
                else { N.m[N.end] = N.b; N.end = (N.end + 1) & 127; N.gravacoes++; }
                N.b = 0;
                if (N.est == I_LE) { N.r = N.m[N.end]; N.end = (N.end + 1) & 127; N.e_out = N.r >> 7 & 1; }
            }
        }
    }
    N.e_scl = scl; N.e_sda = sda;
}
RAPIDO uint8_t sda_linha(void) { return (uint8_t)(!(N.oe && !N.sdaq) && N.e_out); }   // coletor aberto dos dois lados

// Porta 1090h: escrever liga, ler desliga. -W e MA10 escolhem a linha.
RAPIDO void porta_1090(bool escrita, bool w, bool ma10) {
    if (!w) N.scl = escrita; else if (ma10) N.oe = escrita; else N.sdaq = escrita;
    ee_nivel(N.scl, sda_linha()); ee_nivel(N.scl, sda_linha());   // 2a vez: a propria EEPROM pode ter mudado o SDA
}
// Leitura da UART: valor primeiro (rapido), efeitos depois que o ciclo acabou
RAPIDO uint8_t uart_valor(uint32_t r) {
    switch (r) {
    case 0: return N.mr[N.mr_i];
    case 1: return (uint8_t)(0x0C | (N.rx_e != N.rx_s));          // SR: TxEMT, TxRDY, RxRDY
    case 3: return N.rx[N.rx_s & (RX_N - 1)];
    case 5: return (uint8_t)(sda_linha() << 6);                   // ISR: bit 6 = entrada MPI
    default: return 0xFF;
    }
}
RAPIDO void uart_lido(uint32_t r) {
    if (r == 0) N.mr_i = 1;
    else if (r == 3 && N.rx_e != N.rx_s) N.rx_s++;
}
RAPIDO void uart_escrito(uint32_t r, uint8_t v) {
    if (r == 0) { N.mr[N.mr_i] = v; N.mr_i = 1; }
    else if (r == 2) { uint32_t c = v >> 4 & 7; if (c == 1) N.mr_i = 0; else if (c == 2) N.rx_s = N.rx_e; }
    else if (r == 3 && N.tx_e - N.tx_s < TX_N) { N.tx[N.tx_e & (TX_N - 1)] = v; __sync_synchronize(); N.tx_e++; }
}
RAPIDO void nucleo_reset(void) { N.mr[0] = N.mr[1] = 0; N.mr_i = 0; N.scl = N.sdaq = 1; N.oe = 0; N.e_out = 1; N.est = I_PARADO; N.e_scl = N.e_sda = 1; }
