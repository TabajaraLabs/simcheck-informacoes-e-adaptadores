import pickle,re,hashlib
r=open('rom.bin','rb').read()
ins,calls,jumps,orfas=pickle.load(open('dis.pkl','rb'))
T={int(l[:4],16):l[6:-2].strip() for l in open('textos.txt')}
N={}
def n(a,nome,c=''): N[a]=(nome,c)
for a,nome,c in [
(0x8000,'RESET_Inicio','portas, teste de RAM, vetores, LCD, autoteste'),(0x817D,'Voltar_Standby','destino do ESC; reinicia a pilha'),(0x81A6,'LacoStandby',''),(0x82EF,'Standby_Animacao','seta piscando'),
(0x8320,'Teste_BASIC','F1 no standby'),(0x8B30,'Teste_EXTENSIVE',''),(0x9478,'Teste_AutoLoop','fase 40h'),(0x98C1,'Teste_BitUnico',''),
(0xAB6C,'ISR_Unica','timer 200 ms: relogio, teclado e serial. Todos os 256 vetores apontam aqui'),
(0xAC0A,'Tecla_Standby','AL: 1=F1 2=F2 3=F3 4=ESC'),(0xAC48,'Tecla_h_AC48',''),(0xAC6F,'Tecla_DuranteBasico_ini',''),(0xAC8F,'Tecla_DuranteBasico','F2 = speed override'),(0xAE4F,'Tecla_Generica','F1 acelera, F2 retarda, ESC sai'),(0xAED2,'Tecla_PosErro','F2 = continuar em modo supervisor'),(0xB022,'Tecla_MenuF2','F1=Test Setup F2=Diagnostico F3=Test Flow'),
(0xB68A,'Menu_F2',''),(0xB6D5,'Codigo_Diag_1','espera F2'),(0xB6F8,'Codigo_Diag_2','espera F1'),(0xB722,'Codigo_Diag_3','espera F3'),(0xB759,'Tecla_MenuDiag','F1=Vol/Spd F2=Data path F3=Supervisor'),(0xB88E,'Tecla_Diag_B88E',''),(0xB8F7,'Tecla_Supervisor','F1=liga F2=desliga F3=alterna [683h]'),(0xB843,'Tecla_DataPath',''),
(0xE410,'Diag_PedeCodigo',''),(0xE0A0,'Diag_VoltVelocidade','varre 8 tensoes x 15 velocidades'),(0xE119,'Diag_DataPath',''),(0xE237,'Diag_Supervisor',''),(0xE2C1,'Diag_Sinais','forca -CAS/-RAS/-CAS9/-W'),(0xE311,'Diag_PA18_PA19',''),(0xE425,'Demo','F3 no standby'),(0xE666,'Demo_Tela',''),
(0x00CC,'Serial_Envia','AL -> SCC2691'),(0x00E3,'Serial_EnviaHex',''),(0x0117,'Serial_EnviaString',''),(0x012F,'Serial_ComandoChave','comandos {L {S {R  (ATENCAO: laco infinito se vier outro byte)'),(0x015D,'Serial_RecebeSetup','{S'),(0x01BC,'Serial_EnviaSetup','{R'),(0x01FB,'Serial_TeclaRemota',"'0'=ESC '1'=F1 '2'=F2 '3'=F3 '{'=comando"),(0x026B,'Serial_Recebe',''),
(0x029A,'PC_Msg_Fase','l'),(0x02E1,'PC_Msg_Erro','e'),(0x033C,'PC_Msg_Tipo','m'),(0x0397,'PC_Msg_LimpaTela','w'),(0x03AB,'PC_Msg_PosCursor','a'),(0x03C4,'PC_Msg_CGRAM','b'),(0x03E1,'PC_Msg_Texto','g'),(0x03F5,'PC_Msg_Fim','CR'),(0x0409,'PC_Msg_Evento','c'),
(0x051A,'I2C_Start',''),(0x0533,'I2C_EnviaByte',''),(0x054F,'I2C_RecebeByte',''),(0x057B,'I2C_Stop',''),(0x058D,'NVRAM_Carrega','assinatura BFh; 26 bytes para 0700h'),(0x0616,'NVRAM_GravaByte','AL=end. AH=dado'),(0x065C,'NVRAM_SalvaSetup',''),
(0x06BA,'I2C_SCL1',''),(0x06DE,'I2C_SCL0',''),(0x0706,'I2C_SDA1',''),(0x072A,'I2C_SDA0',''),(0x07A2,'I2C_LeSDA',''),
(0x09B8,'Menu_MostraSkip',''),(0x0CA2,'DUT_Liga_40h','bits 2-3 da porta 40h = 1'),(0x0CB7,'DUT_Desliga_40h','bits 2-3 da porta 40h = 0'),(0x1270,'Detecta_Porta40Bits','eco DFh/FDh no 8255 de expansao'),(0x359C,'Detecta_AdaptadorDIMM',''),
(0xBBAA,'DUT_Copia256K','4000h <-> 8000h'),(0xBC7E,'LCD_Dado','BH; espelha na serial'),(0xBCB7,'LCD_ComandoRapido',''),(0xBCCC,'LCD_Comando',''),(0xBCE3,'LCD_Inicializa',''),(0xBD29,'PortaB_Saida','8255 modo 88h'),(0xBD4F,'LCD_Limpa',''),(0xBD96,'LCD_PosCursor','CL = endereco DDRAM'),(0xBDBC,'LCD_CarregaCGRAM','BX = tabela de 64 bytes'),(0xBDDF,'LCD_ImprimeE_PC',''),(0xBDE9,'LCD_Imprime','DS:DX; DFh = texto cifrado'),
(0xBEF2,'Relogio_Zera',''),(0xBF0E,'Relogio_Conta','+0,2 s por interrupcao'),(0xBFB2,'Atraso_CX',''),(0xBFB5,'Atraso_AX',''),(0xBFC1,'Espera_Ticks','AL x 200 ms'),(0xBFD4,'Menu_Alterna2Telas','DX e CX'),
(0xC0A5,'Wait_Clk2',''),(0xC0BA,'Wait_Clk1',''),(0xC0CF,'Wait_Bit5_0',''),(0xC0E4,'Wait_Bit5_1',''),(0xC125,'CAS9_Inativo',''),(0xC14B,'CAS9_Ativo',''),(0xC174,'CAS_Inativo',''),(0xC195,'CAS_Ativo',''),(0xC1B6,'W_PeloHardware',''),(0xC1CB,'W_Ativo',''),(0xC1EC,'W_Inativo',''),(0xC222,'RAS_Ativo',''),(0xC0F9,'RAS_Normal',''),
(0xC24E,'Vdd_Bit3_Zera',''),(0xC298,'Vdd_Bit3_Liga',''),(0xC36E,'Sel_Ciclo_40h','CL -> bits 4-7 da porta 40h'),(0xC432,'Mostra_Velocidade',''),(0xC66D,'Define_Tensao','AL = codigo'),(0xC75D,'Mostra_Tensao',''),(0xC809,'Som_Tom','PIT canal 2, divisor AL'),(0xC81A,'Som_Erro',''),(0xC84D,'Som_Bip',''),(0xC863,'Som_BipAgudo',''),(0xC8DD,'Define_Velocidade','AL = indice -> porta 60h'),(0xC9AB,'Verifica_LimiteVelocidade',''),
(0xF101,'ChipHeat_Sub',''),(0xF38C,'Teste_VoltBounce',''),(0xFAA3,'Teste_PageMode',''),(0xF67C,'Teste_March_Pre',''),(0x908B,'Teste_March',''),(0x92BA,'Teste_RelRefresh',''),(0x9346,'Teste_RelSpikes',''),
(0xA6B3,'Tela_Tamanho_z',''),(0xA766,'Tela_Setup',''),(0x5941,'SRAM_Detecta',''),(0x5B40,'SRAM_Modo',''),(0x5ACB,'Tecla_SRAM',''),(0xFD8D,'Verifica_PAL_U9','CS:0000 deve ser 88h')]:
    n(a,nome,c)
V={0x501:'sombra_porta20',0x502:'sombra_porta40',0x503:'sombra_porta60',0x504:'sombra_portaA0',0x50f:'cod_tensao',0x516:'indice_velocidade',0x52f:'flag_mostra_tempo',0x531:'isr_livre',0x532:'ponteiro_tecla',0x56c:'tick_a',0x56e:'tick_b',0x570:'tick_espera',0x5ed:'tabela_velocidade',0x5ff:'modo_supervisor',0x60a:'tipo_interface',0x60e:'fase_teste',0x611:'codigo_erro',0x624:'modo_sram',0x63c:'serial_ausente',0x641:'espelha_serial',0x644:'porta40bits',0x684:'adaptador_dimm',0x68f:'tipo_modulo',0x700:'cfg_tamanho',0x701:'cfg_bits',0x702:'cfg_velocidade'}
for i,x in enumerate('BASIC VC PAGE VB MARCH RR RS CH FT LONG'.split()): V[0x70b+i]='skip_'+x
P={0:'PIT c0',1:'PIT c1',2:'PIT c2 (som)',3:'PIT controle',0x20:'latch de controle 1',0x40:'latch de controle 2',0x60:'latch de temporizacao',0xa0:'8255 A: tensao/alimentacao',0xa1:'8255 B: dados do LCD',0xa2:'8255 C: teclas(4-7)/controle LCD(0-2)',0xa3:'8255 controle (set/reset de bit)',0x888:'8255 expansao A',0x889:'8255 expansao B',0x88a:'8255 expansao C',0x88b:'8255 expansao controle',0x181:'SCC2691 status/CSR',0x282:'SCC2691 comando',0x383:'SCC2691 RHR/THR',0x484:'SCC2691 ACR',0x80:'SCC2691 MR1/MR2',0x1090:'linhas I2C (NVRAM)',0x189b:'I2C (modo handler)'}
def nome(a): return N[a][0] if a in N else f'sub_{a:04X}'
alvo=set(calls)|set(N)|set(orfas)
out=[]; rebuilt=bytearray(); p=0; dx=None
while p<0x10000:
    if p in ins and not (p in T and p>=0x3b00 and p<0x5700):
        s,m,o=ins[p]
        if p in alvo:
            out.append(f'\n; ---------------- {nome(p)}'+(f': {N[p][1]}' if p in N and N[p][1] else '')); out.append(f'{nome(p)}:'); dx=None
        elif p in jumps: out.append(f'L{p:04X}:')
        c=[]
        if o.startswith('0x') and (m=='call' or m.startswith('j') or m.startswith('loop')):
            t=int(o,16)&0xffff; o=nome(t) if (t in alvo) else f'L{t:04X}'
        mm=re.match(r'(dx|cx|bx), (0x[0-9a-f]+)$',o)
        if mm and m=='mov':
            v=int(mm[2],16)
            if mm[1]=='dx': dx=v
            if v in T: c.append('"'+T[v]+'"')
        for h in re.findall(r'\[(0x[0-9a-f]+)\]',o):
            if int(h,16) in V: c.append(V[int(h,16)])
        if m in('in','out'):
            q=o.split(', ')[0 if m=='out' else 1]
            port=dx if q=='dx' else int(q,0)
            if port in P: c.append(f'porta {port:X}h: {P[port]}')
        b=r[p:p+s]; rebuilt+=b
        line=f'{p:04X}  {b.hex().upper():<14} {m:<6} {o}'
        out.append(f'{line:<58}'+('; '+' | '.join(c) if c else '')); p+=s
    else:
        q=p+1
        if p in T:
            while q<0x10000 and q not in ins and q not in T and q-p<80: q+=1
        else:
            while q<0x10000 and q not in ins and q not in T and q-p<16: q+=1
        b=r[p:q]; rebuilt+=b
        if p in T: out.append(f'{p:04X}  .db {len(b)} bytes  ; texto: "{T[p]}"')
        elif all(x in(0,255) for x in b):
            while q<0x10000 and q not in ins and r[q]==b[0] and q not in T: rebuilt.append(r[q]); q+=1
            out.append(f'{p:04X}  .fill {q-p} bytes de {b[0]:02X}h')
        else:
            asc=''.join(chr(x) if 32<=x<127 else '.' for x in b)
            out.append(f'{p:04X}  .db {" ".join("%02X"%x for x in b):<47} ; |{asc}|')
        p=q
assert bytes(rebuilt)==r, 'listagem nao reconstroi a ROM'
head=f'''; SIMCHECK / SIMCHECK PLUS - firmware 2.54 (17/09/97) - desmontagem anotada v1.01
; EPROM 64 KB, md5 {hashlib.md5(r).hexdigest()}.  Endereco = deslocamento na EPROM = IP, com CS=F000h.
; CPU NEC V20 (instrucoes 8086/80186; nenhuma instrucao exclusiva NEC foi encontrada).
; Nomes e comentarios sao interpretacao da analise estatica; sub_XXXX = ainda sem nome.
; Onde o rastreio foi por heuristica pode haver dado mostrado como codigo.
'''
open('lst.asm','w').write(head+'\n'.join(out)+'\n')
print('ok, linhas',len(out),'rotinas',len(alvo),'nomeadas',len(N))
