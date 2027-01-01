// SIMCHECK SERIAL - Pico 2. Faz o papel da PEEL, da SCC2691, do MAX232 e da 24C01A.
// Nucleo 1: barramento do SIMCHECK (nunca para). Nucleo 0: USB, LEDs e gravacao do setup.
#include <string.h>
#include "pico/stdlib.h"
#include "pico/multicore.h"
#include "pico/stdio_usb.h"
#include "hardware/flash.h"
#include "hardware/sync.h"
#include "hardware/structs/sio.h"
#include "nucleo.h"

// GP0-7 = PD0-7; GP8.. = PA0, PA1, MA2, MA3, MA4
#define P_END    8
#define M_DADO   0xFFu
#define M_MA10   (1u << 13)
#define M_W      (1u << 14)     // -W
#define M_REG4   (1u << 15)     // ativo em 0
#define M_RD     (1u << 16)     // -RD
#define M_WR     (1u << 17)     // -WR
#define M_RESET  (1u << 18)     // ativo em 1
#define P_LED_TX 19
#define P_LED_RX 20

nucleo_t N;
volatile uint32_t ciclos;       // acessos atendidos (diagnostico)

// O V20 nao espera: quando o -RD desce, o dado tem de estar quase pronto. Por isso os valores
// ficam calculados ANTES, em pronto[], e o caminho rapido so faz: ler pinos, tabela, saida, OE.
static uint8_t pronto[32];      // indice = MA4 MA3 MA2 PA1 PA0
RAPIDO void prepara(void) { for (uint32_t r = 0; r < 8; r++) pronto[r] = uart_valor(r); }

void __not_in_flash_func(barramento)(void) {
    io_ro_32 *const in = &sio_hw->gpio_in;
    uint32_t o = 0, p, a;       // o = o que esta nos bits 0-7 da saida (so este nucleo mexe neles)
    sio_hw->gpio_clr = M_DADO;
    for (;;) {
        prepara();
        for (;;) {              // parado: so olha se chegou byte do PC
            if (!((p = *in) & M_REG4)) break;
            uint32_t s = N.rx_s;
            if (!((p = *in) & M_REG4)) break;
            uint8_t sr = (uint8_t)(0x0C | (N.rx_e != s));
            if (!((p = *in) & M_REG4)) break;
            if (sr != pronto[1]) { pronto[3] = N.rx[s & (RX_N - 1)]; pronto[1] = sr; }
            if (!((p = *in) & M_REG4)) break;
            if ((p & (M_RESET | M_RD | M_WR)) == (M_RESET | M_RD | M_WR)) { nucleo_reset(); prepara(); }
        }
        for (;;) {              // selecionado
            a = (p >> P_END) & 0x1F;
            uint32_t v = pronto[a];
            sio_hw->gpio_togl = o ^ v; o = v;
            if (!(p & M_RD)) {
                if (!(p & M_WR)) goto fora;                         // os dois em 0: SIMCHECK desligado
                if (!(a & 0x18)) {
                    sio_hw->gpio_oe_set = M_DADO;
                    while (!((p = *in) & M_RD)) {                   // o endereco ainda estava mudando? corrige
                        uint32_t b = (p >> P_END) & 0x1F;
                        if (__builtin_expect(b != a && !(b & 0x18), 0)) { a = b; v = pronto[a]; sio_hw->gpio_togl = o ^ v; o = v; }
                    }
                    sio_hw->gpio_oe_clr = M_DADO;
                    uart_lido(a);
                } else {
                    if ((a & 0x18) == 0x10) porta_1090(false, p & M_W, p & M_MA10);
                    while (!(*in & M_RD)) tight_loop_contents();
                }
                ciclos++; break;
            }
            if (!(p & M_WR)) {                                      // escrita: vale o dado do fim do pulso
                uint32_t q = p;
                while (!((p = *in) & M_WR)) q = p;
                a = (q >> P_END) & 0x1F;
                if (!(a & 0x18)) uart_escrito(a, (uint8_t)q);
                else if ((a & 0x18) == 0x10) porta_1090(true, q & M_W, q & M_MA10);
                ciclos++; break;
            }
            if ((p = *in) & M_REG4) break;
        }
    fora:;
    }
}

// ---------------------------------------------------------------- setup na flash
#define F_POS (PICO_FLASH_SIZE_BYTES - FLASH_SECTOR_SIZE)
static const char MAGICA[8] = "SIMSER1";
static const uint8_t FABRICA[11] = {0xBF, 0x61, 0x01, 0x61, 0, 0, 0, 0x10, 0, 0, 0};   // setup de fabrica lido num aparelho
static void setup_le(void) {
    const uint8_t *f = (const uint8_t *)(XIP_BASE + F_POS);
    memset(N.m, 0, sizeof N.m);
    if (!memcmp(f, MAGICA, 8)) memcpy(N.m, f + 8, sizeof N.m); else memcpy(N.m, FABRICA, sizeof FABRICA);
}
static void setup_grava(void) {
    static uint8_t pg[FLASH_PAGE_SIZE];
    memset(pg, 0xFF, sizeof pg); memcpy(pg, MAGICA, 8); memcpy(pg + 8, N.m, sizeof N.m);
    uint32_t i = save_and_disable_interrupts();     // o nucleo 1 segue atendendo: tudo roda na RAM
    flash_range_erase(F_POS, FLASH_SECTOR_SIZE); flash_range_program(F_POS, pg, sizeof pg);
    restore_interrupts(i);
}

int main(void) {
    nucleo_reset();
    for (uint32_t i = 0; i <= 18; i++) { gpio_init(i); gpio_set_dir(i, GPIO_IN); gpio_disable_pulls(i); }
    setup_le();
    multicore_launch_core1(barramento);             // primeiro o barramento: o SIMCHECK procura o modulo ao ligar
    for (uint32_t i = P_LED_TX; i <= P_LED_RX; i++) { gpio_init(i); gpio_set_dir(i, GPIO_OUT); }
    gpio_init(PICO_DEFAULT_LED_PIN); gpio_set_dir(PICO_DEFAULT_LED_PIN, GPIO_OUT);
    stdio_init_all(); stdio_set_translate_crlf(&stdio_usb, false);
    uint32_t gv = 0; absolute_time_t t_gv = get_absolute_time(), t_tx = t_gv, t_rx = t_gv;
    for (;;) {
        absolute_time_t t = get_absolute_time();
        if (N.rx_e - N.rx_s < RX_N) {               // PC -> SIMCHECK
            int c = getchar_timeout_us(0);
            if (c >= 0) { N.rx[N.rx_e & (RX_N - 1)] = (uint8_t)c; __dmb(); N.rx_e++; t_rx = delayed_by_ms(t, 40); }
        }
        if (N.tx_s != N.tx_e) {                     // SIMCHECK -> PC
            if (stdio_usb_connected()) for (int k = 0; k < 64 && N.tx_s != N.tx_e; k++) { putchar_raw(N.tx[N.tx_s & (TX_N - 1)]); N.tx_s++; }
            else N.tx_s = N.tx_e;                   // ninguem ouvindo: joga fora, como uma serial sem cabo
            t_tx = delayed_by_ms(t, 40);
        }
        bool tx = absolute_time_diff_us(t, t_tx) > 0, rx = absolute_time_diff_us(t, t_rx) > 0;
        gpio_put(P_LED_TX, tx); gpio_put(PICO_DEFAULT_LED_PIN, tx);
        gpio_put(P_LED_RX, !rx);                    // verde aceso em repouso e apaga ao receber, como no original
        if (N.gravacoes != gv) { gv = N.gravacoes; t_gv = delayed_by_ms(t, 500); }
        else if (gv && absolute_time_diff_us(t, t_gv) < 0) {
            static uint32_t salvo; if (salvo != gv) { salvo = gv; setup_grava(); }
        }
    }
}
