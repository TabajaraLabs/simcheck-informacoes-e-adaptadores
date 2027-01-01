# SIMTESTE - teste do conector de 32 pinos e do Bank Adapter para o SIMCHECK 2.54
# Entra no lugar da DEMO (tecla F3 no standby). Ocupa a area livre 6D66h-7FFFh da ROM original
# e usa as rotinas do proprio firmware para LCD, tensao, latches e som.
.intel_syntax noprefix
.code16
.arch i186
.equ LCD_LIMPA,0xBD4F
.equ LCD_POS,0xBD96
.equ LCD_DADO,0xBC7E
.equ LCD_IMPR,0xBDE9
.equ TENSAO,0xC66D
.equ VDD_LIGA,0xC24E          # zera o bit 3 da porta A0h
.equ VDD_DESL,0xC298
.equ VELOC,0xC8DD
.equ BIP,0xC84D
.equ ATRASO,0xBFB5            # AX ms (aprox.)
.equ STANDBY,0x817D
.equ PTECLA,0x532
.equ TICK,0x56C
.equ SH20,0x501
.equ SH40,0x502
.equ SHA0,0x504
.equ T_VCC,0
.equ T_GND,1
.equ T_ENT,2
.equ T_CAS,3
.equ T_RAS,4
.equ T_W,5
.equ T_A10,6
.equ T_A11,7
.equ T_AUX,8
.equ T_CASP,9
.equ T_END,10                 # A0-A9, numero no 4o byte
.equ T_DQ,11
.equ T_DP,12
# variaveis (0000:07C0-07EF, sem uso no firmware)
.equ tecla,0x7C0
.equ nivel,0x7C1              # 0 menu, 1 dentro de um teste
.equ modo,0x7C2
.equ passo,0x7C3
.equ acao,0x7C4               # 0 pisca, 1 fixo 0, 2 fixo 1
.equ aux,0x7C5
.equ p20,0x7C6
.equ p40,0x7C7
.equ cod,0x7C8
.equ mvaz,0x7C9               # bits que nunca devolveram 0 (vazio/sem resposta)
.equ mdad,0x7CA               # bits com erro de dado
.equ mend,0x7CB               # 8 bytes: bits com erro em cada linha A0-A7
.equ m256,0x7D3               # bits em que A8 seleciona celula diferente
.equ voltas,0x7D4             # word
.equ base,0x7D6               # word: alvos que "respondem" com a ponta solta
.equ achou,0x7D8              # word
.equ mbit9,0x7DA
.equ fase,0x7DB
.equ ruim,0x7DC
.equ mfix,0x7DD
.equ seg_a,0x7DE              # word: segmento do acesso ao pino
.equ off_a,0x7E0              # word
.equ dat_a,0x7E2
.equ nerro,0x7E4              # word

.globl _start
_start:
inicio:
    mov ax,cs
    mov ds,ax
    xor ax,ax
    mov es,ax
    mov byte ptr es:[modo],0
menu:                         # tambem e o destino do ESC dentro de um teste
    mov sp,0x100
    sti
    call repouso
    mov byte ptr es:[0x52f],0
    mov byte ptr es:[nivel],0
    mov word ptr es:[PTECLA],offset trata
menu_tela:
    mov byte ptr es:[tecla],0
    call LCD_LIMPA
    mov al,es:[modo]
    call indice
    mov dx,cs:[bx+tab_nome]
    call LCD_IMPR
    call linha2
    mov dx,offset t_menu
    call LCD_IMPR
menu_esp:
    call pega
    cmp al,1
    je menu_entra
    cmp al,2
    jne menu_esp
    inc byte ptr es:[modo]
    cmp byte ptr es:[modo],6
    jb menu_tela
    mov byte ptr es:[modo],0
    jmp menu_tela
menu_entra:
    call BIP
    mov word ptr es:[seg_a],0x8000
    mov word ptr es:[off_a],0
    mov byte ptr es:[nivel],1
    mov al,es:[modo]
    call indice
    jmp cs:[bx+tab_rot]

indice:
    xor ah,ah
    add ax,ax
    mov bx,ax
    ret

# tratador chamado pela interrupcao de 200 ms; AL = 1 F1, 2 F2, 3 F3, 4 ESC
trata:
    cmp al,4
    je trata_esc
    mov es:[tecla],al
    ret
trata_esc:
    cmp byte ptr es:[nivel],0
    jne menu
    mov sp,0x100
    sti
    call repouso
    jmp STANDBY

pega:                         # AL = tecla pendente (0 se nenhuma)
    xor al,al
    xchg al,es:[tecla]
    ret

repouso:                      # desliga o Vdd e devolve os latches ao estado normal
    call VDD_DESL
    mov byte ptr es:[p20],0x63
    mov byte ptr es:[p40],0
    call grava
    mov al,1
    jmp aux_poe

ligado:                       # 5,0 V, velocidade mais lenta
    mov al,2
    call TENSAO
    mov al,0x0f
    call VELOC
    call VDD_LIGA
    mov ax,300
    jmp ATRASO

grava:                        # p20/p40 -> latches e sombras
    push ax
    mov al,es:[p20]
    mov es:[SH20],al
    out 0x20,al
    mov al,es:[p40]
    mov es:[SH40],al
    out 0x40,al
    pop ax
    ret

aux_poe:                      # AL = nivel do pino 31
    push ax
    mov es:[aux],al
    mov ah,es:[SHA0]
    and ah,0xef
    test al,al
    jz 1f
    or ah,0x10
1:  mov al,ah
    mov es:[SHA0],al
    out 0xa0,al
    pop ax
    ret

linha2:
    push cx
    mov cl,0xc0
    call LCD_POS
    pop cx
    ret
linha1:
    push cx
    mov cl,0x80
    call LCD_POS
    pop cx
    ret
car:                          # AL -> LCD
    push bx
    mov bh,al
    call LCD_DADO
    pop bx
    ret
dec2:                         # AL (0-99) -> dois digitos
    aam
    push ax
    mov al,ah
    or al,0x30
    call car
    pop ax
    or al,0x30
    jmp car

# ------------------------------------------------------------------ 1. SAIDAS
m_saidas:
    call ligado
    mov byte ptr es:[passo],0
    mov byte ptr es:[acao],0
sai_novo:
    call sai_tela
sai_laco:
    call pega
    cmp al,1
    jne 1f
    inc byte ptr es:[passo]
    cmp byte ptr es:[passo],32
    jb sai_novo
    mov byte ptr es:[passo],0
    jmp sai_novo
1:  cmp al,2
    jne 2f
    dec byte ptr es:[passo]
    jns sai_novo
    mov byte ptr es:[passo],31
    jmp sai_novo
2:  cmp al,3
    jne 3f
    inc byte ptr es:[acao]
    cmp byte ptr es:[acao],3
    jb sai_novo
    mov byte ptr es:[acao],0
    jmp sai_novo
3:  # nivel desejado
    mov al,es:[acao]
    dec al
    jns 4f
    mov al,es:[TICK]          # pisca: troca a cada 0,4 s
    shr al,1
    and al,1
4:  mov ah,al
    mov al,es:[passo]
    call pino_reg
    mov al,ah
    call poe_pino
    mov cx,400
    call repete
    jmp sai_laco

sai_tela:
    call linha1
    mov dx,offset t_pino
    call LCD_IMPR
    mov al,es:[passo]
    inc al
    call dec2
    mov al,' '
    call car
    mov al,es:[passo]
    call pino_reg
    mov dx,cs:[bx]
    call LCD_IMPR
    call linha2
    mov al,cs:[bx+2]
    mov dx,offset t_fixvcc
    cmp al,T_VCC
    je 9f
    mov dx,offset t_fixgnd
    cmp al,T_GND
    je 9f
    mov dx,offset t_entr
    cmp al,T_ENT
    je 9f
    mov dx,offset t_pisca
    cmp byte ptr es:[acao],0
    je 9f
    mov dx,offset t_fix0
    cmp byte ptr es:[acao],1
    je 9f
    mov dx,offset t_fix1
9:  jmp LCD_IMPR

pino_reg:                     # AL = indice 0-31 -> BX = registro de 4 bytes
    push ax
    xor ah,ah
    shl ax,2
    add ax,offset tab_pinos
    mov bx,ax
    pop ax
    ret


# BX = registro do pino, AL = nivel. Todos os outros controles ficam em 1 (inativos) e
# enderecos/A10/A11 em 0. A0-A9 e DQ so existem durante os ciclos: quem gera e "repete".
poe_pino:
    push cx
    push ax
    mov byte ptr es:[p20],0x74       # -RAS=1 -CAS=1 -W=1 -CASP=1 forcados
    mov byte ptr es:[p40],0x02
    mov word ptr es:[seg_a],0x8000   # A8=A9=0
    mov word ptr es:[off_a],0
    mov byte ptr es:[dat_a],0xff
    mov byte ptr es:[fase],0         # 0 = ciclos de leitura, 1 = de escrita
    mov ah,1                         # nivel do AUX1
    mov ch,cs:[bx+2]
    mov cl,cs:[bx+3]
    cmp ch,T_CAS
    jne 1f
    test al,al
    jnz pp_fim
    or byte ptr es:[p40],0x01
    jmp pp_fim
1:  cmp ch,T_RAS
    jne 1f
    test al,al
    jnz pp_fim
    or byte ptr es:[p20],0x02
    jmp pp_fim
1:  cmp ch,T_W
    jne 1f
    test al,al
    jnz pp_fim
    and byte ptr es:[p40],0xfd
    jmp pp_fim
1:  cmp ch,T_A10
    jne 1f
    test al,al
    jz pp_fim
    or byte ptr es:[p40],0x30
    jmp pp_fim
1:  cmp ch,T_A11
    jne 1f
    test al,al
    jz pp_fim
    or byte ptr es:[p40],0xc0
    jmp pp_fim
1:  cmp ch,T_AUX
    jne 1f
    mov ah,al
    jmp pp_fim
1:  cmp ch,T_CASP
    jne 1f
    test al,al
    jnz pp_fim
    or byte ptr es:[p40],0x01        # como a tela "-CAS9=0" do firmware
    and byte ptr es:[p20],0xbf
    jmp pp_fim
1:  cmp ch,T_END
    jne 1f
    test al,al
    jz pp_fim
    cmp cl,8
    je pp_a8
    ja pp_a9
    mov ax,0x0101                    # linha n: bits n e n+8 (linha e coluna)
    shl ax,cl
    mov es:[off_a],ax
    mov ah,1
    jmp pp_fim
pp_a8:
    mov word ptr es:[seg_a],0xb000   # PA16 e PA17
    jmp pp_fim
pp_a9:
    mov word ptr es:[seg_a],0x4000   # PA19*=1 e PA18*=1
    or byte ptr es:[p20],0x08
    jmp pp_fim
1:  cmp ch,T_DQ
    je 2f
    cmp ch,T_DP
    jne pp_fim
    and byte ptr es:[p20],0xbf
2:  mov byte ptr es:[p20],0x63       # escrita normal
    cmp ch,T_DP
    jne 3f
    mov byte ptr es:[p20],0x23
3:  mov byte ptr es:[fase],1
    test al,al
    jnz pp_fim
    mov ch,1
    shl ch,cl
    not ch
    mov es:[dat_a],ch
pp_fim:
    call grava
    mov al,ah
    cmp al,es:[aux]
    je 1f
    call aux_poe
1:  pop ax
    pop cx
    ret

repete:                       # CX acessos ao DUT no endereco/dado escolhidos
    push ds
    push si
    push ax
    mov si,es:[off_a]
    mov al,es:[dat_a]
    mov ah,es:[fase]
    mov ds,es:[seg_a]
    test ah,ah
    jnz 2f
1:  mov al,[si]
    loop 1b
    jmp 3f
2:  mov [si],al
    loop 2b
3:  pop ax
    pop si
    pop ds
    ret

le_dq:                        # AL = DQ0-7, sem ativar -CAS (como a leitura de PD do firmware)
    push ds
    push si
    mov si,es:[off_a]
    mov ds,es:[seg_a]
    mov al,[si]
    mov al,[si]
    pop si
    pop ds
    ret

# ------------------------------------------------------------------ 2. ENTRADAS
m_entradas:
    call ligado
    mov byte ptr es:[passo],1        # nivel pedido para o AUX1
    call LCD_LIMPA
ent_laco:
    call pega
    cmp al,1
    jne 1f
    xor byte ptr es:[passo],1
1:  mov bx,offset reg_nada
    call poe_pino
    mov al,es:[passo]
    cmp al,es:[aux]
    je 2f
    call aux_poe
2:  mov cx,30
    call espera
    call le_dq
    mov ch,al
    and byte ptr es:[p20],0xbf       # caminho da paridade: chega em D0
    call grava
    call le_dq
    mov ah,al
    or byte ptr es:[p20],0x40
    call grava
    call linha1
    mov dx,offset t_dq
    call LCD_IMPR
    mov dl,ch
    mov cl,8
3:  mov al,'0'
    shr dl,1
    adc al,0
    call car
    dec cl
    jnz 3b
    mov dx,offset t_p
    call LCD_IMPR
    mov al,ah
    and al,1
    or al,'0'
    call car
    call linha2
    mov dx,offset t_aux
    call LCD_IMPR
    mov al,es:[passo]
    or al,'0'
    call car
    not ch                           # mostra a primeira linha em 0
    mov dx,offset t_todas1
    test ch,ch
    jz 9f
    mov dx,offset t_baixo
    call LCD_IMPR
    xor bx,bx
4:  shr ch,1
    jc 5f
    inc bx
    jmp 4b
5:  mov al,cs:[bx+tab_dqpino]
    call dec2
    mov dx,offset t_esp1
9:  call LCD_IMPR
    jmp ent_laco

espera:                       # CX curto
1:  loop 1b
    ret

# ------------------------------------------------------------------ 3. PONTA (identifica o sinal)
# Fio com resistor de 1k do pino 3 (DQ0) ate o ponto a descobrir.
m_ponta:
    call ligado
    call LCD_LIMPA
    mov dx,offset t_solte
    call LCD_IMPR
1:  call pega
    cmp al,1
    jne 1b
    mov word ptr es:[base],0
    call varre
    mov ax,es:[achou]
    mov es:[base],ax
    call BIP
    call LCD_LIMPA
    mov dx,offset t_ponta
    call LCD_IMPR
pon_laco:
    call varre
    mov ax,es:[base]
    not ax
    and ax,es:[achou]
    call linha2
    test ax,ax
    jz pon_nada
    mov cx,16
    xor bx,bx
2:  shr ax,1
    jc 3f
    inc bx
    loop 2b
3:  mov al,cs:[bx+tab_alvos]
    push ax
    mov dx,offset t_pp
    call LCD_IMPR
    pop ax
    push ax
    inc al
    call dec2
    mov al,' '
    call car
    pop ax
    call pino_reg
    mov dx,cs:[bx]
    call LCD_IMPR
    mov dx,offset t_esp3
    call LCD_IMPR
    jmp pon_laco
pon_nada:
    mov bx,offset reg_nada
    mov al,1
    call poe_pino
    call le_dq
    mov dx,offset t_ponta0
    test al,1
    jz 4f
    mov dx,offset t_ponta1
4:  call LCD_IMPR
    jmp pon_laco

# para cada alvo: DQ0 acompanha 1,0,1,0,1,0,1,0 ?
varre:
    mov word ptr es:[achou],0
    xor di,di
1:  mov al,cs:[di+tab_alvos]
    call pino_reg
    mov dl,4
2:  mov al,1
    call poe_pino
    mov cx,30
    call espera
    call le_dq
    test al,1
    jz 3f
    mov al,0
    call poe_pino
    mov cx,30
    call espera
    call le_dq
    test al,1
    jnz 3f
    dec dl
    jnz 2b
    mov ax,1
    mov cx,di
    shl ax,cl
    or es:[achou],ax
3:  inc di
    cmp di,16
    jb 1b
    ret

# ------------------------------------------------------------------ 4. IDENTIFICA adaptador
m_ident:                      # com 1,5 V, como faz o standby do firmware
    call LCD_LIMPA
    mov dx,offset t_ident
    call LCD_IMPR
id_laco:
    mov bx,offset reg_nada
    mov al,1
    call poe_pino
    call segue                # AL = linhas DQ que acompanham o pino 31
    call linha2
    mov bx,offset tab_id
1:  mov ah,cs:[bx]
    cmp ah,0
    je 2f
    cmp ah,al
    je 2f
    add bx,3
    jmp 1b
2:  mov dx,cs:[bx+1]
    call LCD_IMPR
    mov ax,150
    call ATRASO
    jmp id_laco

segue:                        # p20/p40 atuais; AL = mascara das DQ que seguem AUX1
    push cx
    mov cx,0x04ff
1:  push cx
    mov al,0
    call aux_poe
    mov cx,60
    call espera
    call le_dq
    mov ah,al
    mov al,1
    call aux_poe
    mov cx,60
    call espera
    call le_dq
    pop cx
    not ah
    and al,ah
    and cl,al
    dec ch
    jnz 1b
    mov al,cl
    pop cx
    ret

# ------------------------------------------------------------------ 5. RELES do Bank Adapter
m_reles:
    call ligado
    mov byte ptr es:[cod],0
rel_novo:
    call LCD_LIMPA
    mov al,es:[cod]
    call indice
    mov dx,cs:[bx+tab_cod]
    call LCD_IMPR
    call trava
rel_laco:
    call pega
    cmp al,1
    jne 1f
    mov al,es:[cod]           # 0 -> 1 -> 3 -> 0
    mov ah,1
    test al,al
    jz 2f
    mov ah,3
    cmp al,1
    je 2f
    mov ah,0
2:  mov es:[cod],ah
    call BIP
    jmp rel_novo
1:  call segue                # A10/A11 continuam com o codigo: o relogio regrava o mesmo valor
    and al,0x10
    mov ah,al
    call linha2
    mov dx,offset t_idlig
    test ah,ah
    jnz 3f
    mov dx,offset t_idsol
3:  call LCD_IMPR
    mov al,es:[cod]           # codigo 0 espera ID ligado; 1 e 3 esperam ID solto
    test al,al
    jz 4f
    mov al,0x10
4:  xor al,ah                 # 10h = certo
    mov dx,offset t_ok
    test al,0x10
    jnz 5f
    mov dx,offset t_falha
5:  call LCD_IMPR
    mov ax,100
    call ATRASO
    jmp rel_laco

trava:                        # poe [cod] em A11(bit 0)/A10(bit 1) e da um pulso no pino 31
    mov byte ptr es:[p20],0x74
    mov al,0x02
    test byte ptr es:[cod],1
    jz 1f
    or al,0xc0
1:  test byte ptr es:[cod],2
    jz 2f
    or al,0x30
2:  mov es:[p40],al
    call grava
    mov al,0
    call aux_poe
    mov cx,60
    call espera
    mov al,1
    call aux_poe
    mov ax,20                 # tempo de armar dos reles
    jmp ATRASO

# ------------------------------------------------------------------ 6. RAM no Bank Adapter
m_ram:
    call ligado
    mov byte ptr es:[cod],1
ram_novo:
    mov word ptr es:[voltas],0
    mov word ptr es:[nerro],0
    call trava
    call LCD_LIMPA
    mov dx,offset t_testando
    call LCD_IMPR
ram_laco:
    call pega
    cmp al,3
    jne 1f
    xor byte ptr es:[cod],2   # 16 <-> 18 pinos
    call BIP
    jmp ram_novo
1:  mov byte ptr es:[p40],0   # A10=A11=0, sem relogio: o adaptador mantem o codigo
    mov byte ptr es:[p20],0x23 # BIT9 (caminho da paridade)
    call grava
    call testa
    mov al,1
    call resume
    mov es:[mbit9],al
    push es:[mend]
    push es:[mend+2]
    push es:[mend+4]
    push es:[mend+6]
    mov byte ptr es:[p20],0x63
    call grava
    call testa
    mov al,0xff
    call resume
    mov cl,al                 # CL = BIT1-8 com erro
    pop ax                    # junta as linhas de endereco do BIT9
    call junta6
    pop ax
    call junta4
    pop ax
    call junta2
    pop ax
    call junta0
    inc word ptr es:[voltas]
    call ram_tela
    jmp ram_laco
junta6: mov bx,6
    jmp junta
junta4: mov bx,4
    jmp junta
junta2: mov bx,2
    jmp junta
junta0: xor bx,bx
junta:
    and ax,0x0101             # do BIT9 so vale D0
    cmp byte ptr es:[mbit9],2 # BIT9 vazio: ignora
    jne 1f
    ret
1:  or es:[bx+mend],ax
    ret

# AL = mascara valida. Devolve: com mascara 1 -> 0 bom, 1 erro, 2 vazio;
# com FFh -> CL/CH preparados em mdad/mvaz (AL = bits com erro). Limpa mend dos vazios.
resume:
    push bx
    mov ah,es:[mvaz]
    not ah
    and ah,al                 # AH = bits com chip que responde
    mov bx,7
    mov dl,es:[mdad]
1:  and es:[bx+mend],ah
    or dl,es:[bx+mend]
    dec bx
    jns 1b
    and dl,ah
    cmp al,1
    jne 3f
    mov al,2
    test ah,ah
    jz 4f
    mov al,dl
    and al,1
    jmp 4f
3:  mov al,dl
4:  pop bx
    ret

ram_tela:                     # CL = BIT1-8 com erro, mvaz = vazios
    call linha1
    mov ch,8
    mov dl,cl
    mov dh,es:[mvaz]
    mov byte ptr es:[ruim],0
1:  mov al,'-'
    shr dh,1
    jc 2f
    or byte ptr es:[ruim],0x80  # ha pelo menos um chip
    mov al,'+'
    test dl,1
    jz 2f
    or byte ptr es:[ruim],1
    mov al,'F'
2:  shr dl,1
    call car
    dec ch
    jnz 1b
    mov al,es:[mbit9]
    mov ah,'-'
    cmp al,2
    je 3f
    or byte ptr es:[ruim],0x80
    mov ah,'+'
    test al,al
    jz 3f
    or byte ptr es:[ruim],1
    mov ah,'F'
3:  mov al,ah
    call car
    mov dx,offset t_16p
    test byte ptr es:[cod],2
    jz 4f
    mov dx,offset t_18p
4:  call LCD_IMPR
    mov dx,offset t_64k
    mov al,es:[mvaz]
    not al
    and al,es:[m256]
    jz 5f
    mov dx,offset t_256k
5:  call LCD_IMPR
    call linha2
    test byte ptr es:[ruim],0x80
    jnz 6f
    mov dx,offset t_semchip
    jmp LCD_IMPR
6:  test byte ptr es:[ruim],1
    jnz 7f
    mov dx,offset t_ramok
    call LCD_IMPR
    mov ax,es:[voltas]
    jmp num4
7:  xor bx,bx                 # alguma linha de endereco?
8:  cmp byte ptr es:[bx+mend],0
    jne 9f
    inc bx
    cmp bx,8
    jb 8b
    mov dx,offset t_erdado
    jmp LCD_IMPR
9:  mov dx,offset t_erend
    call LCD_IMPR
    mov al,bl
    or al,'0'
    call car
    mov dx,offset t_erpino
    call LCD_IMPR
    mov al,cs:[bx+tab_apino]
    call dec2
    mov dx,offset t_fecha
    jmp LCD_IMPR

num4:                         # AX -> 4 digitos (mod 10000)
    xor dx,dx
    mov cx,100
    div cx
    push dx
    xor dx,dx
    div cx
    mov al,dl
    call dec2
    pop ax
    jmp dec2

# testa os 64K da janela 4000h com os latches atuais; preenche mvaz, mdad, mend, m256
testa:
    push ds
    push es
    cld
    mov ax,0x4000
    mov ds,ax
    mov byte ptr es:[mvaz],0xff
    mov byte ptr es:[mdad],0
    xor si,si
    mov cx,16                 # ciclos de aquecimento
1:  lodsb
    loop 1b
    mov bx,7
2:  mov byte ptr es:[bx+mend],0
    dec bx
    jns 2b
    # dado em alguns enderecos
    mov di,offset tab_ofs
3:  mov si,cs:[di]
    mov byte ptr [si],0
    mov al,[si]
    and es:[mvaz],al          # bit que devolve 0 alguma vez tem chip
    or es:[mdad],al
    mov byte ptr [si],0xff
    mov al,[si]
    not al
    or es:[mdad],al
    mov byte ptr [si],0x55
    mov al,[si]
    xor al,0x55
    or es:[mdad],al
    mov byte ptr [si],0xaa
    mov al,[si]
    xor al,0xaa
    or es:[mdad],al
    add di,2
    cmp di,offset tab_ofs+8
    jb 3b
    mov al,es:[mdad]
    mov es:[mfix],al          # presos: fora do diagnostico de endereco
    # linhas de endereco: escrever em 0 e em 1<<k; se 0 mudou, a linha k nao distingue
    xor cx,cx
4:  mov si,1
    shl si,cl
    mov bl,cl
    and bx,7
    mov byte ptr ds:[0],0
    mov byte ptr [si],0xff
    mov al,ds:[0]
    or es:[bx+mend],al
    mov byte ptr ds:[0],0xff
    mov byte ptr [si],0
    mov al,ds:[0]
    not al
    or es:[bx+mend],al
    inc cx
    cmp cx,16
    jb 4b
    # A8: 4000:0 contra 7000:0 (PA16 e PA17)
    mov byte ptr ds:[0],0
    mov ax,0x7000
    mov ds,ax
    mov byte ptr ds:[0],0xff
    mov ax,0x4000
    mov ds,ax
    mov al,ds:[0]
    not al
    mov es:[m256],al
    mov al,es:[mfix]
    not al
    and es:[m256],al
    mov bx,7
7:  and es:[bx+mend],al
    dec bx
    jns 7b
    # 64K completos com 0, FF, 55AA, AA55
    mov bp,offset tab_pad
5:  mov dx,cs:[bp]
    push es
    mov ax,ds
    mov es,ax
    xor di,di
    mov ax,dx
    mov cx,0x8000
    rep stosw
    pop es
    push es
    mov ax,ds
    mov es,ax
    xor di,di
    xor bx,bx
    mov cx,0x8000
    mov ax,dx
6:  repe scasw
    je 8f
    mov ax,es:[di-2]          # palavra diferente: junta os bits errados e continua
    xor ax,dx
    or bx,ax
    mov ax,dx
    jcxz 8f
    jmp 6b
8:  pop es
    or bl,bh
    or es:[mdad],bl
    add bp,2
    cmp bp,offset tab_pad+8
    jb 5b
    pop es
    pop ds
    ret

# ------------------------------------------------------------------ tabelas
tab_nome: .word t_m1,t_m2,t_m3,t_m4,t_m5,t_m6
tab_rot:  .word m_saidas,m_entradas,m_ponta,m_ident,m_reles,m_ram
tab_cod:  .word t_c0,t_c1,t_c0,t_c3
tab_ofs:  .word 0x0000,0x5555,0xaaaa,0xf000
tab_pad:  .word 0x0000,0xffff,0x55aa,0xaa55
tab_dqpino: .byte 3,6,10,13,16,20,23,25
tab_apino:  .byte 4,5,7,8,11,12,14,15
tab_alvos:  .byte 1,3,4,6,7,10,11,13,14,16,17,18,20,23,26,30   # indices (pino-1)
tab_id: .byte 0x10
    .word t_i16
    .byte 0x80
    .word t_i128
    .byte 0x40
    .word t_i64
    .byte 0x20
    .word t_i32
    .byte 0
    .word t_inada
.macro PINO nome,tipo,n=0
    .word \nome
    .byte \tipo,\n
.endm
tab_pinos:
    PINO n_vcc,T_VCC
    PINO n_cas,T_CAS
    PINO n_dq0,T_DQ,0
    PINO n_a0,T_END,0
    PINO n_a1,T_END,1
    PINO n_dq1,T_DQ,1
    PINO n_a2,T_END,2
    PINO n_a3,T_END,3
    PINO n_gnd,T_GND
    PINO n_dq2,T_DQ,2
    PINO n_a4,T_END,4
    PINO n_a5,T_END,5
    PINO n_dq3,T_DQ,3
    PINO n_a6,T_END,6
    PINO n_a7,T_END,7
    PINO n_dq4,T_DQ,4
    PINO n_a8,T_END,8
    PINO n_a9,T_END,9
    PINO n_a10,T_A10
    PINO n_dq5,T_DQ,5
    PINO n_w,T_W
    PINO n_gnd,T_GND
    PINO n_dq6,T_DQ,6
    PINO n_a11,T_A11
    PINO n_dq7,T_DQ,7
    PINO n_qp,T_ENT
    PINO n_ras,T_RAS
    PINO n_casp,T_CASP
    PINO n_dp,T_DP,0
    PINO n_vcc,T_VCC
    PINO n_aux,T_AUX
    PINO n_vcc2,T_VCC
reg_nada: PINO n_vcc,T_VCC

n_vcc: .asciz "VCC     "
n_vcc2:.asciz "VCC2    "
n_gnd: .asciz "GND     "
n_cas: .asciz "/CAS    "
n_ras: .asciz "/RAS    "
n_w:   .asciz "/W      "
n_casp:.asciz "/CASP   "
n_aux: .asciz "AUX1    "
n_qp:  .asciz "QP      "
n_dp:  .asciz "DP      "
n_a0:  .asciz "A0      "
n_a1:  .asciz "A1      "
n_a2:  .asciz "A2      "
n_a3:  .asciz "A3      "
n_a4:  .asciz "A4      "
n_a5:  .asciz "A5      "
n_a6:  .asciz "A6      "
n_a7:  .asciz "A7      "
n_a8:  .asciz "A8      "
n_a9:  .asciz "A9      "
n_a10: .asciz "A10     "
n_a11: .asciz "A11     "
n_dq0: .asciz "DQ0     "
n_dq1: .asciz "DQ1     "
n_dq2: .asciz "DQ2     "
n_dq3: .asciz "DQ3     "
n_dq4: .asciz "DQ4     "
n_dq5: .asciz "DQ5     "
n_dq6: .asciz "DQ6     "
n_dq7: .asciz "DQ7     "
t_m1: .asciz "1 SAIDAS        "
t_m2: .asciz "2 ENTRADAS DQ   "
t_m3: .asciz "3 PONTA DE PROVA"
t_m4: .asciz "4 IDENTIFICA    "
t_m5: .asciz "5 RELES BANK AD."
t_m6: .asciz "6 RAM NO BANK AD"
t_menu: .asciz "F1=ENTRA F2=PROX"
t_pino: .asciz "PINO "
t_pisca:.asciz "PISCANDO 0 / 1  "
t_fix0: .asciz "FIXO EM 0       "
t_fix1: .asciz "FIXO EM 1       "
t_fixvcc:.asciz "MEDIR: 5,0 V    "
t_fixgnd:.asciz "MEDIR: 0 V      "
t_entr: .asciz "ENTRADA: TESTE 2"
t_dq:   .asciz "DQ0-7"
t_p:    .asciz " P"
t_aux:  .asciz "P31="
t_todas1:.asciz " TODAS EM 1 "
t_baixo:.asciz " EM 0:P"
t_esp1: .asciz "  "
t_esp3: .asciz "    "
t_solte:.asciz "SOLTE A PONTA   E APERTE F1"
t_ponta:.asciz "PONTA 1K NO P3: "
t_pp:   .asciz "P"
t_ponta0:.asciz "GND / FIXO EM 0 "
t_ponta1:.asciz "SOLTA / VCC     "
t_ident:.asciz "ADAPTADOR:      "
t_i16:  .asciz "BANK ADAPTER    "
t_i128: .asciz "x1 (R EM DQ7)   "
t_i64:  .asciz "x4 (R EM DQ6)   "
t_i32:  .asciz "ZIP (R EM DQ5)  "
t_inada:.asciz "SEM RESISTOR ID "
t_c0:   .asciz "COD0 LED APAGADO"
t_c1:   .asciz "COD1 LED+16 PIN "
t_c3:   .asciz "COD3 LED+18 PIN "
t_idlig:.asciz "ID LIGADO "
t_idsol:.asciz "ID SOLTO  "
t_ok:   .asciz "  OK  "
t_falha:.asciz " FALHA"
t_testando:.asciz "TESTANDO...     F3=16/18 PINOS"
t_16p:  .asciz " 16"
t_18p:  .asciz " 18"
t_64k:  .asciz " 64K"
t_256k: .asciz "256K"
t_semchip:.asciz "NENHUM RESPONDE "
t_ramok:.asciz "BOM  VOLTA  "
t_erdado:.asciz "ERRO DE DADOS   "
t_erend:.asciz "LINHA A"
t_erpino:.asciz " (P"
t_fecha:.asciz ")   "
fim:
