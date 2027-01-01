# SIMCHECK 2.54 - ROM Tabajara T1.02: monitor pela serial e telas que a ROM original nao manda ao PC
# Entra na area livre, logo depois dos testes de bancada (simteste). Montado com GNU as/ld; ver monta_t.py
#
# '{L' -> '*' fase "T1.02" CR      (a ROM original responde so '*' fase: e assim que o PC sabe qual ROM e)
# '{M' -> '*M' e entra no monitor  (so em standby; fora dele devolve a fase)
# Quadro do monitor, 9 bytes: comando, desloc(2), seg(2), n(2), extra, soma (os 9 somam 0)
#  I  identifica:  'I' texto CR
#  R  le n bytes de seg:desloc:      'R' dados soma(2)
#  W  grava n bytes em seg:desloc:   'W', o PC manda dados e soma(2), resposta 'K' ou 'E'
#  i  le a porta desloc:             'i' valor
#  o  escreve n (byte) na porta:     'o'
#  C  chama seg:desloc com AX=n, BL=extra, CX DX SI DI BP de REGS: 'C' ... 'c' AX(2)
#     F000 = rotina da ROM (DS=CS, ES=0, volta com RET); outro segmento = codigo na RAM (DS=ES=0, volta com RETF)
#  B  velocidade: n = CSR, extra = ACR:  'B'; o PC troca, manda 55h e recebe AAh. Sem o 55h em 1 s, volta a 9600
#  X  sai para o standby: 'X'
#  quadro ruim: '?'
.intel_syntax noprefix
.code16
.arch i186
.equ SER_TX,0x00CC
.equ SER_STR,0x0117
.equ SER_RX,0x026B            # AH=FF: nada chegou; ZF=0: erro de linha
.equ SETUP_RX,0x015D
.equ SETUP_TX,0x01BC
.equ PC_POS,0x03AB            # 'a' CL e liga o espelho do LCD na serial
.equ PC_FIM,0x03F5
.equ LCD_LIMPA,0xBD4F
.equ LCD_HOME,0xBD6A
.equ LCD_DADO,0xBC7E
.equ LCD_IMPR,0xBDE9
.equ LCD_IMPR_PC,0xBDDF
.equ HEXA,0xBE8C
.equ NUM,0xA500
.equ ATRASO,0xBFB5
.equ PARTIDA,0x8172           # standby (normal ou do testador de SRAM)
.equ FASE,0x60E
.equ BUF,0x7C0                # quadro recebido
.equ REGS,0x7CA               # CX DX SI DI BP
.equ PTR,0x7D4                # alvo do comando C
.equ POSLCD,0x3F0             # SS:3F0 = 0000:07F0, posicao do cursor do LCD
.globl novo_cmd,imp_aqui,dado_aqui,hex_aqui,num_aqui,limpa1,hook_cmd,hook_dado
.text
versao: .ascii "T1.02"
        .byte 13,0
t_mon:  .asciz "TABAJARA MONITOR   ESC = EXIT"

# ------------------------------------------------------------ comando depois do '{' (chamado de 012Fh, na interrupcao)
novo_cmd:
    mov cx,0x0c00             # a letra pode ainda estar chegando: espera uns 40 ms
1:  call SER_RX
    jnz 3f
    cmp ah,0xff
    jne 4f
    loop 1b
3:  ret
4:  cmp al,'L'
    je c_l
    cmp al,'S'
    jne 5f
    jmp SETUP_RX
5:  cmp al,'R'
    jne 6f
    jmp SETUP_TX
6:  cmp al,'M'
    jne 3b
    mov al,byte ptr es:[FASE]
    or al,al
    jz monitor
    jmp SER_TX
c_l:
    mov al,'*'
    call SER_TX
    mov al,byte ptr es:[FASE]
    call SER_TX
    mov dx,offset versao
    jmp SER_STR

# ------------------------------------------------------------ monitor
monitor:
    cli
    cld
    xor ax,ax
    mov es,ax
    mov sp,0x100
    push cs
    pop ds
    mov byte ptr es:[0x63c],1     # a interrupcao deixa a serial em paz
    mov byte ptr es:[0x52f],al    # sem relogio na tela
    mov byte ptr es:[0x641],al    # sem espelho
    mov word ptr es:[0x532],0x6d4e # teclas: um RET da propria ROM
    call LCD_LIMPA
    mov dx,offset t_mon
    call LCD_IMPR
    cli
    mov al,'*'
    call SER_TX
    mov al,'M'
    call SER_TX
laco:
    cli
    cld
    xor ax,ax
    mov ds,ax
    mov es,ax
    mov sp,0x100
    mov di,BUF
    mov cx,9
    xor bx,bx
    call rx_sempre
    jmp 2f
1:  call rx
2:  jc lixo
    stosb
    add bl,al
    loop 1b
    or bl,bl
    jnz lixo
    les di,[BUF+1]
    mov cx,[BUF+5]
    mov al,[BUF]
    cmp al,'R'
    je m_r
    cmp al,'W'
    je m_w
    cmp al,'i'
    je m_i
    cmp al,'o'
    je m_o
    cmp al,'C'
    je m_c
    cmp al,'B'
    jne 3f
    jmp m_b
3:  cmp al,'X'
    jne 4f
    jmp m_x
4:  cmp al,'I'
    jne lixo
    call SER_TX
    push cs
    pop ds
    mov dx,offset versao
    call SER_STR
    jmp laco
lixo:                         # espera a linha calar e avisa
    mov cx,0x2000
1:  call rx_ja
    jnz lixo
    loop 1b
    mov al,'?'
    call SER_TX
    jmp laco

m_r:
    call SER_TX
    xor bx,bx
    jcxz 2f
1:  mov al,byte ptr es:[di]
    inc di
    call SER_TX
    xor ah,ah
    add bx,ax
    loop 1b
2:  mov al,bl
    call SER_TX
    mov al,bh
    call SER_TX
    jmp laco
m_w:
    call SER_TX
    xor bx,bx
    jcxz 2f
1:  call rx
    jc lixo
    stosb
    xor ah,ah
    add bx,ax
    loop 1b
2:  call rx
    jc lixo
    mov cl,al
    call rx
    jc lixo
    mov ch,al
    mov al,'K'
    cmp cx,bx
    je fim1
    mov al,'E'
fim1:
    call SER_TX
    jmp laco
m_i:
    call SER_TX
    mov dx,di
    in al,dx
    jmp fim1
m_o:
    mov dx,di
    mov al,cl
    out dx,al
    mov al,'o'
    jmp fim1
m_c:
    call SER_TX
    mov [PTR],di
    mov [PTR+2],es
    mov ax,es
    mov cx,[REGS]
    mov dx,[REGS+2]
    mov si,[REGS+4]
    mov di,[REGS+6]
    mov bp,[REGS+8]
    mov bl,[BUF+7]
    xor bh,bh
    push bx
    xor bx,bx
    mov es,bx
    pop bx
    cmp ax,0xf000
    mov ax,[BUF+5]
    je 1f
    .byte 0xff,0x1e           # call far [PTR]
    .word PTR
    jmp 2f
1:  push offset 2f
    push word ptr [PTR]
    push cs
    pop ds
    ret
2:  cli
    push ax
    mov al,'c'
    call SER_TX
    pop ax
    call SER_TX
    mov al,ah
    jmp fim1
m_b:
    call SER_TX
    call tx_fim
    mov ch,[BUF+7]
    call muda
    call rx
    jc 1f
    cmp al,0x55
    jne 1f
    mov al,0xaa
    jmp fim1
1:  call padrao
    jmp laco
m_x:
    call SER_TX
sair:
    call tx_fim
    call padrao
    xor ax,ax
    mov es,ax
    push cs
    pop ds
    mov byte ptr es:[0x63c],al
    inc ax
    mov byte ptr es:[0x531],al
    mov sp,0x100
    jmp PARTIDA

padrao:
    mov cx,0x0abb             # ACR 0Ah, CSR BBh: 9600, como no boot
muda:                         # CH = ACR, CL = CSR; reinicia o receptor
    mov dx,0x484
    mov al,ch
    out dx,al
    mov dx,0x181
    mov al,cl
    out dx,al
    mov dx,0x282
    mov al,0x20
    out dx,al
    jmp 1f
1:  jmp 2f
2:  mov al,0x45
    out dx,al
    ret
tx_fim:                       # ate o ultimo bit sair (com limite)
    push cx
    mov dx,0x181
    mov cx,0x4000
1:  in al,dx
    test al,8
    loopz 1b
    pop cx
    ret
rx_ja:                        # ZF=0 se chegou (e joga fora) um byte
    mov dx,0x181
    in al,dx
    test al,1
    jz 1f
    call rx_le
    or dl,1
1:  ret
rx_sempre:                    # espera um byte; ESC no aparelho (256 leituras seguidas) sai do monitor
    xor ah,ah
1:  mov dx,0x181
    in al,dx
    test al,1
    jnz rx_le
    in al,0xa2
    and al,0xf0
    cmp al,0x70
    jne rx_sempre
    inc ah
    jnz 1b
    jmp sair
rx:                           # espera um byte por cerca de 1 s; CF=1 se nao veio ou veio com erro
    push cx
    push bx
    mov bl,5
    xor cx,cx
    mov dx,0x181
1:  in al,dx
    test al,1
    jnz 2f
    loop 1b
    dec bl
    jnz 1b
    pop bx
    pop cx
    stc
    ret
2:  pop bx
    pop cx
rx_le:                        # AL = estado da UART
    test al,0xf0
    mov dx,0x383
    in al,dx
    jnz 1f
    clc
    ret
1:  mov dx,0x282
    mov al,0x45               # limpa o erro
    out dx,al
    stc
    ret

# ------------------------------------------------------------ telas que a ROM original nao mandava ao PC
imp_aqui:                     # DS:DX = texto, na posicao atual do cursor
    push ax
    push cx
    call abre
    call LCD_IMPR
fecha:
    call PC_FIM
    pop es
    pop cx
    pop ax
    ret
dado_aqui:                    # BH = caractere
    push ax
    push cx
    call abre
    call LCD_DADO
    jmp fecha
hex_aqui:                     # AX em hexadecimal
    push ax
    push cx
    call abre
    call HEXA
    jmp fecha
num_aqui:                     # numero na posicao CL
    push ax
    push cx
    push es
    push ax
    xor ax,ax
    mov es,ax
    pop ax
    call PC_POS
    call NUM
    jmp fecha
abre:                         # empilha ES por baixo do endereco de volta e manda 'a' + posicao
    pop cx
    push es
    push cx
    push ax
    xor ax,ax
    mov es,ax
    pop ax
    mov cl,byte ptr ss:[POSLCD]
    jmp PC_POS
limpa1:                       # apaga a linha 1, como BD72h, e avisa o PC
    push dx
    call LCD_HOME
    mov dx,0x4644
    call imp_aqui
    pop dx
    jmp LCD_HOME
hook_cmd:                     # LCD_Comando (BCCCh): guarda a posicao do cursor
    cli
    out 0xa1,al
    cmp al,1
    jne 1f
    mov al,0x80
1:  test al,0x80
    jz 2f
    mov byte ptr ss:[POSLCD],al
2:  jmp 0xbccf
hook_dado:                    # LCD_Dado (BC7Eh)
    push ax
    push cx
    push es
    inc byte ptr ss:[POSLCD]
    jmp 0xbc81
