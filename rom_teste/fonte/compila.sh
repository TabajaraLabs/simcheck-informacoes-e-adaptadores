#!/bin/bash
# Precisa de GNU as/ld (binutils com suporte a i386) e Python 3. Uso: bash compila.sh "ROM ORIGINAL.BIN" saida.bin
set -e; T=$(mktemp -d); D="$(cd "$(dirname "$0")" && pwd)"
as --32 -o $T/t.o "$D"/simteste_v1.01.s
ld -m elf_i386 -Ttext=0x6D66 --oformat=binary -o $T/t.bin $T/t.o
python3 "$D/monta.py" "$1" "$2" $T/t.bin
