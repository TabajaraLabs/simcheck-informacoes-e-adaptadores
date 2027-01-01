#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SIMCHECK Link v1.06 (01/01/2027) - Tabajara Labs - www.tabalabs.com.br
# Programa de PC para o SIMCHECK / SIMCHECK PLUS classico (INNOVENTIONS, firmware 2.54) com o
# modulo de interface serial: tela do aparelho no PC, teclas remotas, mapa dos chips, registro
# dos testes, relatorio e copia do setup. NAO e para o SIMCHECK II (ainda).
# Com a ROM original 2.54 tudo funciona como antes. Com a ROM Tabajara T1.xx e o testador de SRAM, a aba
# "Ler e gravar" le e grava NVRAM, EEPROM, FRAM e SRAM, acerta relogios e testa bateria e retencao.
# Protocolo levantado da ROM e conferido no aparelho; ver secao 12 do manual do firmware.
# Precisa de Python 3 para Windows e do pyserial (py -3 -m pip install pyserial).
# Em portugues ou ingles, conforme o idioma do sistema (da para trocar no rodape).
# Licenca CC BY-NC 4.0. Sem garantia.
import os,sys,struct,time,json,queue,threading,datetime,csv,html,webbrowser,re
VERSAO='1.07'
PASTA=os.path.dirname(os.path.abspath(sys.executable if getattr(sys,'frozen',False) else __file__))
# ------------------------------------------------------------------ protocolo
FASES={0:'STANDBY',0x10:'BASIC TEST',0x1f:'BASIC TEST (curto)',0x20:'EXTENSIVE TEST',0x21:'Voltage Cycling',0x22:'Page Mode',0x23:'Voltage Bounce',
 0x24:'March Up/Down',0x25:'Relative Refresh',0x26:'Relative Spikes',0x27:'Chip-Heat',0x28:'Final Test',0x30:'SINGLE BIT TEST',0x40:'AUTO-LOOP TEST',0x60:'DEMO',0x80:'SETUP',0xff:'DIAGNOSTIC'}
FASES_SRAM={0x20:'Retenção a 2,0 V',0x21:'Menor tensão',0x28:'Final Test'}
def nomefase(f,tipo=''): return FASES_SRAM.get(f) if tipo=='7' and f in FASES_SRAM else FASES.get(f)
# codigo da mensagem 'v' -> volts; cada modulo tem a sua tabela na ROM (C7B9h, C7E1h e 6B87h)
VOLTS={'6':(6.5,5.5,5.0,4.5,3.5,3.3,3.2,3.0),'7':(6.5,5.5,5.0,4.5,3.7,3.5,3.3,3.1,2.2,2.0)}
TIPOS={'0':'SIMM/SIP de 30 pinos','1':'SIMM PS/2','2':'SIMM AST','3':'SIMM x16','5':'Chips no adaptador','6':'40-BIT PORT','7':'RAM estática'}
ERROS={'1':'sem memória ou falha geral','2':'erro de ligação, curto ou endereço','3':'bit com defeito','4':'limite de velocidade','5':'Presence Detect não confere'}
# onde cada campo aparece no LCD: fase -> (tamanho, velocidade, tempo, mapa de bits, tensao)
_B=(0x40,0x4a,0,7,None); _R=(None,0x40,0x49,None,None)
CAMPOS={0x10:_B,0x1f:_B,0x20:_B,0x28:_B,0x21:(0x48,0x4a,0,7,0x40),0x22:(None,)*5,0x23:(None,0x40,0x49,None,0),0x24:_R,0x25:_R,0x26:_R,0x27:_R,
 0x30:(0,0x40,0x49,7,None),0x40:(0x49,0,8,None,None),0x60:_B,0xff:(None,0x40,None,None,0x47)}
_SRAM={0x10:(0x40,0x4a,0,7,None),0x20:(0x40,0x4a,0,7,None),0x28:(0x40,0x4a,0,7,None)}
_SB40=(0x40,0,0x4b,7,None)     # SINGLE BIT de modulo de 32 bits ou mais: um byte por vez
PULA=['BASIC','V.C.','PAGE','V.B.','MARCH','R.R.','R.S.','C.H.','F.T.']     # 70Bh a 713h
def capacidade(t):
    """'4Mx32' -> '16 MB' (32/33/36 bits = 4 bytes, 40 = 5, 16/18 = 2, 8/9 = 1)"""
    m=re.match(r'@?(?:PS2-)?(\d+)([KM])x(\d+)',t or '')
    if not m: return ''
    b=int(m[1])*(1 if m[2]=='K' else 1024)*max(1,int(m[3])//8); return ('%d MB'%(b//1024)) if b>=1024 and b%1024==0 else '%d KB'%b
_TMEIO=re.compile(rb't(?:\.\d|\d?\d:\d\d(?:[:.]\d+)*(?:\.\d)?)$')
class Decodificador:
    """Transforma os bytes do SIMCHECK (firmware 2.54) em estado + eventos."""
    def __init__(s,evento=lambda *a:None): s.ev=evento; s.buf=bytearray(); s.zera()
    def zera(s):
        s.lcd=[32]*32; s.fase=None; s.cgram=1; s.volts=None; s.tam=''; s.vel=''; s.tipo=''; s.tempo=''; s.bits={}; s.chipvel={}; s.rr=s.rs=s.loop=''; s.erro=''; s.soft=0; s.bitatual=None; s.titulo=False; s.setup=None; s.fl=None; s.item=0; s.menu=''; s.val=False; s.mod=None; s.info={}; s.t_tecla=0.0; s.deriva=0; s.espera=''; s.antes=''; s.errtam=None; s.tab=None; s.seta=False; s.zant=None; s.n_tecla=0; s.ptempo=None; s.b72={}; s.byte=None; s.velf={}; s.tens=[]; s.curto=False; s.vbyte={}
    # --- LCD
    def _esc(s,p,b):
        if (p&0x3f)>=16: return                               # fora do visor: so para o PC
        i=(p&0x40 and 16)+(p&0x3f)
        for c in b:
            if (p&0x3f)<16 or i>=16: 
                if i<32: s.lcd[i]=c
            i+=1
    def _limpa(s,a=0,b=32): s.lcd[a:b]=[32]*(b-a)
    def tela(s): return [''.join(chr(c) if 32<=c<127 else '#' for c in s.lcd[i:i+16]) for i in(0,16)]
    def _campo(s,n): return (_SRAM.get(s.fase,(None,)*5) if s.tipo=='7' else _SB40 if s.fase==0x30 and s.tipo in('1','2','3','6') else CAMPOS.get(s.fase,(None,)*5))[n]
    # --- entrada
    def alimenta(s,dados):
        for c in dados:
            if c!=13: s.buf.append(c); continue
            m=bytes(s.buf); s.buf.clear()
            if not m: continue
            if m[0]!=0x74:       # o relogio (interrupcao) pode cair no meio de outra mensagem
                k=_TMEIO.search(m,1)
                if k: s._msg(k[0]); s.buf+=m[:k.start()]; continue
            s._msg(m)
    def _msg(s,m):
        if m[:1]==b'a' and m[2:10]==b'EDO MODE' and len(m)>10: s._msg(m[:10]); m=m[10:]       # a ROM esquece o CR desta tela
        k=chr(m[0]); d=m[1:]; t=d.decode('latin1')
        era=s.fl
        if k!='t':
            if s.fl and time.time()-s.t_tecla<.8 and (k=='c' or (k=='w' and b'CUSTOMIZATION' in d)): return   # ainda em voo quando a tecla saiu
            s.fl=None
        if s.titulo and k in 'zsadvcqt' and t!='00' and not (s.fase==0x21 and k=='z'): s.titulo=False; s._limpa()
        if k=='l' and d: s._fase(d[0])
        elif k=='x' and d:
            if d[0]==0x40: s.deriva=2
            s.ev('fim_fase',d[0])
        elif k=='w': s._texto(d)
        elif k=='a' and d: s._pos(d[0]&0x7f,d[1:])
        elif k=='g':
            if s.tela()[0].startswith('ERROR:') and len(d)>7: s._limpa(0,16)
            s._esc(7,d)
            if s.fase==0x22 and d[:1]==b'X': pass
            else: s._mapa(d)
        elif k=='z':
            if s.fase!=0: s.tam=t.strip(); s.ev('tamanho',s.tam)
            p=0 if s.val else s._campo(0)
            if s.errtam is not None:
                if not s.errtam: s._pinta2('SIZE IS '+t.strip()+',','NOT')
                else: s._esc(0x44,d.strip()+b'!')
                s.errtam=s.errtam+1 if s.errtam<1 else None; p=None
            if p is not None: s._esc(p,d)
            if s.val and s.fase==0 and p==0:                # escolhendo o numero de bits, uma seta aponta para ele
                x=bool(re.search(r'x\d',t)); s.seta=s.seta or x and s.zant is False; s.zant=x
                if s.seta: s._esc(len(t.rstrip()),b' \x7f\xb0  '[:max(0,12-len(t.rstrip()))])
        elif k=='s':
            s.vel=t.strip(); p=s._campo(1)
            if s.deriva:
                if s.deriva==2: s._limpa(); s._esc(0,b'SPEED DRIFT:'); s._esc(0x46,b'~      ~F1')
                p=0x40 if s.deriva==1 else 0x47; s.deriva-=1
            if s.val and s.fase==0: p=0
            if p is not None: s._esc(p,d)
            if s.fase==0x30 and s.bitatual is not None and s.bits.get(s.bitatual)=='?': s.chipvel[s.bitatual]=s.vel
            if s.fase and s.fase!=0xff and s.vel and s.vel[0].isdigit():
                s.velf[s.fase]=s.vel
                if s.fase==0x30 and s.byte: s.vbyte[s.byte]=s.vel
            s.ev('velocidade',s.vel)
        elif k=='t':
            if t=='00': s.tempo=''; return
            if t[:1]=='.': s.tempo=s.tempo[:-1]+t[1:] if s.tempo else ''
            else: s.tempo=t
            p=s._campo(2) if s.ptempo is None else s.ptempo
            if p is not None and s.tempo:
                x=s.tempo[:16-(p&0xf)] if (p&0xf)<9 else s.tempo[-7:].rjust(7); s._esc(p,x.encode())
            s.ev('tempo',s.tempo)
        elif k=='v' and d:
            V=VOLTS.get(s.tipo,(6.5,5.5,5.0,4.5,4.5,4.0,3.8,3.6)); i=d[0]-0x30; s.volts=V[min(i,len(V)-1)] if 0<=i<16 else None
            p=s._campo(4)
            if p is not None and s.volts: s._esc(p,b'%.1fV'%s.volts)
            if s.volts and s.fase and s.fase!=0xff and s.volts not in s.tens: s.tens.append(s.volts)
            s.ev('tensao',s.volts)
        elif k=='d' and len(d)>1:
            g,n=d[0]-0x30,d[1]-0x30; p=s._campo(3)
            if p is not None: s._esc(p,bytes([g])*n+(b'-' if n==8 and s.tipo!='6' else b''))
            if s.tipo=='6': s.bits={}; s.mod=('ok' if g==7 else '.',n)       # no 40-BIT PORT a quantidade indica o tamanho, nao os chips
            else:
                for i in range(n): s.bits[i]='ok' if g==7 else '.'
            s.ev('bits')
        elif k=='q' and len(d)>1:
            i=d[0]-0x30; s.bitatual=i; s._esc(7+i,d[1:2]); s.bits[i]={63:'?',7:'ok',0x46:'F',0x2d:'-'}.get(d[1],'.')
            if s.byte: s.b72.setdefault(s.byte,{})[i]=s.bits[i]
            s.ev('bits')
        elif k=='u' and d:                                  # qual byte/banco esta na tela
            a=s.tela()[0]; s._esc(0x40 if s.fase in(0x30,0x22) else (0x43 if 'EDO' in a else 0x40) if s.tipo=='6' else 0x47,d); s._byte(t)
        elif k=='b': s.cgram=2 if t[:1]=='2' else 1
        elif k=='m':
            s.tipo=t[:1]; s.ev('tipo',TIPOS.get(s.tipo,'?'))
            if s.tipo=='7' and not s.fase: s._pinta2('STATIC RAM','TESTER IS ON...')        # saudacao do testador de SRAM
            if s.curto and s.fase==0x1f: s._esc(0x0f if s.tipo=='6' else 0x48,b'S')          # o visor mostra S no BASIC curto
        elif k=='r': s.rr=t[:1]; s.ev('refresh',s.rr)
        elif k=='k': s.rs=t[:1]; s.ev('spikes',s.rs)
        elif k=='y': s.loop=t; s.ev('contador',t)
        elif k=='f' and d: s.soft=d[0]; s.ev('soft',s.soft)
        elif k=='e': s.erro=t[:1]; s.ev('erro',s.erro)
        elif k=='c':
            if t[:1]=='1': s._limpa(16)
            elif t[:1]=='0' and s.fase==0: s._limpa(); s.val=False
            elif t[:1]=='0' and s.tipo=='6' and s.fase!=0x30: s._limpa(); s.val=True              # tela do PRD: o tamanho vem na linha 1
            elif t[:1]=='8' and era=='ps2' and s.n_tecla>1: s._tab(); s.fl='ps2'; s.val=True
            elif t[:1]=='8': s.seta=False; s.zant=None; g=bytes(s.lcd[:3]) if era=='ps2' and s.tab in(4,5,6) else b''; s._limpa(); s._esc(0,g); s._esc(12,b'F3=\x06'); s._esc(0x40,b'F1=OK       F2=\x05'); s.val=True   # ajuste de valor no setup
            elif t[:1]=='5': s._limpa()
        if k!='t': s.antes=k+(t[:1] if k=='c' else '')
        if s.fase and s.fase!=0xff and k in 'aw': s._info()
        if s.fase==0 and k=='a' and d[:1]==b'\x80' and re.match('PUT|INSERT|USE',t[1:]): s.espera=t[1:].strip()
        s.ev('tela')
    def _byte(s,t):
        m=re.match(r'B(\d)>Byte(\d)',t); n=re.match(r'D(\d\d)-',t)
        s.byte=(int(m[1]),int(m[2])) if m else (1,10+int(n[1])//9) if n else None      # 10.. = grupos de 9 bits do adaptador PS/2
        if s.byte is None: return
        if s.fase==0x30: s.b72[s.byte]={}; s.bits={}; s.chipvel={}
        elif 'F' in s.bits.values(): s.b72[s.byte]={i:v for i,v in s.bits.items()}
        s.ev('byte',s.byte)
    def _info(s):
        a,b=s.tela(); m=re.match(r'TYPE:(.*)',a); n=re.match(r'(\d) ?BANK ?(RAS\S*)',b); q=re.search(r'PRD:(\d{4})',a)
        if m and m[1].strip() and 'PRD' not in a: s.info['tipo']=m[1].strip()
        if n: s.info['bancos']=n[1]; s.info['ras']=n[2]
        if q: s.info['prd']=q[1]
        if s.tipo=='7':
            for e,c in((r'SRAM HAS (\d\d) PINS','pinos'),(r'LOWEST VCC:? ?(\d\.\dV)','vmin')):
                k=re.search(e,a+b)
                if k: s.info[c]=k[1]
            k=re.search(r'@2\.0V: *(OK|FAIL)',a+b)
            if k: s.info['ret']='ok' if k[1]=='OK' else 'nao'
            k=re.search(r'Taa= *(\d+)nS',a); q=re.search(r'Tace= *(\d+)nS',b)
            if k: s.info['taa']=k[1]
            if q: s.info['tace']=q[1]
            if a.startswith('LOWEST VCC WAS'):
                k=re.match(r'(\d\.\dV) *at *(\d+)nS',b)
                if k: s.info['vmin'],s.info['vmin_nS']=k[1],k[2]
            return
        if b.startswith('EDO MODE'): s.info['edo']=True
        k=re.search(r'TYPE IBM-(\w+)',b)
        if k: s.info['ibm']=k[1]
        if 'PARITY EMULATION' in b: s.info['emul']=True
        if a.startswith('CONFIGURATION:') and 'X4' in b: s.info['config']=b.strip()
        k=re.search(r'(\w+/\dK) REFRESH:',a)
        if k: s.info['refresh']=k[1]
    def _mapa(s,d):
        for i,c in enumerate(d[:9]):
            if c in(0x46,0x5f,7,0x2d): s.bits[i]={0x46:'F',0x5f:'.',7:'ok',0x2d:None}[c]
            if s.bits.get(i,1) is None: del s.bits[i]
        s.ev('bits')
    def _fase(s,f):
        ant=s.fase; s.fase=f; s.deriva=0
        if f==0x10 or f==0x1f: s.bits={}; s.chipvel={}; s.tam=s.vel=s.tempo=s.rr=s.rs=s.loop=s.erro=''; s.soft=0; s.bitatual=None; s.mod=None; s.info={}; s.val=False; s.b72={}; s.byte=None; s.velf={}; s.tens=[]; s.vbyte={}; s.curto=f==0x1f; s._limpa()
        elif f in(0x21,0x23,0x24,0x25,0x26,0x27,0x28): s._limpa()
        s.ev('fase',f,ant)
    def _texto(s,d):
        if d[:15] in(b'SINGLE BIT TEST',b' AUTO-LOOP TEST',b' VOLTAGE-CYCLIN'): s.titulo=True
        if d[:10]==b'SINGLE BIT': s.bits={}; s.b72={}; s.byte=None; s.vbyte={}; s.chipvel={}
        if s.fase==0x40 and d[:4]==b'Rel.': s._limpa()
        s.val=False; s.seta=False; s.zant=None; s.ptempo=None
        if s.fase==0xff and d[:4]==b'C.H.': s._limpa(); s.ptempo=6
        s._esc(0,d[:16].ljust(16) if not s.fase else d[:16])
        if len(d)>16: s._esc(0x40,d[16:32].ljust(16))
        elif s.fase==0xff and s.ptempo is None:             # DIAGNOSTIC: a linha 2 traz velocidade e tensao
            s._limpa(16); s._esc(0x40,s.vel.encode()); s.volts and s._esc(0x47,b'%.1fV'%s.volts)
        if d[:12]==b'AUTO SPD/SZ.':                         # o fim da linha nao e transmitido: AST ou a tabela PS/2
            s.tab=None if s.setup is None else {0x6e:7}.get(s.setup[5],s.setup[5]&7)
            s._esc(13,b'AST' if s.menu[:6]=='F1=AST' else b'[?]' if s.tab is None else b'['+b'0123456N'[s.tab:s.tab+1]+b']')
        if 'WRONG SIZE' in d.decode('latin1'): s.errtam=0
        elif s.errtam is not None: s.errtam=None
        s.menu=d.decode('latin1')
        if b'F3=CUSTOMIZATION' in d: s.fl='menu'
        elif d[:9]==b'EDO SETUP': s.fl='edo'; s._esc(0x4d,b'?')
        s.ev('texto',d.decode('latin1'))
    def _pos(s,p,d): s._esc(p,d); s.ev('texto',d.decode('latin1'))
    # --- telas que a ROM 2.54 mostra no visor mas NAO manda pela serial (TEST FLOW, EDO SETUP, tabela PS/2)
    def _pinta2(s,a,b): s._limpa(); s._esc(0,a.encode('latin1')[:16]); s._esc(0x40,b.encode('latin1')[:16])
    def _pula(s):
        i=s.item; v='?' if s.setup is None else 'Y' if s.setup[11+i] else 'N'
        s._pinta2(('SKIP '+PULA[i]).ljust(13)+'['+v+']','F1=OK  F2=CHANGE')
    def _tab(s):
        s._pinta2(('[?] TABLE' if s.tab is None else ('[0] STD_TAB','[1] TABLE_1','[2] TABLE_2','[3] 18_BITS','[4] 32_BITS','[5] 33_BITS','[6] SET_PRD','[N] NO_TAB')[s.tab]).ljust(12)+'F3=\x06','F1=OK       F2=\x05')
    def tecla(s,n):
        """Tecla mandada pelo PC: reconstroi a tela quando o aparelho nao a transmite. True = reconstruida."""
        f=s.fl; s.t_tecla=time.time(); s.n_tecla=n
        if n==0: return False
        if f is None:
            a,b=s.tela()
            if not(s.fase==0 and n==2 and a.startswith('AUTO SPD/SZ. [')): return False
            s.fl='ps2'; s._tab()
        elif f=='ps2':
            if n==1: return False
            if s.tab is not None: s.tab=(s.tab+(1 if n==3 else -1))%8
            s._tab()
        elif f=='menu':
            if n==1: s._pinta2('F1=NORMAL','F2=SHORT/PARTIAL'); s.fl='basic'
            elif n==2: s.item=0; s.fl='pula'; s._pula()
            else: s._pinta2('F3=RESERVED FOR','CUSTOMIZATION'); s.fl='fim'
        elif f=='basic':
            if n==3: return False
            s.setup and s.setup.__setitem__(10,n-1)
            s._pinta2(*(('RESET TO DEFAULT','TEST-FLOW!') if n==1 else ('SHORT BASIC ON','(PARTIAL TEST!!)'))); s.fl='fim'
        elif f=='pula':
            if n==1: s.item+=1
            elif n==2:
                if s.setup is not None: s.setup[11+s.item]^=1
            else: s.item=0
            if s.item>=9: s._pinta2('F1=REVIEW','F2=SAVE F3=RESET'); s.fl='grava'
            else: s._pula()
        elif f=='grava':
            if n==1: s.item=0; s.fl='pula'; s._pula()
            elif n==2: s._pinta2('NEW TEST-FLOW ON',''); s.fl='fim'
            else:
                if s.setup is not None: s.setup[10:21]=bytes(11)
                s._pinta2('RESET TO DEFAULT','TEST-FLOW!'); s.fl='fim'
        elif f=='edo':
            if n==3: return False
            s._esc(0x4d,b'ON ' if n==1 else b'OFF')
        else: return False
        s.ev('tela'); return True
# ------------------------------------------------------------------ do que o modulo e feito
# O SIMCHECK mede tamanho, largura, bancos e RAS, mas nao conta chips. Com a profundidade de cada
# banco so cabem uma ou duas organizacoes de DRAM que existiram de fato: dai sai o numero de chips.
EX={('64K',1):'4164',('256K',1):'41256',('1M',1):'511000',('4M',1):'514100',('16M',1):'5116100',
 ('16K',4):'4416',('64K',4):'4464',('256K',4):'514256',('1M',4):'514400',('4M',4):'5117400',('16M',4):'5164400',
 ('512K',8):'514800',('2M',8):'5117800',('8M',8):'5164800',('256K',16):'514260',('1M',16):'5118160',('4M',16):'5164160'}
ORG={'256K':(4,16),'512K':(8,),'1M':(4,16),'2M':(8,),'4M':(4,16),'8M':(8,),'16M':(4,)}
# pinos do pente de 72 vias, byte por byte, bit 0 a 7 (ROM 2.54, 5162h; manual, 7.15.2.3)
PINOS72=[(2,4,6,8,20,22,24,26),(49,51,53,55,57,61,63,65),(3,5,7,9,21,23,25,27),(50,52,54,56,58,60,62,64),(36,37,35,38,29,46,66,71)]
# pinos de dados dos encapsulamentos DIP: numero de pinos, {pino: sinal}
DIP={'4164':(16,{2:'D',14:'Q'}),'41256':(16,{2:'D',14:'Q'}),'511000':(18,{1:'D',17:'Q'}),'4416':(18,{2:'DQ1',3:'DQ2',15:'DQ3',17:'DQ4'}),'4464':(18,{2:'DQ1',3:'DQ2',15:'DQ3',17:'DQ4'}),
 '514256':(20,{1:'DQ1',2:'DQ2',18:'DQ3',19:'DQ4'}),'514400':(20,{1:'DQ1',2:'DQ2',18:'DQ3',19:'DQ4'})}
SRAM={('2K',8):('6116',24),('8K',8):('6264',28),('32K',8):('62256',28),('64K',8):('61512',32),('128K',8):('628128',32),('512K',8):('628512',32),('16K',1):('6167',20),('64K',1):('7187',22),('256K',1):('7C197',24),('1M',1):('7C107',28),
 ('4K',4):('6168',20),('16K',4):('7188',22),('64K',4):('7C194',24),('256K',4):('7C106',28)}
DIP_SRAM={24:(9,10,11,13,14,15,16,17),28:(11,12,13,15,16,17,18,19),32:(13,14,15,17,18,19,20,21)}      # D0 a D7 das SRAMs de 8 bits
def _prof(n): return '%dM'%(n//1024) if n>=1024 and n%1024==0 else '%dK'%n
def medida(t):
    """'4Mx32p' -> (4096, 32)"""
    m=re.match(r'@?(?:PS2-)?(\d+)([KM])x(\d+)',t or ''); return (int(m[1])*(1 if m[2]=='K' else 1024),int(m[3])) if m else None
def exemplo(prof,org,edo=False):
    x=EX.get((prof,org),''); return x[:-1]+'5' if edo and x and org>1 and prof not in('16K','64K','256K') or (edo and org==16 and x) else x
def prd(s,mb=None):
    """PRD4-1 ('1111') -> (tamanhos em MB, velocidade em nS, confere?)"""
    if not re.fullmatch('[01]{4}',s or ''): return None
    tam={'00':(4,),'10':(1,16),'01':(2,32),'11':(8,)}[s[2:]]; vel={'11':60,'10':70,'01':80,'00':100}[s[:2]]       # s = PRD4 PRD3 PRD2 PRD1
    return tam,vel,(mb in tam) if mb else None
def montagem(d,opc=0):
    """Desenho do que esta no soquete: dict(tipo, titulo, linhas=[(rotulo,[chip..])], opcoes, certeza) ou None."""
    me=medida(d.tam); i=d.info
    if d.tipo in('6','1') and d.fase!=0:
        L=me[1] if me else 32; B=int(i.get('bancos') or 1); dimm=any(x in i.get('tipo','') for x in('DIMM','JEIDA'))
        nb=4 if L<36 else 5 if L>=39 else 4; r=dict(tipo='72',dimm=dimm,bancos=B,opcoes=1,certeza='')
        sabe=me and me[1]>=32 and me[0]%B==0 and (i.get('bancos') or d.tipo=='1')
        pf=_prof(me[0]//B) if sabe else ''; ops=[]
        for o in ORG.get(pf,()):
            if L==32: ops.append((o,0))
            elif L in(33,36): ops+=[(o,1),(o,4)] if (pf,1) in EX and (pf,4) in EX else [(o,1)] if (pf,1) in EX else [(o,4)]
            elif L>=39 and o<16: ops.append((o,o))
        c=i.get('config','')
        if c.startswith('8 X4, 4'): ops=[(4,1)]
        elif c.startswith('9 X4'): ops=[(4,4)]
        if not ops:                                       # ainda nao da para saber: mostra os bytes
            r['linhas']=[((n+1) if B>1 else 0,[dict(nome='Byte %d'%(k+1),ex='',bits=[(n+1,k+1,b) for b in range(8)]) for k in range(nb)]+([dict(nome='Byte 5',ex='',bits=[(n+1,5,b) for b in range(4)])] if L==36 or L==33 else [])) for n in range(B)]; r['certeza']='bytes'; return r
        o,p=ops[opc%len(ops)]; r['opcoes']=len(ops); r['certeza']='aparelho' if c else 'deduzido'; r['linhas']=[]; e=i.get('edo')
        for n in range(B):
            b=[(n+1,k+1,x) for k in range(4) for x in range(8)]; K=[dict(nome=pf+'x%d'%o,ex=exemplo(pf,o,e),bits=b[q:q+o]) for q in range(0,32,o)]
            pb=[(n+1,5,x) for x in range(1 if L==33 else 4 if L==36 else 8)]
            if L>32 and p==1: K+=[dict(nome=pf+'x1',ex='' if i.get('emul') else exemplo(pf,1),bits=[x],par=1) for x in pb]
            elif L>32: K+=[dict(nome=pf+'x%d'%p,ex=exemplo(pf,p,e),bits=pb[q:q+p],par=1) for q in range(0,len(pb),p)]
            r['linhas'].append((n+1 if B>1 else 0,K))
        if B==1 and len(K)>9: r['linhas']=[(0,[x for x in K if not x.get('par')]),(0,[x for x in K if x.get('par')])]
        cont={}
        for _,K in r['linhas']:
            for x in K: cont[x['nome']]=cont.get(x['nome'],0)+1
        r['total']=sum(cont.values()); r['conta']=' + '.join('%d× %s'%(v,k) for k,v in cont.items()); return r
    n=max(len([1 for v in d.bits.values() if v!='-']),0) if not me else me[1]; pf=_prof(me[0]) if me else ''
    if d.tipo=='7' or 'STATIC' in d.espera and not d.fase:
        n=n or 8; x,np=SRAM.get((pf,n),('',28)); np=int(i.get('pinos') or np)
        return dict(tipo='chip',zip=False,sram=True,pinos=np,sig=dict(zip(DIP_SRAM.get(np,()),['D%d'%k for k in range(8)])) if n==8 else {},linhas=[(0,[dict(nome=pf and pf+'x%d'%n,ex=x,bits=list(range(n)))])],opcoes=1,certeza='medido' if me else '',total=1,conta='')
    if '1 CHIP' in d.espera or '1 ZIP' in d.espera or (me and me[1]<8 and d.tipo!='5' and 'PUT 1-9' not in d.espera):
        n=n or 1; x=exemplo(pf,n); return dict(tipo='chip',zip='ZIP' in d.espera,linhas=[(0,[dict(nome=pf and pf+'x%d'%n,ex=x,bits=list(range(n)))])],opcoes=1,certeza='medido' if me else '',total=1,conta='')
    if d.tipo=='5' or 'PUT 1-9' in d.espera:
        n=max(n,1) if me or d.bits else 9; return dict(tipo='chips',linhas=[(0,[dict(nome=pf and pf+'x1',ex=exemplo(pf,1),bits=[k],par=k==8) for k in range(n)])],opcoes=1,certeza='medido' if me or d.bits else '',total=n if me else 0,conta='')
    if 'INSERT MODULE' in d.espera or d.tipo=='0':
        n=n or 9; ops=[1]+([4] if n in(8,9) and (pf,4) in EX else []); o=ops[opc%len(ops)]
        if o==1: K=[dict(nome=pf and pf+'x1',ex=exemplo(pf,1),bits=[k],par=k==8) for k in range(n)]
        else: K=[dict(nome=pf+'x4',ex=exemplo(pf,4),bits=list(range(q,q+4))) for q in(0,4)]+([dict(nome=pf+'x1',ex=exemplo(pf,1),bits=[8],par=1)] if n==9 else [])
        return dict(tipo='30',linhas=[(0,K)],opcoes=len(ops),certeza='deduzido' if me else '',total=len(K),conta=' + '.join('%d× %s'%(sum(x['nome']==y for x in K),y) for y in dict.fromkeys(x['nome'] for x in K)) if me else '')
    return None
def estado(d,chip,b=None):
    """Situacao de um chip (ou de um bit dele): F, ?, ok, . ou None (sem dado)"""
    def um(x):
        if isinstance(x,tuple):
            n,k,i=x; v=d.b72.get((n,k),{}).get(i)
            if v is None and d.tipo=='1': g=(k-1) if k<5 else i; v=d.b72.get((1,10+g),{}).get(i if k<5 else 8)        # adaptador PS/2: grupos D00-08, D09-17...
            return v or ('ok' if d.mod and d.mod[0]=='ok' else '.' if d.mod else None)
        return d.bits.get(x)
    if b is not None: return um(b)
    v=[z for z in(um(x) for x in chip['bits']) if z!='-'] or [None]
    return next((z for z in('F','?') if z in v),None) or ('ok' if 'ok' in v and '.' not in v and None not in v else '.' if any(v) else None)
def pinos_ruins(d):
    """Pinos do pente de 72 vias com defeito"""
    return sorted({PINOS72[k-1][i] for (n,k),b in d.b72.items() if k<=5 for i,v in b.items() if v=='F'}|{(PINOS72[k-10][i] if i<8 else PINOS72[4][k-10]) for (n,k),b in d.b72.items() if k>=10 for i,v in b.items() if v=='F'})
# ------------------------------------------------------------------ idioma
def idioma_sistema():
    """'pt' se o sistema estiver em portugues; senao 'en'."""
    try:
        import ctypes; return 'pt' if ctypes.windll.kernel32.GetUserDefaultUILanguage()&0x3ff==0x16 else 'en'
    except Exception: pass
    for v in('LC_ALL','LC_MESSAGES','LANG'):
        x=os.environ.get(v)
        if x: return 'pt' if x.lower().startswith('pt') else 'en'
    return 'en'
IDIOMA='pt'
def T(s): return EN.get(s,s) if IDIOMA=='en' else s
EN={
 'SIMCHECK II (experimental)':'SIMCHECK II (experimental)','Experimental: feito a partir da ROM 1.55 e do programa original, sem nenhum SIMCHECK II para testar. Serial em 19200. Se você testar, salve os bytes recebidos e nos mande.':'Experimental: built from the 1.55 ROM and the original program, with no SIMCHECK II to test it on. Serial at 19200. If you try it, save the received bytes and send them to us.','Conectar o II':'Connect the II','Desconectar o II':'Disconnect the II','Iniciar (F1)':'Start (F1)','Pedir versão':'Ask version','Desconectado (usa a porta escolhida lá em cima)':'Disconnected (uses the port chosen above)','Visor do aparelho':'Unit display','Informações':'Information','Versão da ROM':'ROM version','Nº de série':'Serial number','Tensão':'Voltage','Frequência':'Frequency','Módulo (valor bruto)':'Module (raw value)','Estado (bruto)':'State (raw)','Relatório recebido':'Received report','Demonstração do II: valores inventados':'II demonstration: made-up values','Salvar relatório':'Save report','Salvar bytes recebidos':'Save received bytes','SIMCHECK II respondendo':'SIMCHECK II is answering',
'Aparelho reservado pela aba "Ler e gravar"':'Unit reserved by the "Read and write" tab',

'O aparelho está reservado pela aba "Ler e gravar". Libere-o lá primeiro.':'The unit is reserved by the "Read and write" tab. Release it there first.',
'o aparelho não está reservado':'the unit is not reserved',
'perdi o monitor. O aparelho voltou ao standby e pode ter testado (apagado) o chip.':'lost the monitor. The unit went back to standby and may have tested (erased) the chip.',
'aparelho liberado':'unit released',
'1 de 2: soquete VAZIO':'1 of 2: EMPTY socket',
'TIRE o chip do soquete antes de continuar.\n\nNa tela inicial o SIMCHECK testa o chip que estiver no soquete, e o teste APAGA o conteúdo.\n\nSoquete vazio? Então clique em OK.':'REMOVE the chip from the socket before going on.\n\nOn its start screen the SIMCHECK tests whatever chip is in the socket, and the test ERASES it.\n\nSocket empty? Then click OK.',
'2 de 2: ponha o chip':'2 of 2: insert the chip',
'O aparelho está reservado. Agora pode pôr o chip no soquete.\n\nClique em OK quando ele estiver encaixado.':'The unit is reserved. Now insert the chip.\n\nClick OK when it is in place.',
'Liberar o aparelho':'Release the unit',
'TIRE o chip do soquete antes de continuar: ao voltar à tela inicial o SIMCHECK testa o chip e APAGA o conteúdo.\n\nSoquete vazio? Então clique em OK.':'REMOVE the chip from the socket before going on: back on its start screen the SIMCHECK tests the chip and ERASES it.\n\nSocket empty? Then click OK.',
'Liberar o aparelho...':'Release the unit...',
'Aparelho reservado. Troque de chip à vontade entre as operações; libere só com o soquete vazio.':'Unit reserved. Swap chips freely between operations; release only with the socket empty.',
'Comece com o soquete VAZIO e o aparelho na tela inicial. O programa avisa quando pôr o chip. Não aperte ESC no aparelho com o chip no soquete.':'Start with an EMPTY socket and the unit on its start screen. The program says when to insert the chip. Do not press ESC on the unit with the chip in the socket.',
'Pronto. Agora TIRE o chip do soquete e espere (de preferência horas). Para conferir: clique em "Conferir retenção" e escolha o arquivo salvo; se o aparelho tiver sido liberado, só ponha o chip quando o programa pedir.':'Done. Now REMOVE the chip and wait (hours is best). To check: click "Check retention" and choose the saved file; if the unit was released, insert the chip only when the program asks.',

'Ler e gravar':'Read and write',
'CHIP NO SOQUETE DO TESTADOR DE SRAM':'CHIP IN THE SRAM TESTER SOCKET',
'Tensão: ':'Voltage: ',
'ROM do aparelho: ainda não verificada':'Unit ROM: not checked yet',
'ANDAMENTO':'PROGRESS',
'... (só os primeiros 32K na tela; o arquivo tem tudo)':'... (only the first 32K on screen; the file has everything)',
'%d bytes, %d pinos.':'%d bytes, %d pins.',
'O chip ocupa o soquete inteiro.':'The chip fills the whole socket.',
'Encoste o chip na base do soquete: o pino 1 dele vai no pino %d.':'Align the chip with the bottom of the socket: its pin 1 goes into pin %d.',
'Tem relógio interno.':'Has a built-in clock.',
'EEPROM: grava por páginas e não perde o conteúdo sem energia.':'EEPROM: page writes, keeps its contents without power.',
'Conecte ao aparelho primeiro.':'Connect to the unit first.',
'Teste em andamento':'Test running',
'Aperte ESC e espere o aparelho voltar à tela inicial antes de usar esta aba.':'Press ESC and wait for the unit to return to its start screen before using this tab.',
'Aguarde a operação anterior terminar.':'Wait for the previous operation to finish.',
'Imagem binária':'Binary image',
'Todos os arquivos':'All files',
'Arquivo':'File',
'O arquivo tem %d bytes e o chip tem %d.':'The file has %d bytes and the chip has %d.',
'IGUAL ao arquivo':'IDENTICAL to the file',
'%d bytes diferentes. O primeiro em %05X: no arquivo %02X, no chip %02X':'%d bytes differ. First at %05X: file %02X, chip %02X',
'Lidos %d bytes e salvos em %s':'Read %d bytes and saved to %s',
'Ler':'Read',
'Gravar':'Write',
'Conferir':'Verify',
'Gravar %s no chip?\n\nAntes, o conteúdo atual é lido e salvo numa cópia.':'Write %s to the chip?\n\nThe current contents are read and backed up first.',
'O arquivo é menor que o chip: só os primeiros %d bytes mudam.':'The file is smaller than the chip: only the first %d bytes change.',
'Cópia do conteúdo anterior: %s':'Backup of the previous contents: %s',
'Conteúdo original salvo em %s':'Original contents saved to %s',
'o padrão não entrou; o conteúdo original foi devolvido':'the pattern did not stick; the original contents were restored',
'Preparar retenção':'Prepare retention',
'Pronto. Agora TIRE o chip do soquete e espere (de preferência horas). Depois ponha de volta e clique em "Conferir retenção", escolhendo o arquivo salvo.':'Done. Now REMOVE the chip from the socket and wait (hours is best). Then put it back and click "Check retention", choosing the saved file.',
'o chip não tem o padrão de teste (foi preparado? é o chip certo?). Nada foi alterado.':'the chip does not hold the test pattern (was it prepared? right chip?). Nothing was changed.',
'devolvendo o conteúdo original':'restoring the original contents',
'ATENÇÃO: o conteúdo original não voltou inteiro. Guarde o arquivo.':'WARNING: the original contents did not fully restore. Keep the file.',
'Conferir retenção':'Check retention',
'Bateria OK: nenhum byte mudou.':'Battery OK: no byte changed.',
'FALHOU: %d bytes se perderam sem energia. Bateria fraca ou esgotada.':'FAILED: %d bytes lost without power. Battery weak or dead.',
'Bateria':'Battery',
'O chip informa: bateria boa.':'The chip reports: battery good.',
'O chip informa: bateria ESGOTADA.':'The chip reports: battery DEAD.',
'Bateria FRACA: o chip recusou a primeira escrita.':'Battery LOW: the chip refused the first write.',
'A primeira escrita foi aceita (não garante que a bateria esteja boa; confira com o teste de retenção).':'The first write was accepted (this does not prove the battery is good; check with the retention test).',
'Relógio do chip: ':'Chip clock: ',
'Relógio sem data válida: ':'Clock has no valid date: ',
' - PARADO':' - STOPPED',
'Ler relógio':'Read clock',
'Acertar relógio':'Set clock',
'Guardar na memória fixa (STORE)':'Save to nonvolatile memory (STORE)',
'STORE enviado.':'STORE sent.',
'Ler para arquivo...':'Read to file...',
'Gravar arquivo...':'Write file...',
'Conferir com arquivo...':'Verify against file...',
'Preparar retenção...':'Prepare retention...',
'Conferir retenção...':'Check retention...',
'STORE (nvSRAM)':'STORE (nvSRAM)',
'Interromper':'Stop',
'ROM do aparelho: Tabajara %s':'Unit ROM: Tabajara %s',
'ROM do aparelho: original. Esta aba precisa da ROM Tabajara; o resto do programa funciona normalmente.':'Unit ROM: original. This tab needs the Tabajara ROM; the rest of the program works as usual.',
'Deixe o aparelho na tela inicial. Ponha o chip com o soquete desligado (entre uma operação e outra ele sempre está).':'Leave the unit on its start screen. Insert chips while the socket is off (it always is between operations).',
'falando com o aparelho...':'talking to the unit...',
'o aparelho não entrou no monitor':'the unit did not enter the monitor',
'O testador de SRAM não foi reconhecido. Ele precisa estar encaixado antes de ligar o SIMCHECK.':'The SRAM tester was not detected. It must be plugged in before powering the SIMCHECK.',
'interrompido':'stopped',
'não consegui desligar o soquete: aperte ESC no aparelho antes de tirar o chip':'could not switch the socket off: press ESC on the unit before removing the chip',
'Esta função precisa da ROM Tabajara (T1.00 ou mais nova) no aparelho. Com a ROM original, o resto do programa funciona normalmente.':'This function needs the Tabajara ROM (T1.00 or newer) in the unit. With the original ROM the rest of the program works as usual.',
'NVRAM (SRAM com bateria)':'NVRAM (battery-backed SRAM)',
'Relógio + NVRAM':'Clock + NVRAM',
'EEPROM paralela':'Parallel EEPROM',
'FRAM e nvSRAM':'FRAM and nvSRAM',
'SRAM comum':'Plain SRAM',
'DS1216 com SRAM de 2K':'DS1216 with 2K SRAM',
'DS1216 com SRAM de 8K':'DS1216 with 8K SRAM',
'DS1216 com SRAM de 32K':'DS1216 with 32K SRAM',
'28C17 (2K, 28 pinos)':'28C17 (2K, 28 pins)',
'STK10C68 (8K, NE em 1)':'STK10C68 (8K, NE high)',
'gravação byte a byte':'byte-by-byte writing',
'página de %d bytes':'%d-byte pages',
'a EEPROM recusou a escrita: tirando a proteção por software':'the EEPROM refused the write: removing software protection',
'a EEPROM não aceita a escrita':'the EEPROM does not accept writes',
'conteúdo guardado; gravando o padrão':'contents saved; writing the pattern',
'o padrão não entrou: %d bytes errados, o 1º em %05X':'the pattern did not stick: %d bytes wrong, first at %05X',
'desligado por %g s':'off for %g s',
'ATENÇÃO: o conteúdo original não voltou inteiro (%d bytes)':'WARNING: original contents did not fully restore (%d bytes)',
'não consegui devolver o byte do teste (era %02X, ficou %02X)':'could not restore the test byte (was %02X, now %02X)',
'o monitor não respondeu ao comando %s (veio %r)':'the monitor did not answer command %s (got %r)',
'perdi o contato com o monitor':'lost contact with the monitor',
'leitura com erro em %04X:%04X':'read error at %04X:%04X',
'gravação com erro em %04X:%04X':'write error at %04X:%04X',
'sem resposta':'no answer',
'a rotina %04X:%04X não voltou (%r)':'routine %04X:%04X did not return (%r)',
'não consegui mudar para %d':'could not switch to %d',

'Retenção a 2,0 V':'2.0 V retention','Menor tensão':'Lowest voltage','Pinos':'Pins','segura':'holds','não segura':'does not hold','Acesso (Taa / Tace)':'Access (Taa / Tace)','a %s nS':'at %s nS','SRAM':'SRAM','As letras N e P (nibble ou page mode de cada chip) só aparecem no visor do aparelho.':'The N and P letters (nibble or page mode of each chip) only show on the unit LCD.',
'bit ':'bit ','bits ':'bits ','Capacidade':'Capacity','Organização':'Organization','sem paridade':'no parity','com paridade':'with parity','1 bit de paridade':'1 parity bit','paridade EMULADA por lógica':'parity EMULATED by logic','Bancos':'Banks','%d de %s x %d':'%d of %s x %d','Chips (deduzido)':'Chips (deduced)','ex.: ':'e.g. ','Equivale a':'Equivalent to','Tipo':'Type','Memória':'Memory','FPM (EDO não detectado)':'FPM (no EDO detected)','sem identificação':'no identification','não confere':'mismatch','quente':'hot','Por byte':'Per byte','Testado com':'Tested at','PENTE DE 72 PINOS':'72-PIN MODULE','PENTE DE 30 PINOS':'30-PIN MODULE','CHIPS NO ADAPTADOR':'CHIPS IN THE ADAPTER','O SIMCHECK não conta os chips: composição deduzida pelo tamanho.':'SIMCHECK does not count chips: layout deduced from the size.','Clique para ver a outra (%d de %d).':'Click to see another (%d of %d).','Composição informada pelo próprio SIMCHECK.':'Layout reported by SIMCHECK itself.','A estrutura (bancos e chips) aparece no fim do BASIC TEST.':'The structure (banks and chips) shows up at the end of BASIC TEST.','As informações aparecem durante o teste.':'Details show up during the test.','Pinos com defeito: ':'Bad pins: ','Banco %d':'Bank %d','1 chip':'1 chip','pinos do pente: ':'module pins: ','BASIC CURTO: só parte da memória foi testada':'SHORT BASIC: only part of the memory was tested','PASSOU (TESTE PARCIAL)':'PASSED (PARTIAL TEST)',
'o SIMCHECK não respondeu. Ele está ligado e com o cabo serial?':'SIMCHECK did not answer. Is it on, with the serial cable connected?',
'Tela reconstruída pelo programa: o SIMCHECK não a manda pela serial.':'Screen rebuilt by the program: SIMCHECK does not send it over serial.','[?] = leia o setup antes, na aba Setup.':'[?] = read the setup first, on the Setup tab.','O SIMCHECK não transmite as telas do TEST FLOW. Use as teclas do programa, não as do aparelho, para vê-las aqui.':'SIMCHECK does not transmit the TEST FLOW screens. Use the keys of this program, not those of the unit, to see them here.','%s banco':'%s bank','%s bancos':'%s banks','Módulo de 72 pinos no 40-BIT PORT':'72-pin module on the 40-BIT PORT',
 'Isto é a demonstração: as teclas só funcionam com o aparelho ligado.':'This is the demo: the keys only work with a real unit connected.',
'sem aparelho na demonstração':'there is no unit in the demo',
'o aparelho não aceitou (está no meio de um teste?)':'the unit refused (is a test running?)',
'resposta incompleta':'incomplete answer','a soma de verificação não confere':'checksum mismatch','faltou a confirmação final':'the final confirmation is missing',
'bit/chip ':'bit/chip ','bits/chips ':'bits/chips ','código ':'code ','gravei, mas a releitura veio diferente':'written, but it read back differently',
'eco errado no byte %d; nada foi gravado na memória do aparelho':'wrong echo at byte %d; nothing was written to the unit',
'Erro: %s':'Error: %s','chip não informado: o teste foi interrompido antes de o aparelho dizer qual':'chip not reported: the test was stopped before the unit told which one',
'sem memória ou falha geral':'no memory or major failure','erro de ligação, curto ou endereço':'wiring, short or address error','bit com defeito':'bad bit','limite de velocidade':'speed limit','Presence Detect não confere':'Presence Detect mismatch',
'SIMM/SIP de 30 pinos':'30-pin SIMM/SIP','SIMM PS/2':'PS/2 SIMM','SIMM AST':'AST SIMM','SIMM x16':'x16 SIMM','Chips no adaptador':'Chips in the adapter','RAM estática':'Static RAM','BASIC TEST (curto)':'BASIC TEST (short)',
'CHIPS / BITS':'CHIPS / BITS','ETAPAS':'TEST PHASES','ETAPAS PULADAS NO TESTE':'PHASES TO SKIP','SETUP DO APARELHO':'UNIT SETUP',
'Desconectado':'Disconnected','Demonstração':'Demo','Conectar':'Connect','Desconectar':'Disconnect','Parar':'Stop','Painel':'Panel','Registro':'Test log','Setup':'Setup','Serial':'Serial',
'volta ao início':'back to start','Aguardando':'Waiting','Início':'Start','Etiqueta':'Label','Tamanho':'Size','Veloc.':'Speed','Resultado':'Result','Detalhe':'Details','Tempo':'Time','Comentário':'Comment','Nº':'No.',
'demonstração':'demo','Planilha gravada.':'Spreadsheet saved.','Relatório aberto no navegador: Ctrl+P imprime ou salva em PDF.':'Report opened in your browser: Ctrl+P prints it or saves a PDF.',
'Editar...':'Edit...','Relatório para imprimir':'Printable report','Exportar planilha (CSV)...':'Export spreadsheet (CSV)...','Apagar':'Delete',
'Ainda não lido. Com o SIMCHECK em espera (standby), clique em "Ler do aparelho".':'Not read yet. With SIMCHECK in standby, click "Read from unit".',
'Lendo...':'Reading...','Gravar no aparelho':'Write to unit','Gravar no aparelho...':'Write to unit...','Ler do aparelho':'Read from unit','Salvar em arquivo...':'Save to file...','Abrir arquivo...':'Open file...','Carregar o padrão':'Load defaults',
'Gravar este setup na memória permanente do SIMCHECK?\n\nO setup atual será trocado. Se ainda não tem cópia dele, cancele, leia e salve em arquivo primeiro.':'Write this setup to the permanent memory of SIMCHECK?\n\nThe current setup will be replaced. If you have no copy of it, cancel, read it and save it to a file first.',
'Gravar sessão':'Record session','Parar e salvar gravação...':'Stop and save recording...','Tocar gravação...':'Play recording...','Esconder o relógio':'Hide the clock',
'Gravação de um teste real: ':'Recording of a real test: ','8 chips 4164 no Bank Adapter':'Eight 4164 chips on the Bank Adapter','Pente de 72 pinos, 16 MB EDO':'72-pin module, 16 MB EDO','SRAM 62256 no testador de SRAM':'62256 SRAM on the SRAM tester','Fim da demonstração':'End of the demo',
'Conecte primeiro, ou veja a demonstração.':'Connect first, or watch the demo.','TESTANDO...':'TESTING...','BASIC OK, continua...':'BASIC OK, going on...','PASSOU':'PASSED','DEFEITO: ':'FAULT: ',
'Fase':'Phase','Módulo':'Module','Velocidade':'Speed','Tensão de teste':'Test voltage','Voltas do loop':'Loop count','Soft errors':'Soft errors','desligada':'off','Voltas':'Loops','Etapas':'Phases',
'Teste nº %d':'Test no. %d','Não há testes no registro.':'The test log is empty.','Relatório SIMCHECK':'SIMCHECK report','Relatório de teste de memória':'Memory test report',
'Tamanho: ':'Size: ','Velocidade: ':'Speed: ','Opções de módulo ligadas: ':'Module options on: ','nenhuma':'none','automático':'automatic','automática':'automatic','forçada':'forced','limite':'limit','forçado (código %02Xh, %d bits)':'forced (code %02Xh, %d bits)','%s (índice %02Xh)':'%s (index %02Xh)',
'Conecte primeiro.':'Connect first.','O SIMCHECK está no meio de um teste. Aperte ESC antes.':'SIMCHECK is running a test. Press ESC first.','Lido do aparelho em ':'Read from the unit on ','Leia o setup ou abra um arquivo primeiro.':'Read the setup or open a file first.','Gravando e conferindo...':'Writing and checking...','Leia o setup primeiro.':'Read the setup first.','Setup salvo.':'Setup saved.',' (ainda não gravado no aparelho)':' (not written to the unit yet)',
'Gravado e conferido em ':'Written and checked on ','Este arquivo não é um setup do SIMCHECK.':'This file is not a SIMCHECK setup.','Aberto de ':'Opened from ',
'Padrão: tudo automático, nenhuma etapa pulada (ainda não gravado no aparelho)':'Defaults: everything automatic, no phase skipped (not written to the unit yet)',
'Os limites de soft errors, refresh e spikes não passam pela serial: eles só se ajustam no aparelho (F2, TEST SETUP, LIMITS).':'The soft error, refresh and spikes limits do not go through the serial link: set them on the unit (F2, TEST SETUP, LIMITS).',
'Escolha a porta serial.':'Choose the serial port.','%s aberta, esperando o SIMCHECK...':'%s open, waiting for SIMCHECK...','Porta: ':'Port: ','Porta ':'Port ',
'Etiqueta do próximo teste:':'Label for the next test:','(se terminar em número, ele avança sozinho)':'(a trailing number goes up by itself)','Nome no relatório: ':'Name on the report: ',
'BASIC OK, EXTENSIVE interrompido':'BASIC OK, EXTENSIVE stopped','%s voltas':'%s loops','Defeito':'Fault','Atenção':'Note','Etapas concluídas':'Completed phases','Voltas do AUTO-LOOP':'AUTO-LOOP count','Tempo de teste':'Test time',
'Apagar %d teste(s) do registro? Não dá para desfazer.':'Delete %d test(s) from the log? This cannot be undone.','Sem nada selecionado, relatório e planilha levam tudo.':'With nothing selected, report and spreadsheet include everything.',
'BASIC curto (teste parcial)':'Short BASIC (partial test)','Pular ':'Skip ',
'Falta o pyserial: rode  py -3 -m pip install pyserial':'pyserial is missing: run  py -3 -m pip install pyserial','Falta o pyserial':'pyserial is missing','Abra o Prompt de Comando e rode:\n\npy -3 -m pip install pyserial':'Open the Command Prompt and run:\n\npy -3 -m pip install pyserial',
'chip ':'chip ','chips ':'chips ','Não consegui gravar o registro: %s':'Could not save the test log: %s','Salvar':'Save','Planilha CSV':'CSV spreadsheet','o EXTENSIVE foi interrompido antes do fim':'EXTENSIVE was stopped before the end',
'Setup do SIMCHECK':'SIMCHECK setup','Gravação do SIMCHECK':'SIMCHECK recording','Gravação':'Recording','Não consegui abrir a porta.\nFeche a ponte ou outro programa que a esteja usando.\n\n':'Could not open the port.\nClose any other program that is using it.\n\n',
'SIMCHECK conectado em %s':'SIMCHECK connected on %s','Sem sinal há %d s (em algumas etapas do teste isso é normal)':'No signal for %d s (normal in some test phases)','Porta aberta, mas nada do SIMCHECK. O módulo serial precisa estar encaixado antes de ligar o aparelho.':'Port open, but nothing from SIMCHECK. The serial module must be attached before the unit is switched on.',
'A porta caiu: ':'The port went away: ','Não deu certo: ':'It did not work: ','DEFEITO':'FAULT','INTERROMPIDO':'STOPPED','Conjunto':'Set','Idioma: ':'Language: ','automático (%s)':'automatic (%s)',
'Trocar o idioma':'Change the language','Há um teste em andamento. Aperte ESC e troque o idioma depois.':'A test is running. Press ESC, then change the language.'}
# ------------------------------------------------------------------ ligacao serial
# ------------------------------------------------------------------ SIMCHECK II (EXPERIMENTAL)
# Protocolo levantado da ROM 1.55 e do programa original 2.10 (sim2e.exe). Nunca testado num aparelho.
PC_VER2=0xd1   # 209 = versao 2.09 do programa original, que o aparelho mostra na tela
class Sim2:
    """Separa o que chega do SIMCHECK II: mensagens '[x...' (tamanho conhecido) e o texto do relatorio."""
    FIXO={'a':1,'v':1,'x':1,'e':1,'f':2,'s':3,'u':4}
    def __init__(s,ev): s.ev=ev; s.buf=bytearray(); s.versao=None
    def alimenta(s,d):
        s.buf+=d
        while s.buf and s._um(): pass
    def _texto(s,b):
        t=bytes(0x3a if c==0x1c else 10 if c==0 else c for c in b if c not in(0x0d,0x1d,0x7e))
        if t: s.ev('texto',t.decode('cp437'))
    def _um(s):
        b=s.buf
        if b[0]!=0x5b:
            if len(b)>=3 and b[0]==b[1]>=0x80 and b[2]==13: s.versao=b[0]; del b[:3]; s.ev('versao',s.versao); return True   # resposta ao {V
            if b[0]>=0x80 and len(b)<3: return False
            i=b.find(b'[',1); n=len(b) if i<0 else i
            s._texto(b[:n]); del b[:n]; return True
        if len(b)<2: return False
        c=chr(b[1])
        if c in s.FIXO: n=2+s.FIXO[c]; p=b[2:n]
        elif c=='l':
            if len(b)<3: return False
            n=3+b[2]; p=b[3:n]
        elif c=='z':
            if len(b)<4: return False
            n=4+b[3]
            p=b[2:n]
        elif c=='n':                                   # numero de serie, com ou sem um byte a mais
            if len(b)<5: return False
            if b[4]==13: n=4
            elif len(b)<6: return False
            else: n=5
            p=b[2:n]
        else: s._texto(b[:1]); del b[:1]; return True   # '[' que faz parte do texto
        if len(b)<n: return False
        p=bytes(p); del b[:n]
        if b[:1]==b'\r': del b[:1]
        if c=='a': s.versao=p[0]; s.ev('versao',p[0])
        elif c=='v': s.ev('tensao',0.0 if p[0]==0 else round(p[0]*0.02+1.22,1))
        elif c=='x': s.ev('estado',p[0])
        elif c=='e': s.ev('codigo',p[0])
        elif c=='f': s.ev('freq',p[0]*256+p[1])
        elif c=='s': s.ev('vel',p[0],p[1]|p[2]<<8)
        elif c=='u': s.ev('modulo',p[0]|p[1]<<8,p[2]|p[3]<<8)
        elif c=='n': s.ev('serie',p[0]|p[1]<<8)
        elif c=='l': s.ev('linha',p.split(b'\0')[0].decode('cp437'))
        elif c=='z':
            t=p[2:].split(b'\0')[0].decode('cp437')
            if p[0] in(1,2): s.ev('lcd',p[0],t)
            else: s.ev('linha',t)
        return True
def demo2():
    """Bytes no formato que as rotinas da ROM 1.55 transmitem (valores inventados para a demonstracao)."""
    z=lambda l,t: b'[z'+bytes([l,len(t)+1])+t+b'\0\r'
    lg=lambda t: b'[l'+bytes([len(t)])+t+b'\r'
    return [b'\x9b\x9b\r',b'[n\xd9;\x02\r',b'[a\x9b\r',z(1,b'  SIMCHECK  II  '),z(2,b'  DEMONSTRACAO  '),b'[v\xbd\r',b'[s<\x10\x00\r',
            z(1,b'BASIC TEST      '),b'[x!\r',lg(b'DEMONSTRATION ONLY'),z(2,b'PASSED          '),b'[v\x00\r',b'FULL ERROR REPORT:\r\n',b'(demonstration)\r\n']
def aba_sim2(R,nb,vporta,cartao,F,mono,COR,DADOS):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    P=ttk.Frame(nb,padding=(0,10)); nb.add(P,text=T('SIMCHECK II (experimental)'))
    ttk.Label(P,foreground=COR['amar'],wraplength=1050,justify='left',text=T('Experimental: feito a partir da ROM 1.55 e do programa original, sem nenhum SIMCHECK II para testar. Serial em 19200. Se você testar, salve os bytes recebidos e nos mande.')).pack(anchor='w',pady=(0,8))
    barra=ttk.Frame(P); barra.pack(fill='x')
    E=dict(ser=None,q=queue.Queue(),cru=bytearray(),demo=False,viva=False)
    bcon=ttk.Button(barra,text=T('Conectar o II')); bcon.pack(side='left')
    bf1=ttk.Button(barra,text=T('Iniciar (F1)'),state='disabled'); bf1.pack(side='left',padx=6)
    bver=ttk.Button(barra,text=T('Pedir versão'),state='disabled'); bver.pack(side='left')
    bdm=ttk.Button(barra,text=T('Demonstração')); bdm.pack(side='left',padx=6)
    vst=tk.StringVar(value=T('Desconectado (usa a porta escolhida lá em cima)')); ttk.Label(barra,textvariable=vst,style='F.TLabel').pack(side='left',padx=10)
    meio=ttk.Frame(P); meio.pack(fill='x',pady=8)
    cl=cartao(meio,T('Visor do aparelho')); cl.pack(side='left',anchor='n')
    vl=[tk.StringVar(value=' '*16),tk.StringVar(value=' '*16)]
    for v in vl: tk.Label(cl,textvariable=v,font=(mono,20,'bold'),bg=COR['lcd'],fg=COR['ponto'],width=16,anchor='w',padx=10).pack()
    cd=cartao(meio,T('Informações')); cd.pack(side='left',fill='both',expand=True,padx=(10,0))
    g=ttk.Frame(cd,style='C.TFrame'); g.pack(anchor='w')
    val={}
    for i,(k,n) in enumerate((('versao','Versão da ROM'),('serie','Nº de série'),('tensao','Tensão'),('vel','Velocidade'),('freq','Frequência'),('modulo','Módulo (valor bruto)'),('estado','Estado (bruto)'))):
        ttk.Label(g,text=T(n),style='CF.TLabel').grid(row=i//4*2,column=i%4,sticky='w',padx=(0,28)); val[k]=tk.StringVar(value='-')
        ttk.Label(g,textvariable=val[k],style='CV.TLabel').grid(row=i//4*2+1,column=i%4,sticky='w',padx=(0,28),pady=(0,6))
    baixo=cartao(P,T('Relatório recebido')); baixo.pack(fill='both',expand=True)
    bs=ttk.Frame(baixo,style='C.TFrame'); bs.pack(side='bottom',fill='x',pady=(6,0))
    tx=tk.Text(baixo,height=8,bg='#171b20',fg=COR['texto'],font=(mono,10),relief='flat',state='disabled'); tx.pack(fill='both',expand=True)
    def poe(t):
        tx.configure(state='normal'); tx.insert('end',t); tx.see('end'); tx.configure(state='disabled')
    def ev(n,*a):
        if n=='lcd': vl[a[0]-1].set(a[1][:16])
        elif n=='texto': poe(a[0])
        elif n=='linha': poe(a[0]+'\n')
        elif n=='versao': val['versao'].set('%d.%02d'%(a[0]//100,a[0]%100))
        elif n=='serie': val['serie'].set(str(a[0]))
        elif n=='tensao': val['tensao'].set(T('desligada') if not a[0] else ('%.1f V'%a[0]).replace('.',',' if IDIOMA=='pt' else '.'))
        elif n=='vel': val['vel'].set('%d nS'%a[0])
        elif n=='freq': val['freq'].set('%d MHz'%a[0])
        elif n=='modulo': val['modulo'].set('%04X / %04X'%a)
        elif n=='estado': val['estado'].set('%02X'%a[0])
    dec=Sim2(ev)
    def zera():
        dec.buf.clear(); E['cru'].clear()
        for v in val.values(): v.set('-')
        for v in vl: v.set(' '*16)
        tx.configure(state='normal'); tx.delete('1.0','end'); tx.configure(state='disabled')
    def para():
        E['viva']=False; E['demo']=False
        if E['ser']:
            try: E['ser'].close()
            except Exception: pass
        E['ser']=None; bcon.configure(text=T('Conectar o II')); bdm.configure(text=T('Demonstração')); bf1.configure(state='disabled'); bver.configure(state='disabled'); vst.set(T('Desconectado (usa a porta escolhida lá em cima)'))
    def manda(b):
        try: E['ser'].write(b); E['ser'].flush()
        except Exception as e: para(); vst.set(T('A porta caiu: ')+str(e))
    def le_porta(ser,q):
        while E['viva'] and E['ser'] is ser:
            try: b=ser.read(ser.in_waiting or 1)
            except Exception as e:
                if E['viva'] and E['ser'] is ser: q.put(e)
                return
            if b: q.put(b)
    def conecta():
        if E['ser']: para(); return
        para(); p=vporta.get().split(' - ')[0]
        if not p: vst.set(T('Escolha a porta serial.')); return
        try:
            import serial; ser=serial.Serial(p,19200,stopbits=2,timeout=.05,write_timeout=2)
        except Exception as e: messagebox.showerror(T('Porta ')+p,T('Não consegui abrir a porta.\nFeche a ponte ou outro programa que a esteja usando.\n\n')+str(e)); return
        zera(); E['q']=q=queue.Queue(); E['ser']=ser; E['viva']=True; threading.Thread(target=le_porta,args=(ser,q),daemon=True).start()
        bcon.configure(text=T('Desconectar o II')); bf1.configure(state='normal'); bver.configure(state='normal'); vst.set(T('%s aberta, esperando o SIMCHECK...')%p)
        v=bytes([PC_VER2,PC_VER2])
        for atraso,b in ((100,b'{V'+v+b'\r'),(600,b'{N'+v+b'\r'),(1100,b'[r0\r')):
            R.after(atraso,lambda b=b,ser=ser: E['ser'] is ser and manda(b))
    def demonstra():
        if E['demo']: para(); return
        para(); zera(); E['demo']=True; bdm.configure(text=T('Parar')); vst.set(T('Demonstração do II: valores inventados'))
        E['q']=q=queue.Queue()
        for k,b in enumerate(demo2()): R.after(250*k,lambda b=b,q=q: E['demo'] and q.put(b))
    def f1():
        v=dec.versao
        manda(b'[r%x\r'%(0x400+PC_VER2) if v is None or v>=0x80 else b'[r1\r')
    bcon.configure(command=conecta); bdm.configure(command=demonstra); bf1.configure(command=f1); bver.configure(command=lambda: manda(b'[r0\r'))
    def salva_bytes():
        f=filedialog.asksaveasfilename(defaultextension='.bin',initialdir=DADOS,initialfile='simcheck2_recebido.bin')
        if f: open(f,'wb').write(bytes(E['cru']))
    def salva_rel():
        f=filedialog.asksaveasfilename(defaultextension='.txt',initialdir=DADOS,initialfile='simcheck2_relatorio.txt')
        if f: open(f,'w',encoding='utf-8').write(tx.get('1.0','end'))
    ttk.Button(bs,text=T('Salvar relatório'),command=salva_rel).pack(side='left'); ttk.Button(bs,text=T('Salvar bytes recebidos'),command=salva_bytes).pack(side='left',padx=6)
    def ciclo():
        for _ in range(200):
            try: b=E['q'].get_nowait()
            except queue.Empty: break
            if isinstance(b,Exception): para(); vst.set(T('A porta caiu: ')+str(b)); break
            if not E['cru'] and E['ser']: vst.set(T('SIMCHECK II respondendo'))
            E['cru']+=b; dec.alimenta(b)
        R.after(40,ciclo)
    ciclo()
    return dict(dec=dec,demo=demonstra,E=E,val=val,vl=vl,tx=tx,conecta=conecta,para=para,pagina=P)
PADRAO=bytes([0x61,1,0x61,0,0,0,0x10]+[0]*15)
class Ligacao:
    """Porta serial com os cuidados que o firmware 2.54 exige:
    - ele le 1 byte a cada 200 ms e guarda so 3: uma tecla por vez, com folga;
    - '{' sozinho trava o aparelho: '{' e a letra vao juntos, longe do instante da leitura,
      que e achado pela resposta a um ESC (periodo de 200 ms)."""
    def __init__(s,ser,saida):
        s.ser=ser; s.saida=saida; s.rx=bytearray(); s.cru=False; s.viva=True; s.ult=0; s.t0=time.time(); s.fila=queue.Queue(); s.grav=None; s.mudo=False; s.vrom=None; s.para=False; s.ocupado=False; s.mon=None
        threading.Thread(target=s._le,daemon=True).start(); threading.Thread(target=s._manda,daemon=True).start()
    def _le(s):
        while s.viva:
            try: b=s.ser.read(s.ser.in_waiting or 1)
            except Exception as e:
                if s.viva: s.viva=False; s.saida(('caiu',str(e)))
                return
            if b:
                s.ult=time.time(); s.rx+=b
                if s.mudo: continue
                if s.grav is not None: s.grav.append([int((s.ult-s.t0)*1000),b.hex()])
                s.saida(('cru',b)) if s.cru else s.saida(('rx',b))
    def _tx(s,b):
        try: s.ser.write(b); s.ser.flush()
        except Exception as e:
            if s.viva: s.viva=False; s.saida(('caiu',str(e)))
        s.saida(('tx',b))
    def _manda(s):
        while s.viva:
            f=s.fila.get()
            if f is None: return
            try: f()
            except Exception as e: s.saida(('aviso',T('Erro: %s')%e))
    def tecla(s,n):
        if s.mon: s.saida(('aviso',T('O aparelho está reservado pela aba "Ler e gravar". Libere-o lá primeiro.'))); return
        if s.fila.qsize()<4: s.fila.put(lambda: (s._tx(b'%d'%n),time.sleep(.45)))
    def fecha(s):
        s.viva=False; s.fila.put(None)
        try: s.ser.close()
        except Exception: pass
    def _byte(s,i,t):
        f=time.time()+t
        while time.time()<f and s.viva:
            if len(s.rx)>i: return s.rx[i]
            time.sleep(.001)
        return None
    def _estrela(s,i,t=2.5):
        f=time.time()+t
        while time.time()<f and s.viva:
            j=s.rx.find(b'*',i)
            if j>=0: return j
            time.sleep(.001)
        raise IOError(T('o aparelho não aceitou (está no meio de um teste?)'))
    def _chave(s,c):
        i=len(s.rx); s._tx(b'0')
        if s._byte(i,2.5) is None: raise IOError(T('o SIMCHECK não respondeu. Ele está ligado e com o cabo serial?'))
        t=time.time(); f=t+8
        while time.time()<f and time.time()-s.ult<.8: time.sleep(.01)
        n=int((time.time()-t)/.2)+2; time.sleep(max(0,t+n*.2+.09-time.time()))
        i=len(s.rx); s.cru=True; s._tx(b'{'+c); return i
    def _le_setup(s):
        if s.mon: raise IOError(T('O aparelho está reservado pela aba "Ler e gravar". Libere-o lá primeiro.'))
        i=s._chave(b'R')
        try:
            i=s._estrela(i)
            if s._byte(i+23,3) is None: raise IOError(T('resposta incompleta'))
            d=bytes(s.rx[i+1:i+22])
            if s.rx[i+22]!=0x43 or s.rx[i+23]!=sum(d)&255: raise IOError(T('a soma de verificação não confere'))
            return d+b'\0'
        finally: time.sleep(.1); s.cru=False
    def _grava_setup(s,d):
        if s.mon: raise IOError(T('O aparelho está reservado pela aba "Ler e gravar". Libere-o lá primeiro.'))
        i=s._chave(b'S')
        try:
            i=s._estrela(i)
            for n,x in enumerate(d):
                s.ser.write(bytes([x]))
                if s._byte(i+1+n,1)!=(x+1)&255: raise IOError(T('eco errado no byte %d; nada foi gravado na memória do aparelho')%n)
            if s._byte(i+23,3)!=0x2a: raise IOError(T('faltou a confirmação final'))
        finally: time.sleep(.1); s.cru=False
    def le_setup(s,fim):
        def f():
            try: r=('setup',s._le_setup())
            except IOError as e: r=('setup_erro',str(e))
            s.saida(r+(fim,))
        s.fila.put(f)
    def grava_setup(s,d,fim):
        def f():
            try:
                s._grava_setup(d); time.sleep(4); v=s._le_setup()
                r=('setup',v) if v[:21]==d[:21] else ('setup_erro',T('gravei, mas a releitura veio diferente'))
            except IOError as e: r=('setup_erro',str(e))
            s.saida(r+(fim,))
        s.fila.put(f)
# ------------------------------------------------------------------ monitor da ROM Tabajara
CSR={9600:(0xbb,0x0a),38400:(0xcc,0x0a),4800:(0x99,0x0a)}
class ErroMon(IOError): pass
class Monitor:
    REGS=0x7CA
    def __init__(s,t): s.t=t; s.bps=9600; s.bloco=0x4000
    def _q(s,c,off=0,seg=0,n=0,x=0):
        q=c.encode()+struct.pack('<HHHB',off&0xffff,seg&0xffff,n&0xffff,x&0xff); return q+bytes([-sum(q)&255])
    def _vai(s,c,off=0,seg=0,n=0,x=0,t=2.0):
        for tent in range(3):
            s.t.tx(s._q(c,off,seg,n,x)); r=s.t.rx(1,t)
            if r==c.encode(): return
            if c in 'CX': break                     # estes nao podem ser repetidos as cegas
            s.ressinc()
        raise ErroMon(T('o monitor não respondeu ao comando %s (veio %r)')%(c,r))
    def ressinc(s):
        for i in range(4):
            s.t.tx(b'\0'*3); x=s.t.rx(64,1.6)       # quadro incompleto: em 1 s o monitor responde '?'
            if x[-1:]==b'?': return
        raise ErroMon(T('perdi o contato com o monitor'))
    def ident(s):
        s._vai('I'); r=b''
        while not r.endswith(b'\r') and len(r)<40:
            b=s.t.rx(1,1)
            if not b: break
            r+=b
        return r.decode('latin1').strip()
    def le(s,seg,off,n,anda=None):
        r=b''
        while len(r)<n:
            k=min(s.bloco,n-len(r)); o=off+len(r)
            for tent in range(3):
                s._vai('R',o,seg,k); d=s.t.rx(k+2,1.5+k*12/s.bps)
                if len(d)==k+2 and sum(d[:k])&0xffff==d[k]|d[k+1]<<8: break
                s.ressinc()
            else: raise ErroMon(T('leitura com erro em %04X:%04X')%(seg,o))
            r+=d[:k]
            if anda: anda(len(r),n)
        return r
    def grava(s,seg,off,dados,anda=None):
        dados=bytes(dados); i=0
        while i<len(dados):
            b=dados[i:i+s.bloco]
            for tent in range(3):
                s._vai('W',off+i,seg,len(b)); s.t.tx(b+struct.pack('<H',sum(b)&0xffff)); r=s.t.rx(1,2+len(b)*12/s.bps)
                if r==b'K': break
                s.ressinc()
            else: raise ErroMon(T('gravação com erro em %04X:%04X')%(seg,off+i))
            i+=len(b)
            if anda: anda(i,len(dados))
    def ent(s,porta): s._vai('i',porta); return s._b(s.t.rx(1,1))
    def sai(s,porta,v): s._vai('o',porta,0,v&255)
    def _b(s,r):
        if not r: raise ErroMon(T('sem resposta'))
        return r[0]
    def chama(s,seg,off,ax=0,bl=0,cx=None,dx=0,si=0,di=0,bp=0,t=5.0):
        if cx is not None or dx or si or di or bp: s.grava(0,s.REGS,struct.pack('<5H',cx or 0,dx,si,di,bp))
        s._vai('C',off,seg,ax,bl); r=s.t.rx(3,t)
        if len(r)!=3 or r[:1]!=b'c': raise ErroMon(T('a rotina %04X:%04X não voltou (%r)')%(seg,off,r))
        return r[1]|r[2]<<8
    def velocidade(s,bps):
        if bps==s.bps: return
        c,a=CSR[bps]; s._vai('B',0,0,c,a); s.t.baud(bps); s.t.tx(b'\x55')
        if s.t.rx(1,1)!=b'\xaa': s.t.baud(9600); s.bps=9600; s.ressinc(); raise ErroMon(T('não consegui mudar para %d')%bps)
        s.bps=bps
    def fim(s):
        try: s._vai('X')
        finally: s.t.baud(9600); s.bps=9600
# ------------------------------------------------------------------ soquete do testador de SRAM
_V20={12:0,11:1,10:2,9:3,8:4,7:5,23:6,4:7,25:8,3:9,6:10,5:11,2:12,31:13,1:14}      # pino do soquete -> linha de endereco do _V20
_PC={26:0,27:1,28:2,30:3,32:4}                                                      # pino do soquete -> bit da porta 88Ah
AP=[12,11,10,9,8,7,6,5,27,26,23,25,4,28,3,31,2,30,1]                               # pino de A0..A18 (SRAM JEDEC de 32; menores encostam embaixo)
VOLT=(6.5,5.5,5.0,4.5,3.7,3.5,3.3,3.1,2.2,2.0)
class Soquete:
    def __init__(s,m): s.m=m; s.on=False; s.b=0x10; s.volt=5.0; s.ccat=None; s.prog=False
    def _A(s,v): s.m.sai(0x888,v); s.a=v
    def _B(s,v): s.m.sai(0x889,v); s.b=v
    def _C(s,v,forca=False):
        if forca or v!=s.ccat: s.m.sai(0x88a,v); s.ccat=v
    def monta(s,bits,pinos,fixos=(),rota=None,alto=()):
        """bits = linhas de endereco do chip; pinos = 24, 28 ou 32; fixos = pinos do soquete que ficam em 1 (CE2);
        alto = pinos ligados as linhas do _V20 que ficam em 1"""
        s.bits=bits; s.pinos=pinos; s.rota=(0xC0 if pinos==24 else 0x80) if rota is None else rota
        s.fixo=(0x3c if pinos==24 else 0x18 if pinos==28 else 0x10)
        for p in fixos: s.fixo|=1<<_PC[p]
        s.va=[(i,_V20[p]) for i,p in enumerate(AP[:bits]) if p in _V20]; s.ca=[(i,_PC[p]) for i,p in enumerate(AP[:bits]) if p in _PC]
        for i,b in s.ca: s.fixo&=~(1<<b)
        s.base=sum(1<<_V20[p] for p in alto)
        # trechos continuos na janela do _V20
        usados=0
        for i,b in s.va: usados|=1<<b
        n=0
        while usados>>n&1: n+=1
        s.run=1<<n; altos=[b for i,b in s.va if b>=n]; s.ini=[s.base|sum(1<<b for j,b in enumerate(altos) if k>>j&1) for k in range(1<<len(altos))]; s.ini.sort()
    def end(s,a):
        """endereco do chip -> (valor do 88Ah, deslocamento no segmento 4000h)"""
        return s.fixo|sum(1<<b for i,b in s.ca if a>>i&1), s.base|sum(1<<b for i,b in s.va if a>>i&1)
    def _tab(s):
        if getattr(s,'_tk',None)!=(s.bits,s.pinos,s.fixo,s.base):
            n=1<<s.bits; vs=[0]*n; cs=[0]*n
            for a in range(n):
                c,v=s.end(a); cs[a]=c; vs[a]=v
            inv={}
            for a in range(n): inv.setdefault(cs[a],{})[vs[a]]=a
            s._tk=(s.bits,s.pinos,s.fixo,s.base); s.inv=inv
        return s.inv
    def liga(s,volts=5.0,espera=.3):
        """mesma ordem da ROM: tudo desligado, tensao escolhida, energia, pinos de alimentacao, e so entao W e dados.
        Nunca escrever 80h no 88Bh: isso zera as tres portas do 8255, e zero em 889h e 6,5 V ligado."""
        m=s.m; s.p20,s.p40=m.le(0,0x501,2); i=min(range(len(VOLT)),key=lambda k:abs(VOLT[k]-volts)); s.volt=VOLT[i]
        s._A(s.rota|0x3f); s._B(0x10|i)                     # dados isolados; desligado, ja com a tensao certa
        m.chama(0xF000,0x6AE3,ax=0x0f)                      # ciclo mais lento da ROM (tabela 6B2Fh); mexe na porta 20h
        s.p20=(s.p20|0x13)&0xfb; m.sai(0x20,s.p20); s.p40|=0x02; m.sai(0x40,s.p40)         # RAS e CAS normais, W inativo
        s._B(i); s._C(s.fixo,True); m.sai(0x88b,9); time.sleep(espera)                      # 88Bh=9 liga o bit 4 do 88Ah, como a ROM
        s.p20&=~0x10; m.sai(0x20,s.p20); s._A(s.rota|0x3e); s.on=True
    def tensao(s,volts): i=min(range(len(VOLT)),key=lambda k:abs(VOLT[k]-volts)); s._B(s.b&0xf0|i); s.volt=VOLT[i]
    def desliga(s):
        s.p20|=0x10; s.m.sai(0x20,s.p20); s._A(s.rota|0x3f); s._B(s.b|0x10); s._C(0,True); s.on=False      # porta C zerada: ela leva tensao ao pino de VCC do chip
    def le(s,ini=0,n=None,anda=None):
        n=(1<<s.bits)-ini if n is None else n; r=bytearray(n); inv=s._tab(); feito=0
        for c in sorted(inv):
            d=inv[c]; qs=[v for v in s.ini if any(ini<=d[v+k]<ini+n for k in ((range(s.run)) if n<(1<<s.bits) else (0,)))]
            if not qs: continue
            s._C(c)
            if n<64:
                for v in qs:
                    for k in range(s.run):
                        a=d[v+k]-ini
                        if 0<=a<n: r[a]=s.m.le(0x4000,v+k,1)[0]
                continue
            for v in qs:
                b=s.m.le(0x4000,v,s.run)
                for k,x in enumerate(b):
                    a=d[v+k]-ini
                    if 0<=a<n: r[a]=x; feito+=1
                if anda: anda(feito,n)
        return bytes(r)
    def grava(s,dados,ini=0,anda=None):
        """escrita direta: SRAM, NVRAM e FRAM"""
        inv=s._tab(); n=len(dados); feito=0
        for c in sorted(inv):
            d=inv[c]; vs=sorted(v for v,a in d.items() if ini<=a<ini+n) if n<(1<<s.bits) else None
            tr=[]
            if vs is None: tr=[(v,s.run) for v in s.ini]
            else:
                for v in vs:
                    if tr and tr[-1][0]+tr[-1][1]==v: tr[-1]=(tr[-1][0],tr[-1][1]+1)
                    else: tr.append((v,1))
            if not tr: continue
            s._C(c)
            for v,k in tr:
                s.m.grava(0x4000,v,bytes(dados[d[v+j]-ini] for j in range(k))); feito+=k
                if anda: anda(feito,n)
# ------------------------------------------------------------------ chips
RAM=bytes.fromhex('eb0490eb2990b800408ec0f3a44f4e8a1cb90010268a0538d87507268a0538d87409e2f04d75eab80100cb31c0cbb800408ec0ba8a08ac3cff7401eead89c709c07807ac268805e2edcb81e7ff7f268a05880446e2e0cb')
LISTA=0x900; MAXL=1400
# nome: (familia, fabricante e equivalentes, bits de endereco, pinos, pinos do soquete em 1 (CE2), extra)
#   relogio: 'topo' = 8 registros no fim da memoria; 'topoC' = idem, com o seculo no controle; 'fantasma' = padrao de 64 bits no DQ0
#   bok: o chip recusa a 1a escrita depois de ligar quando a bateria esta fraca
#   alto: pinos ligados a linhas do V20 que ficam em 1 (ex.: NE dos STK10C)
def C(bits,pinos,ce2=(),**k): return dict(bits=bits,pinos=pinos,ce2=tuple(ce2),**k)
CHIPS={
'NVRAM (SRAM com bateria)':{
 'DS1220 (2K)':C(11,24),'DS1225 (8K)':C(13,28),'DS1230 / DS1235 / DS1630 (32K)':C(15,28),'DS1245 / DS1645 (128K)':C(17,32),'DS1249 (256K)':C(18,32),'DS1250 / DS1650 (512K)':C(19,32),
 'M48Z02 / M48Z12 (2K)':C(11,24,bok=1),'M48Z08 / M48Z18 / M48Z58 (8K)':C(13,28,bok=1),'M48Z35 (32K)':C(15,28,bok=1),'M48Z128 (128K)':C(17,32),'M48Z512 (512K)':C(19,32),
 'bq4010 (8K)':C(13,28),'bq4011 (32K)':C(15,28),'bq4013 (128K)':C(17,32),'bq4014 (256K)':C(18,32),'bq4015 (512K)':C(19,32)},
'Relógio + NVRAM':{
 'M48T02 / M48T12 / MK48T02 (2K)':C(11,24,rel='topo',bok=1),'M48T08 / M48T18 / MK48T08 (8K)':C(13,28,(28,),rel='topo',bok=1),'M48T58 (8K)':C(13,28,(28,),rel='topo',bok=1),'M48T59 (8K)':C(13,28,rel='topo',bok=1),
 'M48T35 (32K)':C(15,28,rel='topo',bok=1),'M48T128 (128K)':C(17,32,rel='topo'),'M48T512 (512K)':C(19,32,rel='topo'),
 'DS1642 (2K)':C(11,24,rel='topo'),'DS1643 (8K)':C(13,28,(28,),rel='topo'),'DS1644 (32K)':C(15,28,rel='topo'),'DS1646 (128K)':C(17,32,rel='topo'),'DS1647 (512K)':C(19,32,rel='topo'),
 'DS1742 (2K)':C(11,24,rel='topoC',bf=1),'DS1743 (8K)':C(13,28,(28,),rel='topoC',bf=1),'DS1744 (32K)':C(15,28,rel='topoC',bf=1),'DS1746 (128K)':C(17,32,rel='topoC',bf=1),'DS1747 (512K)':C(19,32,rel='topoC',bf=1),
 'DS1553 (8K)':C(13,28,rel='topoC'),
 'bq4822 (8K)':C(13,28,rel='topo'),'bq4830 (32K)':C(15,28,rel='topo'),'bq4842 (128K)':C(17,32,rel='topo'),
 'DS1243 (8K)':C(13,28,rel='fantasma'),'DS1244 (32K)':C(15,28,rel='fantasma'),'DS1248 (128K)':C(17,32,rel='fantasma'),'DS1251 (512K)':C(19,32,rel='fantasma'),
 'DS1216 com SRAM de 2K':C(11,24,rel='fantasma'),'DS1216 com SRAM de 8K':C(13,28,(28,),rel='fantasma'),'DS1216 com SRAM de 32K':C(15,28,rel='fantasma')},
'EEPROM paralela':{
 '28C04 / X2804 (512)':C(9,24,ee=1),'28C16 / 2816A / X2816 (2K)':C(11,24,ee=1),'28C17 (2K, 28 pinos)':C(11,28,ee=1),'28C64 / 2864A / X28C64 (8K)':C(13,28,ee=1,sdp=(0x1555,0x0AAA)),'28C256 / X28C256 (32K)':C(15,28,ee=1,sdp=(0x5555,0x2AAA))},
'FRAM e nvSRAM':{
 'FM1608 / FM16W08 (8K)':C(13,28),'FM1808 / FM18W08 (32K)':C(15,28),'STK11C68 (8K)':C(13,28,loja=1),'STK11C88 / STK14C88 (32K)':C(15,28,loja=1),'STK10C68 (8K, NE em 1)':C(13,28,alto=(3,))},
'SRAM comum':{
 '6116 (2K)':C(11,24,sram=1),'6264 (8K)':C(13,28,(28,),sram=1),'62256 (32K)':C(15,28,sram=1),'628128 (128K)':C(17,32,(30,),sram=1),'628512 (512K)':C(19,32,sram=1)}}
def acha(n):
    for g,d in CHIPS.items():
        if n in d: return d[n]
    raise KeyError(n)
bcd=lambda v:v//10<<4|v%10
dec=lambda b:(b>>4)*10+(b&15)
PADRAO64=bytes.fromhex('C53AA35CC53AA35C')
class Banca:
    """um chip no soquete"""
    def __init__(s,q,nome,diz=lambda t:None,anda=lambda a,b:None,para=lambda:False):
        s.q=q; s.m=q.m; s.nome=nome; s.c=acha(nome); s.diz=diz; s.anda=anda; s.para=para; s.tam=1<<s.c['bits']; q.monta(s.c['bits'],s.c['pinos'],s.c['ce2'],alto=s.c.get('alto',())); s.carregado=False; s.pag=None
    # --- energia e toques
    def liga(s,v=5.0): s.q.liga(v); s.virgem=True
    def desliga(s): s.q.desliga()
    def _ram(s):
        if not s.carregado: s.m.grava(0,0x800,RAM); s.carregado=True
    def toques(s,l):
        """l = [(endereco do chip, dado ou None para ler)]; devolve o que foi lido. Nada se mete no meio."""
        s._ram(); r=[]; ant=None; b=bytearray()
        for a,d in l:
            c,v=s.q.end(a); b+=struct.pack('<BHB',c if c!=ant else 0xff,v|(0x8000 if d is None else 0),d or 0); ant=c
        for i in range(0,len(l),MAXL):
            k=b[i*4:(i+MAXL)*4]; n=len(k)//4; s.m.grava(0,LISTA,k); s.m.chama(0,0x803,cx=n,si=LISTA)
            if any(d is None for a,d in l[i:i+MAXL]): z=s.m.le(0,LISTA,len(k)); r+=[z[j*4+3] for j in range(n) if l[i+j][1] is None]
        s.q.ccat=ant; return r
    # --- conteudo
    def le(s,ini=0,n=None): return s.q.le(ini,n,s.anda)
    def _pronta(s):
        """com a bateria fraca, alguns chips recusam a 1a escrita depois de ligar: gasta essa vez regravando um byte com o que ja estava la"""
        if s.virgem and not s.c.get('ee'): s.virgem=False; x=s.toques([(0,None)])[0]; s.toques([(0,x)])
    def grava(s,d,ini=0):
        if s.c.get('ee'): return s._eeprom(d,ini)
        s._pronta()
        s.q.grava(d,ini,s.anda)
    def confere(s,d,ini=0): r=s.le(ini,len(d)); return [(ini+i,x,y) for i,(x,y) in enumerate(zip(d,r)) if x!=y]
    def _pagina(s,a,d):
        """grava d (dentro de uma pagina de ate 64) em a; A0-A5 do chip sao A0-A5 do V20"""
        c,v=s.q.end(a); s.q._C(c); s.m.grava(0,LISTA,d); return s.m.chama(0,0x800,cx=len(d),si=LISTA,di=v,bp=2,t=4)==0
    def _eeprom(s,d,ini):
        s._ram(); n=len(d); i=0
        def tenta(p,a,b):
            for k in range(0,len(b),p):
                if not s._pagina(a+k,b[k:k+p]): return False
            return s.le(a,len(b))==b
        # acha o tamanho de pagina gravando o proprio conteudo; se nem byte a byte entra, tira a protecao por software
        a0=ini; b0=d[:min(n,64-ini%64)]
        for volta in (0,1):
            for p in ((s.pag,) if s.pag else (64,32,16,1)):
                if p>1 and a0%p: continue
                if tenta(p,a0,b0): s.pag=p; break
            else:
                if volta==0 and s.c.get('sdp'): s.diz(T('a EEPROM recusou a escrita: tirando a proteção por software')); s.protege(False); s.pag=None; continue
                raise ErroMon(T('a EEPROM não aceita a escrita'))
            break
        s.diz(T('página de %d bytes')%s.pag if s.pag>1 else T('gravação byte a byte')); i=len(b0)
        while i<n:
            if s.para(): raise ErroMon(T('interrompido'))
            k=min(s.pag-(ini+i)%s.pag,n-i); s._pagina(ini+i,d[i:i+k]); i+=k; s.anda(i,n)
    def protege(s,sim):
        a,b=s.c['sdp']; s.toques([(a,0xAA),(b,0x55),(a,0xA0)] if sim else [(a,0xAA),(b,0x55),(a,0x80),(a,0xAA),(b,0x55),(a,0x20)]); time.sleep(.02)
    # --- bateria e retencao
    def bateria(s,fora=1.0):
        """desliga, liga e ve se a 1a escrita entra. Devolve 'fraca', 'aceitou' ou o bit BF ('boa'/'esgotada')"""
        if s.c.get('bf'):
            x=s.toques([(s.tam-4,None)])[0]; return 'boa' if x&0x80 else 'esgotada'
        s.desliga(); time.sleep(fora); s.liga(); a=0; x=s.toques([(a,None)])[0]
        y=s.toques([(a,x^0xff),(a,None)])[0]; s.toques([(a,x)]); z=s.toques([(a,None)])[0]; s.virgem=False
        if z!=x: raise ErroMon(T('não consegui devolver o byte do teste (era %02X, ficou %02X)')%(x,z))
        return 'aceitou' if y==x^0xff else 'fraca'
    def retencao(s,seg,original=None):
        """guarda o conteudo, grava um padrao, desliga por seg segundos, confere e devolve tudo ao lugar"""
        o=original if original is not None else s.le(); import random
        g=random.Random(1957); p=bytes(g.getrandbits(8) for _ in range(s.tam)); fim=s.tam
        if s.c.get('rel') in('topo','topoC'): fim-=16 if 'M48T59' in s.nome or 'DS155' in s.nome or 'bq48' in s.nome else 8; p=p[:fim]+o[fim:]
        s.diz(T('conteúdo guardado; gravando o padrão')); s.grava(p[:fim]); e=s.confere(p[:fim])
        if e: s.grava(o[:fim]); raise ErroMon(T('o padrão não entrou: %d bytes errados, o 1º em %05X')%(len(e),e[0][0]))
        s.diz(T('desligado por %g s')%seg); s.desliga(); t=time.time()
        while time.time()-t<seg:
            if s.para(): break
            s.anda(time.time()-t,seg); time.sleep(.1)
        s.liga(); e=s.confere(p[:fim]); s.diz(T('devolvendo o conteúdo original')); s.grava(o[:fim]); f=s.confere(o[:fim])
        if f: raise ErroMon(T('ATENÇÃO: o conteúdo original não voltou inteiro (%d bytes)')%len(f))
        return e
    # --- relogio
    def hora(s):
        """(datetime ou None, detalhes)"""
        s._pronta()
        r=s.c['rel']; t=s.tam
        if r=='fantasma':
            b=s._fantasma(); h=b[3]; hh=dec(h&0x3f) if not h&0x80 else dec(h&0x1f)%12+(12 if h&0x20 else 0); v=(dec(b[7]),dec(b[6]&0x1f),dec(b[5]&0x3f),hh,dec(b[2]&0x7f),dec(b[1]&0x7f)); par=bool(b[4]&0x20)
        else:
            c=s.toques([(t-8,None)])[0]; s.toques([(t-8,c&0x3f|0x40)]); b=bytes(s.toques([(t-8+i,None) for i in range(8)])); s.toques([(t-8,c&0x3f)])
            v=(dec(b[7]),dec(b[6]&0x1f),dec(b[5]&0x3f),dec(b[3]&0x3f),dec(b[2]&0x7f),dec(b[1]&0x7f)); par=bool(b[1]&0x80)
        try: d=datetime.datetime(2000+v[0] if v[0]<80 else 1900+v[0],*v[1:])
        except ValueError: d=None
        return d,dict(parado=par,bruto=bytes(b))
    def acerta(s,d=None):
        s._pronta(); d=d or datetime.datetime.now(); w=d.isoweekday()%7+1; t=s.tam; r=s.c['rel']
        if r=='fantasma': s._fantasma(bytes([0,bcd(d.second),bcd(d.minute),bcd(d.hour),0x10|w,bcd(d.day),bcd(d.month),bcd(d.year%100)])); return
        c=s.toques([(t-8,None)])[0]; cal=bcd(d.year//100)&0x3f if r=='topoC' else c&0x3f; s.toques([(t-8,c&0x3f|0x80)])
        s.toques([(t-7,bcd(d.second)),(t-6,bcd(d.minute)),(t-5,bcd(d.hour)),(t-4,w),(t-3,bcd(d.day)),(t-2,bcd(d.month)),(t-1,bcd(d.year%100)),(t-8,cal|0x80),(t-8,cal)])
    def _fantasma(s,novo=None):
        a=0; x=s.toques([(a,None)]*65)[0]                                            # fecha um acesso que tenha ficado aberto
        bits=lambda b:[b[i>>3]>>(i&7)&1 for i in range(64)]
        l=[(a,None)]+[(a,x&0xfe|k) for k in bits(PADRAO64)]
        if novo is None: r=s.toques(l+[(a,None)]*64)[1:]; s.toques([(a,x)]); return bytes(sum((r[i*8+j]&1)<<j for j in range(8)) for i in range(8))
        s.toques(l+[(a,x&0xfe|k) for k in bits(novo)]); s.toques([(a,x)])
    # --- nvSRAM Simtek: STORE e RECALL por software
    def loja(s,guarda=True):
        k=0x1fff if s.c['bits']==13 else 0x7fff; q=(0x0000,0x1555,0x0AAA,0x1FFF,0x10F0,0x0F0F if guarda else 0x0F0E) if s.c['bits']==13 else (0x0E38,0x31C7,0x03E0,0x3C1F,0x303F,0x0FC0 if guarda else 0x0C63)
        s.toques([(x,None) for x in q]); time.sleep(.05)
class _Fio:
    """transporte do monitor por cima da Ligacao"""
    def __init__(f,l,i): f.l=l; f.i=i
    def tx(f,b):
        b=bytes(b)
        for i in range(0,len(b),512): f.l.ser.write(b[i:i+512]); f.l.ser.flush()
    def rx(f,n,t):
        l=f.l; fim=time.time()+t
        while len(l.rx)-f.i<n and time.time()<fim and l.viva: time.sleep(.0005)
        r=bytes(l.rx[f.i:f.i+n]); f.i+=len(r); return r
    def limpa(f): f.i=len(f.l.rx)
    def baud(f,b): f.l.ser.baudrate=b; time.sleep(.01)
def _rom(s):
    """versao da ROM Tabajara, ou '' com a ROM original"""
    if s.vrom is None:
        i=s._chave(b'L')
        try:
            if s._byte(i+1,2) is None or s.rx[i]!=0x2a: raise ErroMon(T('o aparelho não aceitou (está no meio de um teste?)'))
            time.sleep(.15); r=bytes(s.rx[i+2:]).split(b'\r')[0].decode('latin1'); s.vrom=r if re.match(r'T\d+\.\d+$',r) else ''
        finally: time.sleep(.05); s.cru=False
    return s.vrom
def _abre(s):
    """poe o aparelho no monitor e DEIXA la; chamar so com o soquete vazio"""
    if s.mon: return
    if not s.rom(): raise ErroMon(T('Esta função precisa da ROM Tabajara (T1.00 ou mais nova) no aparelho. Com a ROM original, o resto do programa funciona normalmente.'))
    s.saida(('faz',T('falando com o aparelho...'))); i=s._chave(b'M'); s.mudo=True; i=s._estrela(i)
    if s._byte(i+1,1)!=0x4d: raise ErroMon(T('o aparelho não entrou no monitor'))
    m=Monitor(_Fio(s,i+2))
    try:
        m.velocidade(38400)
        if m.le(0,0x624,1)!=b'\x01': raise ErroMon(T('O testador de SRAM não foi reconhecido. Ele precisa estar encaixado antes de ligar o SIMCHECK.'))
    except Exception:
        _fim(s,m); raise
    s.mon=m
def _fim(s,m):
    try: m.fim()
    except Exception:
        try: s.ser.baudrate=9600
        except Exception: pass
def _fila(s,g):
    if s.ocupado: return False
    s.ocupado=True; s.fila.put(g); return True
def _livre(s):
    s.para=False; time.sleep(.2)
    if not s.mon: s.mudo=s.cru=False
    s.ocupado=False; s.ult=time.time(); s.saida(('livre',))
def _reservar(s):
    def g():
        try: _abre(s)
        except Exception as e: s.saida(('falhou',str(e) or repr(e)))
        finally:
            _livre(s)
            if s.mon: s.saida(('aberta',))
    return _fila(s,g)
def _banca(s,nome,f,volts=5.0):
    """liga o soquete, faz f(banca) e desliga o soquete; o aparelho continua no monitor. Roda na fila de envio"""
    def g():
        s.para=False; b=None; m=s.mon
        try:
            if not m: raise ErroMon(T('o aparelho não está reservado'))
            m.ident()
            def anda(a,n):
                if s.para: raise ErroMon(T('interrompido'))
                s.saida(('anda',a,n))
            b=Banca(Soquete(m),nome,lambda t: s.saida(('faz',t)),anda,lambda: s.para); b.liga(volts); r=f(b); s.saida(('feito',r))
        except Exception as e: s.saida(('falhou',str(e) or repr(e)))
        finally:
            if m:
                try: b and b.q.on and b.desliga()
                except Exception: s.saida(('falhou',T('não consegui desligar o soquete: aperte ESC no aparelho antes de tirar o chip')))
                try: m.ident()
                except Exception:
                    s.mon=None; _fim(s,m); s.saida(('falhou',T('perdi o monitor. O aparelho voltou ao standby e pode ter testado (apagado) o chip.')))
            _livre(s)
    return _fila(s,g)
def _solta(s):
    """devolve o aparelho ao standby; chamar so depois de tirar o chip"""
    def g():
        try:
            m,s.mon=s.mon,None
            if m: _fim(s,m); s.saida(('faz',T('aparelho liberado')))
        finally: _livre(s)
    return _fila(s,g)
Ligacao.reservar=_reservar; Ligacao.solta=_solta
Ligacao.rom=_rom; Ligacao.banca=_banca
class Replay:
    ocupado=False; para=False; vrom=None; mon=None
    """Toca uma gravacao no lugar do aparelho."""
    def __init__(s,dados,saida,vel=1.0):
        s.d=dados; s.saida=saida; s.vel=vel; s.viva=True; s.ult=time.time(); s.grav=None; threading.Thread(target=s._toca,daemon=True).start()
    def _toca(s):
        t=s.d[0][0] if s.d else 0
        for ms,h in s.d:
            f=time.time()+max(0,ms-t)/1000/s.vel; t=ms
            while s.viva and time.time()<f: time.sleep(min(.02,max(0,f-time.time())))
            if not s.viva: return
            s.ult=time.time(); s.saida(('rx',bytes.fromhex(h)))
        s.saida(('fim_replay',))
    def tecla(s,n): s.saida(('aviso',T('Isto é a demonstração: as teclas só funcionam com o aparelho ligado.')))
    def le_setup(s,fim): s.saida(('setup',PADRAO,fim))
    def grava_setup(s,d,fim): s.saida(('setup_erro',T('sem aparelho na demonstração'),fim))
    def fecha(s): s.viva=False
def _nS(v): return (v or '').replace('nS',' nS').strip()
def ficha(d,opc=0,m=None):
    """Tudo o que se sabe do que esta no soquete: [(nome, valor)] ja no idioma do programa."""
    m=m or montagem(d,opc); me=medida(d.tam); i=d.info; o=[]
    def p(a,b):
        if b: o.append((T(a),b))
    num=lambda v: ('%.1f'%v).replace('.',',' if IDIOMA=='pt' else '.')
    if m and m.get('sram') and me:
        n,L=me; k=n*L; vv=lambda s: s.replace('.',',' if IDIOMA=='pt' else '.').replace('V',' V'); c=m['linhas'][0][1][0]
        p('Capacidade','%d KB'%(k//8) if k%8==0 else '%d Kbit'%k); p('Organização','SRAM '+_prof(n)+' x %d'%L)
        if c['ex']: p('Equivale a',c['ex'])
        p('Pinos',i.get('pinos'))
        if i.get('taa') and i.get('tace'): p('Acesso (Taa / Tace)',i['taa']+' / '+i['tace']+' nS')
        else: p('Velocidade',_nS(d.velf.get(0x10)))
        if i.get('vmin'): p('Menor tensão',vv(i['vmin'])+(' '+T('a %s nS')%i['vmin_nS'] if i.get('vmin_nS') else ''))
        if i.get('ret'): p('Retenção a 2,0 V',T('segura') if i['ret']=='ok' else T('não segura'))
        return o
    if me and m:
        n,L=me
        if m['tipo'] in('72','30'):
            p('Capacidade',capacidade(d.tam)); par={32:'sem paridade',33:'1 bit de paridade',36:'com paridade',39:'ECC',40:'ECC',8:'sem paridade',9:'com paridade'}.get(L,'')
            if i.get('emul') or d.tam.endswith('p'): par='paridade EMULADA por lógica'
            p('Organização',_prof(n)+' x %d'%L+(' ('+T(par)+')' if par else ''))
        if m['tipo']=='72':
            B=int(i.get('bancos') or 0)
            if B: p('Bancos',(T('%d de %s x %d')%(B,_prof(n//B),L) if n%B==0 else str(B))+(' · '+i['ras'] if i.get('ras') else ''))
        if m.get('conta'):
            x=m['linhas'][0][1][0]['ex']; p('Chips (deduzido)' if m['certeza']=='deduzido' else 'Chips',m['conta']+(' · '+T('ex.: ')+x if x and '+' not in m['conta'] else ''))
        elif m['tipo']=='chip': k=n*L; p('Capacidade','%d Mbit'%(k//1024) if k%1024==0 else '%d Kbit'%k); p('Organização',m['linhas'][0][1][0]['nome'])
        elif m['tipo']=='chips': p('Chips','%d× %s'%(m['total'],m['linhas'][0][1][0]['nome']))
        if m['tipo'] in('chip','chips') and m['linhas'][0][1][0]['ex']: p('Equivale a',m['linhas'][0][1][0]['ex'])
    p('Tipo',' '.join(x for x in(i.get('tipo',''),'IBM '+i['ibm'] if i.get('ibm') else '') if x))
    if i.get('tipo') and m and m['tipo']=='72' and not m.get('dimm'): p('Memória','EDO' if i.get('edo') else T('FPM (EDO não detectado)') if i.get('prd') and 0x10 in d.velf and d.menu.startswith(('ESC','F2=AUTO')) else '')
    if i.get('refresh'): p('Refresh',i['refresh'])
    if i.get('prd'):
        mb=(me[0]*(me[1]//8)//1024) if me else 0; x=prd(i['prd'],mb); t=i['prd']
        if x and i['prd']=='1111' and mb!=8: t+=' ('+T('sem identificação')+')'
        elif x: t+=' = '+'/'.join(map(str,x[0]))+' MB, %d nS'%x[1]+('' if x[2] is not False else ' ('+T('não confere')+')')
        p('PRD 4-1',t)
    a=d.velf.get(0x10) or d.velf.get(0x1f); q=d.velf.get(0x28) or d.velf.get(0x27)
    p('Velocidade',_nS(a)+(' → '+_nS(q)+' '+T('quente') if a and q else ''))
    vb=sorted(set(d.vbyte.values()),key=len)
    if vb: p('Por byte',', '.join(_nS(x) for x in vb))
    if d.tens: p('Testado com',' / '.join(num(v) for v in sorted(d.tens))+' V')
    return o
# ------------------------------------------------------------------ registro dos testes
class Ensaio:
    """Junta os eventos do decodificador em uma ficha por teste."""
    def __init__(s,dec,pronto): s.d=dec; s.pronto=pronto; s.r=None
    def fichas(s):
        if s.r is not None: s.r['ficha']=[list(x) for x in ficha(s.d,s.opc())]
    opc=staticmethod(lambda:0)
    def evento(s,n,*a):
        d=s.d
        if n=='fase':
            f=a[0]
            if f in(0x10,0x1f): s.fecha(); s.r=dict(inicio=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),basic='',ext='',erro='',cod='',falhas=[],fases=[],chips={},info={},ficha=[],pinos=[],curto=f==0x1f,tipo='',tam='',vel='',tempo='',rr='',rs='',loops='',soft=0); s.passos=0
            elif s.r is not None:
                if f==0: s.fecha()
                elif f==0x30: s.r['fases'].append('SINGLE BIT')
                elif f==0x40: s.r['fases'].append('AUTO-LOOP')
            return
        r=s.r
        if r is None: return
        if d.fase in(0x10,0x1f,0x20,0x21,0x28) and d.tam: r['tam']=d.tam
        if d.fase in(0x10,0x1f) and d.vel: r['vel']=d.vel
        if d.tempo: r['tempo']=d.tempo
        if d.info: r['info']=dict(d.info)
        if n in('texto','tamanho','velocidade','tensao','byte','fim_fase','tipo'): s.fichas()
        if n=='fim_fase' and a[0] in FASES and (0x20<a[0]<0x30 or a[0]==0x20 and d.tipo=='7') and not r['cod'] and nomefase(a[0],d.tipo) not in r['fases']: r['fases'].append(nomefase(a[0],d.tipo))
        elif n=='tipo': r['tipo']=a[0]
        elif n=='refresh': r['rr']=a[0]
        elif n=='spikes': r['rs']=a[0]
        elif n=='soft': r['soft']=max(r['soft'],a[0])
        elif n=='contador' and d.fase==0x40: r['loops']=a[0]
        elif n=='texto':
            t=' '.join(a[0].split())
            if t.startswith('BASIC TEST OK') or t.startswith('SRAM HAS'): r['basic']='OK'
            elif 'COMPLETED - OK' in t or 'COMPLETED OK' in t or 'TEST END - OK' in t: r['ext']='OK'
            elif t.startswith('ERROR') or 'FAULT' in t or 'FAILURE' in t: r['erro']=(r['erro']+' / '+t).strip(' /') if t not in r['erro'] else r['erro']
        elif n=='byte': s.falhas()
        elif n=='bits':
            s.falhas()
            if d.fase==0x30 and d.byte is None:
                for i,v in d.chipvel.items(): r['chips'][str(i+1)]=[v,{'ok':'OK','F':'F'}.get(d.bits.get(i),'')or r['chips'].get(str(i+1),['',''])[1]]
        elif n=='erro': r['cod']=a[0]; s.falhas()
    def falhas(s):
        if s.d.tipo in('1','6'): s.r['pinos']=sorted(set(s.r['pinos'])|set(pinos_ruins(s.d))); return
        for i,v in s.d.bits.items():
            if v=='F' and i+1 not in s.r['falhas']: s.r['falhas'].append(i+1)
    def fecha(s):
        r=s.r; s.r=None
        if r is None: return
        r['resultado']=resultado(r); s.pronto(r)
def resultado(r):
    if r.get('falhas') or r.get('pinos') or r.get('cod') or r.get('erro'): return 'DEFEITO'
    return 'OK' if r.get('basic')=='OK' else 'INTERROMPIDO'
def defeito(r):
    p=[]
    if r.get('falhas'): p.append((T('bit/chip ') if len(r['falhas'])==1 else T('bits/chips '))+', '.join(map(str,sorted(r['falhas']))))
    if r.get('pinos'): p.append(T('pinos do pente: ')+', '.join(map(str,r['pinos'])))
    if r.get('cod'): p.append(T(ERROS.get(r['cod'],''))or T('código ')+r['cod'])
    if r.get('erro'): p.append(r['erro'])
    if r.get('curto') and resultado(r)=='OK': p.append(T('BASIC CURTO: só parte da memória foi testada'))
    if r.get('erro') and not r.get('cod') and not r.get('falhas') and not r.get('pinos'): p.append(T('chip não informado: o teste foi interrompido antes de o aparelho dizer qual'))
    return ' · '.join(p)
def ficha72(r):
    i=r.get('info') or {}; c=capacidade(r.get('tam')); p=[c] if c else []
    if i.get('edo'): p.append('EDO')
    if i.get('tipo'): p.append(i['tipo'])
    if i.get('bancos'): p.append((T('%s banco') if i['bancos']=='1' else T('%s bancos'))%i['bancos']+' '+i.get('ras',''))
    if i.get('prd'): p.append('PRD '+i['prd'])
    return ' · '.join(p)
def parou(r): return r['resultado']=='OK' and r.get('ext')!='OK' and any(f in r.get('fases',[]) for c,f in FASES.items() if 0x20<c<0x30)
# gravacoes de testes reais: [milissegundo, bytes em hexa], comprimidas
DEMOS=[('8 chips 4164 no Bank Adapter', 'c-pO7NwOU&47`iiULXbu&f@5W{fGM>p_3}0gv7U>BWy>s`y~`9Q6Mx>KYoPo-@^O1|GxjA@89?>^gq|n`2CwOfAZ&OO^o)GLJAt7w~#qede1RaNx9_|L&>?6RPyXtd&e3|D5c~W62<q_V#q1i+<>OR7z0gV@c*&PLxI9VQWq&jFx*J${Utv##gsFiiV%n<QX7!>1bH;FKh@|O8Gkn9XJQQaOKPeMkK@^&{rUKz#)w9`953n6XGb*8jU>n$QsIw+uB)Z%pCNbs5-E)b!<g#GBv+rj`pD|T1F4j+K56x7tIt3%v2^u`3yEv4yXN$0o+90H(dwI;?3zQqdi4pbPg#A2?1{TvQlB?I5VZ(z1mnmYhpF{Ga$0^^VW0UI7E+kAS|i=P(T)jt$G?3A=DW}HcPweN_ObFuAGvTYvwbY=5UE_l_1FFm0kFLDXME3ZApR_RIFMc9ePlr^27<tgcnlZkaQ{X+tS$bB(qRYJWh(9;{I<2Xu<rokRBD$1;~j*3Uel)BJEY5xGKvAKFD?o2BV7_uqzB6T&hAjTB>?AVegh{#$AVeF3Pk_6TWdST_U|*Coa_Qr58=F#XOr6X9Wq-PP-|xP8r8gSOX^0`j&(tL%Tr6kQZ6e9sK2kZedDuzv41F9<~+7^dd4h7cFeNmTMzQJ<Tm*(NShLBa;@`?QPx=V)MzyZ%XmTB)KJ4LS;n@;nkEnPosD(AA#IXi;bJuQIk<O#)xiBt)o0-Wk}emk!xIo)=jC$}0ZQw5!;gF|U;NpizF)g3>-(aFv0ArXf%bwP*gPfbeKd#JUv*MvRB&%B1~>6B`1vD04fGtNohB<9!d^EtBnz4}c$>x0L|V|Ki91bEG||&UPZK>&@-%6uVSTWBnshHsO#`U!51B6`{X83z-@V-BNjQl!RdYheoGx=aB^D)dF01$QJfvDzA=h|0a8>##Il)$~yHGrL*}1FYE}pwcHAg)h7e~XMhHo!y(lkZGo`$`O+!phs5n9mlkTeZ#PMwr$Jeeq78}T&N)6|_tc~G%>nu_Dn&;TmN$^c?xWdPO7JUxa5P+NxQ{sF@STeu(&_aQm|&ciZxxBe4;!w1fn^4cNUhx^K@9Zjs|^^?~^ZN?5aKc7we;-rtX2-n5Z;IOJ@iklR+y=3*u%QtS;8V*Rw2Y-1zxLoL6K4phf$k{Nb;N(kz?PR6k<V%<<w!*a4Ylxi4%STtNv<*+Y$jYWCDx7R@FEV-g5cip&Cy|#gdif$OlwpKvOiI3@gOGCh6!lrw1Je7YLo#<l|8e`USmO_LpY0loK|K<$C>j5j2g>Kw-kUB59RCzN^MQTU|BnU#mBe-5H|Xx>6X#ho^NI7UnaRT(H#2!@pDA^oC7fr?&?HZjJWcjAd8bi_5X^<6$(|;An&N42-eg6i&YM&`O_63!XSn(c;uT3QXwvXbqt2VeW%Zsk>}lB3h^G-v6ZLtM#M6kU5l>S+4bGdQXmrG0Jx!HHhNiX!O`1jvnlx>vQDzto&16837;rSr(d6K0a@c8<HO;}%<lty>@HFIU@YY$;C<_R;&C!tD_EOOx`iO=Go^CWWai>v+EW<a7h9-KN*kZR85o?w=2yWE7f}AkP3zK$Xl&$D7vK1zIVUnlGo+gj1(4bMa0<Q0EMifoHeG*MGp!yi!4y}wp|8a*@f^cj><!qdL)14g|Nl3Ul^^U8~If&moJ##p9T6L&?Mc$UebH;G;Br{`WpD|_j5M#I*gV{@F#)_w5Ps2NnGJBal4SO2)G(yb;j2UL{iA$3<dl_cW#HAT#&-lMtoF|s6r>Q%QGJCmt8kjv3Fy`uMnx|<yjWT;!Opc~`ZM<JuVD?O0T445?qETiKY4c{{(h{6D1!m6#lSt$^8ro@;*@F+|Xvou$r-_~hPE}Ae%IslFJDTWeqNhooChauJpds>ZCT=WAY!)5+&L+)a7;KIlk^V-b3>tDXjwXAW>}iUpDLaj_0!RQkn&N3-1x$ohU<FJ#g@{ij_>;B*g^SJS7gzxk1sC=-;%P+FWNihCcpC9E;%Ta<sX0VNqpSe3IgX}!n(Ap_1x$>BjlR(+D}d$Pj5iP7W}+j!nr1>F4vvPyPNS><2S>xf(QxoI<Y{Q9QC5J-)4&QCZ=T81zzP^|o?!)&qES`=`Pr~iq~nJ!Np{FognC@r_QK?ZUMNkju7560GM>pxHvA}id2&EH$IPV!Q;-0ZWv@^I>b{aLQ4YvF*wP+HPsmjxX2YRO`3$3^gf!;e0?L+*zlw85lP+f*A-`VA%;)E)S8FC9L;ydEnyVVY>{k_5TH5Oj%zB}1HA^&&LLxoAOEZxqgNODS0fKj@1=p+Sp$eB1((4qEn9^mt9j_N_mqMB3-<1a?&Eft@c@X)GxQh4v$5p+5*6)Cj3^@+;x3xf=70uNCC!`jwz;fo@ICQAoJ3b>ni~;Cr=*FvQpug(A-ai+lQky|<0%5YX6-Z)hE5gOrR)ob?BV^_gI*DDnBH<bW5(L?xO-(?%nsIA@ng)P9T51Yi2f>wAHfjplYKUM#8$S(i*_JRwyqaRwROctQlgKUBQuBs3H38L4&9pT@O#>iNywt2-m*GmBUU2nlR<CCDYF4#WZAlJ!3MWI0S9J-JF3oRf(;N_On&+n>Uz#i6e!*#J-eUSnO;n1F0|__WR%_rd*=mh6tETcFkOQ{$ni^ucw^y2K0%D`)gdR1^)&Ox0fVA~g6Oiy(%^IAVZ~?5EH8?eEfSvzpOgjV0wW;K1fV>RkWgssD)qWA8tGcERP%=|Dpl9lMYrxbQ02%c)by${PsX0?zOHCDEp$h8M#DQ$QYou^&(WgeS6`mTa+-jDk<_&FX0@~G-tpREp0O|0hCMr_x3pJxvQw4Z6k*(Na3Z0tCtC_r-$g19I@>27LHZ=$IsHq;m)ieOo@k>oOv|p*2tePsotl6uXy_(spnZ24wncN0lmYM@nNwYdLV@n(rh}Po8Dfev$=L64%gTFePv<juzl2k2XOH#G$!fmzU%4Ewol|2!ABKAaViIf9S#S@7q5>F(aXy()wkvf8F^+Yw<5>8d|G;a`=?}}(TWbWyp7F?{g2Sg|5Y&1O1*#wkx21w;w_eEaC)|6_snyXW}HnLSEbg!$3K7Q!%Z$LV*!Ywa*)3gQZmRpB^fchb&!@mxRdr)MbzX`deuOBzz-!qJoG6wUOC$y2_TF`krjV2xI9U<oow{Qp1D*S7~`Nu7ApgsI+>eA8!wYrCYZI;2k58W@@wLSc6<otI)jrZ^mmepxNcScKve-l#S-+*-Z*E7iR_3*Fpb!qTlg@3Ki;r>bZ*WjkC%uWAsRbr4a2^+L6yqd0C8vS<Yf&H&<hlX%nem-2zoGqu@nZ2!=i|rHZ38X1cvaPU17WvKi+Xcmrwf$xSFkxd^fi*VC5G*ocW6FRfsoSCH4h{4vY)l$;V-PGS0-#_yaeXgX&Uoh3H%sB+OR${rz!?vm>A;!JoJn)017|vLrUPd_aQ1@dfir7P)ZWN)qJl-16SXC=YYmuRYqYmM=iWk&Yi+b`YYnw0vU;L|Lsrjn*0X3m%R$d_(6byk`M}9%PS%`!;N$}*A2{W}+3oLvQ#7X>IFZ1JmJ?xcw45+>(Q?)^XVskWH>2gO2hMungu6m^T@7qsS5dV_odsIRab1nJZCxSWpo30L>(mZ9wS!L0>(q^tDO3YHac(zgs4qy9&8GhHOwF3QAjxvlfs@Xh+O`sTJu#H$qyuO4>xFu)|G=qjE5(DJ@xU1moavxvI&*5<3aeL*$G)(Aoh8*uIt{mw(>j}NdY!=niT%m|yH)Jh0$6#Ht)7|0enCO`tf#i;ln<Qwz?l!6<-iFqI2|~(ZG{KqIm>~w960&F$!AV&TM4$cSWej1VmV=3i{*rEEtXTxoZ7bHDbFdw)(4x|zOJ%rZ92)hkmI@<ZQHuKvCRhq=5?2Y?)9L19g%_2UE6r%)V%KXz*!HR?ZDa2oZ1HCc7(9ygbilP2^(xOj}-6FbmNTS#JOGPK_AbFT(;vxkmxz-z)2(ZZaB3K#z!ZflMbA8;OrN3&H9_zzW&PI`edIMa$0}0O|QQgN06@djAuQy-A688#OevVFIG?3eX)9`17|vOYP%0hW$%kFtUfW`!t__e1Kai)tPt^6bM@yoOk;lZtoKKvy{`C)`)c|6*05j7{w(pT;$NRHly1_gkM)Ny{Q7uT;p{CxA3DQo{>4S^+5ftV`DwAYphiJ1lpFu*qc}<W6LLMFM!CNfQNQYbLt<k4m)l61C;RdCz+U@)Tdrz;Ps_C{q0nb|-IK)pzRi!9aO9G$MK0_WuHLu2b|V8vIcNJ(`ov!1ntfm4VtA33YhW*Nq3=td!T<L^*7ZMB'),
 ('Pente de 72 pinos, 16 MB EDO', 'c-pO<OSUCBibdy=?P%zOgfy01*$8(JpZ^f*$gY`P;1F3+YgKw9<6(NXu^$o$c>n%)`Qu;Z*T4Sr$N7)>vzA&uKh{6~rL(u*?jH*Tvl+qM5d7-1Pa{z2r9WrT&pGhFN6;bovy1%F1!=S5^NW9;Uv7VWPar^?1LF}4k7#9KM4xRoE2uxG3=#Q#3v2O;w04NSk6z|q1A2VKeP5@C0`d`zS8!jWzJm1;?7fZd)#zT|q0eQ~=_{ST5}<lQ`w|)v8W9>18WC{5VhH_9=tSskuIrK1=aKZjr)T!@N^WM?S8_AOGv&*a`i{MsLIfd#=vGe{o-n?IL4-ksL4-lqFw6NQUc&qmW_`7}2@^N$x^L~dZ?nH+Zsr`X<YrE~D)mhLGPRcBKZRQoz6D4%d-s)eR?<*OLnRHD*KmC`TtrwzSVUMv*rhZ>*k8h~dwIg{ujD3dS?zif{dp35ykl<W)>ra;g~dXvGg5`9wGbB1B2w@m2m?+x7-vryQyEhk1Dmn~rg@ApDiu~`2Mo;04wyFD3Z@yRW(RU(GB{$$#@OI$iQJjo8H1CTh}k1d438*$4oAGR@1csnN5(`|VNHcK71mT()8TK3u~T)lcl3i9@`~O$MAq;oxsLgcddP#x)02(;s*}l+$&)dYG3qgDr+3CEV|0Ejik&6bD|#>h4}&pwr>^#nelSa3(Suod0lbN>i^+@0+mnqws+-B1$(u2oFt}A^zL;h$P%DIKg)ptmj|nqtfwJnL^;1n|jU%4fXM&}bQ>)tbNqd3M+3{7ipjKtI>O3n)Yoi;UZwoi1d9qy@H6}MEHzqg6;G}9W#$uhNaKv=R;N(4EaPl57;xWeDG->bX2P5)|9*i(Xw5qq#O_)49*;pW0c_I%c4<--Bz*sDUG3MsHd=Ue4BLM?*BLM?*BLSlxW6Vv1xsiZT#wcTSY6<u8BhvNtmyYN>`Z<5k-(S&Z*{APvx!`_d6wWVoblI>s1s~cNec(CEZ~1XP=hq`??JPUtx@cD?QXQCJMv>9~{QL(0I}G{joN-*V?+K3U28$<uULX0mlrSFIu`lJa0>z5zCEB=#ANbIJ;6y)q{~m6aqOX(H$LC`*H{=#!)a$_=kzCsRJPV%l?|a~~L~D(szw|%92WI9+o&y?mSatPF^t!2i^?G01$HL)0{lb06ZTR>f&q>}penjhfW_U_4O26>`OZItQ;eMZG{&n;`QTgjU-vK-N9KTP8w{kvC_xa)Ae){9fJKuPa*QjPiqc-o=LNv~oeBSd!hwoeFbiS|M${xRKN`3Xj5AD(uE5xs;dw2YZMo<c(^l3c@62Jc(x-SH(|CXOny$WuB`z2WaNtd7aaQ+hgyBD7?WTh$$%oN$Ib`Es^#UGJ`tA%L#>GOz`r_Uo^;l2z!=A7L%%qn<p+M)}r8YVB80}Ydx%&MBlC-AOnFuF2_2HP%EHQ08UTZ3&s^Ni*}3Q@)=W0Wz<nB_5MDuz?Hre6i$BKH|BR%Wp>i<Mbh!$c#y>iU}y#_k#>8hnEqCK}nQVWN>um{B~&#xV+EU??MI6vB+cnCdaphD%^P{lfSb>HJ!2h)9{r%HRQpcod>B8Uj+VMLT$Jk0^Xs<19b3j|c~J=Yf**-G!*uXhUP<ud$|$HSHc_ypGWs(;3ql(-|WkV_XbO-GmWY;+N02$l4#Q9!MEsWrUR(m=5z$2&NZ}p*5H;imj=};2KO<h^~$4F~)R_$(YHQ$(YF)^%!HiU>FFam`?q?aEq*&fryk*Rt5$x#w@W~sd;n+t1}JJGtBTB!e;}fE5y&n+Ec>Ebc^E01aa!);Q(p6y{5+cjm?^F)^xL`n=o*U9mZHc_#6>~h5HVnkXvLe)hwjUgpCYQvk4m+f^)Oh)$)MJtX)HJZo>M7;M|#vBc?K@d5ke#voWSIrZJ{5re7=LEMRihz7d0U<A?$55!ZSUX^4X1Q`Ha!JCW}Y7Q{l+DPs)Wah^i34R0-BgfYUHVKFX-G6!P@V+LdJWj6nPJ)-b^9kFEJ*9rVbO=0~c539_{noibq&fWbaaEq*^np0N@;bG7UAv{E5oHE8n!oOW1gg14p5W<5cCX6y>d5p1sb1`NyW-(?l2BvG|krvz^!XRoK0%@2;Bsd4R$e9^@aUrTV_g*#b=Xhm|fm19eLR3%Tqz6Ah3t_Y{rh3e@`$mkZbj?`c6Q(i-rfcTG7e&k~cs1JiY8u`re`{}%H8Xm`HYfP<^+k{9d~ygfmEuMH`%I3gKOXJ<13cOjE__Afa`fj3mmF6a0hW*F=^SM_A2uTISlu-1TEC}R!8g;kSMbfW`<rD9FiZs9tj;&9Go~{}JjR$-$Ot2h5yl8(U|PSvS+}MY3#1jiE=72v$Gt^e!Rx|y;|eaI&X33bV2oXS4(anS{w^-|-yZIBD%N<i#*;Oktg-qVV~i&}c)5ZFOFwZxw@<6AgR&0FIw<P^%essX#<JqqSMb{umNoco3d<UtNQGq$PNZ&+F_u*~V>V+pV>V&1HR3SFW+LhwF$f|?3<7)+vtToWpR=%|ISgjno$Tw7wKhkj-r5||zRc8XU~bX-!@P2CPE^l{)C9Jk02o4FO@0qV^br0U|19uzPM5~Fo&(cr+gETTSH<h-O)oZwR`41Tlv%-RJZ{X6r{^0CZQ>|QAluw?Gl8soPsb|LSmoQ3cjsi45tx@aim#&W(Ib(sqI;EX!o&H+fa$C<Uf}pFI;-3<hX-XktK3;XDVP1Rr^o(vF)EuWVPSz^uXpzQPJTr0WrwKoD0$y({4lOJ8<7<!N?t`A_-tpiIq(~Qoy`jT7dBH)IC8G=N@LCnPWi%|72NHGIV-r^2-vUS`>$c|gV;F>o56$`j2Vm>jF}!|=BzatGZ}-4CT7K8qKSz&SddkNF%!+gToO}nFqg#K8)b|#W_gU6OV(n{V$5R9VhnP5n!%X4WNpT5#$YZ9Uhu+PvSKcg$C$ZfV=jr=M3_rrI#D6aE{v%jGi}ZiV=7}RV=7~iyweTFn9to9(-;FQ82sA}lNX%R-95&bybb%dV+z(-!8t{Qh%lWo;xRVSOBf@J5yl8(hQ$nP1z`UPgHUB~I}zO4!R<s&(GG6sh7}NlF;-wBA`;xrJsC3@GZ~{EW2^x7QwXDsQN}1^)}0!9V~iER>T?H&5|a{PU|NDhi6^sb%&zqqV+HnR3~qbyTM<$u%q9#r5j@9cVId7Hf*>OjWQ2k&VbweT^kz+$N|>;a($^vj`vEPokd)RUt9h19zADETjI5ThTEc4Un$6pHll+mvoB3sAiB8??WHYr&Pju>uPCe17CoH*hPH&dY%_^`cJ+dTWVb?IGxjnM=UEo}@cf0)h=@VT*T+qnU0N{JXE`o3q=bk^#A}FrwF@EnJuXU96*_1QS1hTOBGcuFgKc4$kDF+{#@O^?m!YoNxa_@V)alP=kTV{0{yHgUa?jD~7{5v7WBeRSpGa0v%aVr_OlX07LPM*v3_txh0miehfFex%e)>~xFCY8sH!s9OgF^rp=$9+;v{J5n&ZqIm)GkG6o@~q}m)_E?zwmU5C#%ZDFhtmxn*Cvm<5-Y+ue$EI~Zyu+7Pd}kge-D!Pa3;?lD$mH!dOweEp$ufJ(YQOi@P2P>lJ;}VpQG{p(I@Z3jpKI-u~^}8Q+eDfJdU5A_A+T)uk^iW@-E@ANPL$xc}MW5_}a83<9ae~B;#f>Zt=K9Y0u?ONcO+GlIO8H-@hfvxS5R8WZdR)y9~O|drN#b*IiI>zh5>LzaV!;B5QTNMof9i<GS#;QF$ES@AV0fgmGKqJF=uOLmD%LpFM6jGejGYTVx|oDk6=$<2Qa>-#l)REnUgGj+L>*_X|ERU)xr`w&Xc)tis~&!fn;~ySp}e=I}ckk8|&hEsQ9;HF_W5RMI`$o$ndE!ouVD+3(~zZ(*AX$Bu08NrmKb{0!i&@x7Rn?}b*HZ{bue9>>pguM*NcPx((#E(y94Qh&fyZX?_GTHDBCnPa`20`sh_Uvn1Bu|n}IU}BBpF&?o>5z14Y;wezFtm$f(5>`!EHDT3+)jZ4kHMJ!yB#%db?U60BLO-(huHny5a;@R9qi1Ak9P>Q_rQ~D>7ewsWXPYq3vi<L|`|EshZS%-7dUEGla_9P8b93K0>wQ&I%lR!a8?iPLGL6-d=K;t1$Xdm-toKzVVM)T0ge3`USe7r)t0Q5Jgf$Y@NLcf(x4BuaO3&1FzARJO`LaxH=gYzhlD>ZREV~M<ny@rsX~NQkwLHtN2<l2$YjFMHQZ7I|f!D~|c6IB^>#C{RY~N~XX6=NvnRR_uhGnf_E6i$zS*<V&IjPL5o;6)*W#`(;ny_lZdg{O}tKD@oH_KYV))JN}(R^8^M)PI0gw;LE+Ktu|R!>+xVfBP1ccISBvUa0M!jgm~yh?9RO}J$Z%W^4UwV7(mmt|@zzs0Z#YbLDeS=Mf}nXqQUnh8r2)~TH^ELY;I2}=`}DYJZ8Pkpy#Ezh!cqnS#}mu2cIU)D-kJ7I0lvUa2GgtZgaX4YwfP^nhA-4%v4CTHOovoIwStCtmv49|2Ps|?R1;#kuaMoX+Sglxt_L&y?VOIXdbtlj7>VYP(S5>`)GIExyVwHv)BEK@D{vP`+;%X-SQElWJh+Kp~1CSR5$EJ;`+VGYZ2`A)Tugf$Y@NLVvr%~qCSS-a6qq2$Xlm69*ZluEv=r!?EL)U&MJ=$f!JVQIoz32S+lYX-0q)=F3_VeNzkyRi+++70-ag?qKk61@|w6iQrUpGGEejg7b3v8>&|RS`=HvyipHteUW@XHD0pAYs*nRTEZASnbnD=V4j9f#jqT*Vx!2C~=LA{eTkJ*ogg?xW+z7CzfUH1{^GA^@P<EmLx3kENeI5v@uH(mL#l^uuz%wU1PhP6C9Hg*VqEPq10GnmAIaVN)$Pe=~>opAPJILGhxkyr3p(t%i0a3STai!mL{x~uukHyVOhH&C*LWuU^n6#8?n6-*VwX4iR*dUp5@wr?1Z%w)@IgOiY{se;#sa2NMY6}%o?y8ag9A{DRGTGjyGah)@}^gjkv}}EUm;f_9+A-R!dmTv()uCNmwmmwS?6ZR&Sred=s;IWE?d)N4|Tu=cmt}EyCYM7IGl}RyNY+X6MK>S8pxZITkuJyfWLn=E$<<HAlW#ll6C3E0r3`^jWE+3@QSse~gq$t!rR6#ax-So2O!%o7W^PNmwIcjnD4Zhvl+#a4cb=elV`Zk-%5ux*z7X#&!Rgo@MPOY7eVWyB(>~7eE3d^Jl`>gs+}&Z7E7>nWYI!6V^&tu%*+mtS!X`H?xq<7<~bxk=5u6AmOJ*UjVrkj%95r_K#<5zk|4Zjs5|mcFf<*Kh4=1H9V><lxn@Q_+=e=o~r?0$X$iC(paC8##k$m#<1J0aZNNnu^_{8J(_C5!oTQcV3VLmFXIF-qnCkH1jka>4@zoWji2;`P+<mH!fy$`C;aaD)=o}XuIN$WF*2(sEJ;|fT+6Vm<(iUQtIQfb5A>9%(es$FT+#EG<6$+*t(hZX!JO?dCm<<^`6J=agg-ssS~Ki#Fn=bjnX#^_MgKM3GWwe4r&cWanl#ZE_HP@Ft^GqHM~yzsg#C*?&AfNtLvykkeH!GWIF_}4b0sY70Eb2skR|+;@OQ%Bo^Ng9+zEdtto>=u<vOIn{!Qw{hQN<uS<8idn;QKbB%syk=V(b-HDOiHvX)D0!a6g2u>V>Ueogo-;Wy9sZRZkxOIR&o^@N2tv>KMRTnft-eIHac)ad&lN2MyUR*zi_A6fjujy&&U2<NLt4@$*ryj{=TL}N)b#+LgC_FpBrijnY#<@?<_9SMIV{E@Iu!+^+oO9mV5*6ArckE~OBO)UsljUJq8!cxz&mP<8ZX~H@KW7}g*_$%SBPd?$px7G}4M$BIce|?I#d{^R9qo;)oT*tDOOHb~8WStE7$lA<08w{J8J9?J2T&pl^6=p%UW6#oChTHb__>OG*dZ*J8ti+s?BWu378|v3TyMOw>_1{7u;kW#PQ~wjPGww)#efz&X=eu`t{%Pki7}0S$n*G9gf1_G3<`k^`iTwYQ^Wo^#pAK!dj+R$9xp(B#rm}vb;QwFx?f%ct_mA`&SK}Q2)BJgYuwNNvckXd{(5~6}KCHX9T5=Wt*WPN_x}Mkk#PNdX2wU=VBy`WaWO8@2d$j5CD3VpJWc=;fXNV=-GWRW<#w~FLf>mGa9CW$^DD^Ubs*TSTeAadpAxE)D>}Uj8!dwY+C(NBQ?TQ3>GO^W9J>6*HiU51nv5gPzUyV(LPJ88)X}eJ(z8;y75%a{;m{}8M&6&$GYr?DvvnI@zFrNzCz}&7m?TC$fAk)}`2eKVI0wLv~#+E>kWlZr6aeKn-39~0mNtjR7X<*uJw?z`BBuq(|BVmr5Y5UxwMk03VX{Wu>ip;TNOCU@HHTDF8EN9xLx5)Kp=1iC~VQRvBic<sAcEBx~Fg0On!dwY+<xJcA7P+~x&kkf78|}1{hr1(l*VxeqvYcrf;g+2+cf#Dvyo$mCvpzMffobi~Ra6t(G#6%GNvx4sYizFrS<bX}sMZl1?X;67H~sAP%KYqB&CzwuZbmXo-lqCKV*d!p>3LY<Rn{GQ2%Ro7e3dP~%I*4JCs)}LW=ohoVLrvRj_G3I?Mf<$%$_iN!ju|2`m`!J)Ajk55nBkgvzZqgke`jP8kr+uj-2WK_Q^<?BVmq&ITPkngBzIE@?9af$eamtCd|9S$1yc$TFZCbTxz1Ox~Pk~?nQ0XSHfI5(^@{{bux1$%#|>A!hA|~19SSnWy8#!F!zoPZxHCIvE$9jj7*u<@?AZzW1IM*vByq3y+?^z6K2hs*7D(nWM)m6HDR`d`Bd=+=62oi6K2!c76-B&`{LmAHTK_Wtw&~$k!_3_u@g@_-3y7?6Q(3g$(hy;ArF+9k}xG<j)eJCz6PfIO9LZe4vk&TUzwlD>~DPhG%Lyf;KFmn{W+_VT;<rYJq+4a*VrEhvivHo<wI3+Y+D1F#wIn8B}`42nlr8C!+tt5HDPMPTnY23BMVGx`PxdDOJhS8$aZY}f{&-h&M%PVOl$ejWhnN5X{TK$F*h?2j3#D(>UsjxTE1SG*$Xp!NtiWZ)|_cAU#|(XYV6wr*^d2T5QeF-LCguxq|EL9K*xx!V%kZiAZAOLJz@5Y>EhQIlQ4V2><Lp6=2IyXnAY;4Bbe{*@}K_!##cJN'),
 ('SRAM 62256 no testador de SRAM', 'c-oCsNp|ZX5WGv)SwIiaoFy-dM6&LGgkQ}h@Yf>N^D`7psi$gxeTC1DaDIG$`XU`M#L%`8+mkcrz76T~BPYgZ1%v~S3v2*>U_kPljjh2HK%AKqYkDbDps*YyVV#ziDj);kOcme>6!mw~i=_dQ8V3yvmBtY#Ft4Nrz>jJXhDBx%#O}x|FqY<7xt-2jY8o!SIv~x1Jbh$xzO1YyQBDeC5?kQ@XpkaE#A=<Ql{*Gt85n+WsrihgIHw4h@C6HrVx?db@Llq9ZaJ|6idA4j%s~_X4BtD;Qp2Rx`*<9Z;A@ei;f1r;((bq$GS*gmg(Ag?P>s1(4{v8JSRL+(dx=~Kc_t3IH1~aI*8H<^EZ!BR)^jq-U6RF$fS@DR3z9~CQN_^0TzWTp(b0qv5ASV=L+`tOsPBhVtYrx0cyZM67E;wWL3GIOyf~Cc+I&-L-i&O6HWiUte$r8-B;{F2{b<!vq}r*gnmSaqKm#(8U1E_+eA5)5c~K@*^RfsnaxmGI<q0jj`T%7QFQqG88?<T&a>-Itd8Z1HRt-dtsrC@p?kebd^|foGDlB<BP+)W%`@7Xu&}qyX4F*L_(M`6;fI<sY>NzKUumDQsrmOlr^r0*`%vId-d|0Z=X9E$jLkRIfCiu<k7#UBBS+?tmZ!Hitsm7x`b+;c=Jq~+!`vJc>r{)lxd&xy}x*+RwCiVID|740A#l~8=v#MIZ#ZnORIyro@F_=#E3DVes0{QI|GiJ5DUmWsmkOw}X5_zbxZ_*L`Ga=o3)1fwtr$7gUq)7t#DdcrQsC>J8o7U-JnEDtFUQE`OuhQlu{u_!8X6V-@GxK>Tg<fkqx_L6<H+LJfxeG}D=q^n2U)}xw2g3@|H2')]
def abre_demo(x): import zlib,base64; return json.loads(zlib.decompress(base64.b85decode(x)))
# ------------------------------------------------------------------ fonte do LCD (colunas, bit 0 em cima)
_F='''0000000000 00005f0000 0007000700 147f147f14 242a7f2a12 2313086462 3649562050 0008070300 001c224100 0041221c00 2a1c7f1c2a 08083e0808 0080703000 0808080808 0000606000 2010080402
3e5149453e 00427f4000 7249494946 2141494d33 1814127f10 2745454539 3c4a494931 4121110907 3649494936 464949291e 0000140000 0040340000 0008142241 1414141414 0041221408 0201590906
3e415d594e 7c1211127c 7f49494936 3e41414122 7f4141413e 7f49494941 7f09090901 3e41415173 7f0808087f 00417f4100 2040413f01 7f08142241 7f40404040 7f021c027f 7f0408107f 3e4141413e
7f09090906 3e4151215e 7f09192946 2649494932 03017f0103 3f4040403f 1f2040201f 3f4038403f 6314081463 0304780403 6159494d43 007f414141 0204081020 004141417f 0402010204 4040404040
0003070800 2054547840 7f28444438 3844444428 384444287f 3854545418 00087e0902 18a4a49c78 7f08040478 00447d4000 2040403d00 7f10284400 00417f4000 7c04780478 7c08040478 3844444438
fc18242418 18242418fc 7c08040408 4854545424 04043f4424 3c4040207c 1c2040201c 3c4030403c 4428102844 4c9090907c 4464544c44 0008364100 0000770000 0041360800 08082a1c08 081c2a0808'''.split()
FONTE={32+i:bytes.fromhex(x) for i,x in enumerate(_F)}; FONTE[0xb0]=b'\x08'*5
# simbolos proprios no lugar dos graficos do aparelho
def _b(n): return bytes([(0xff<<(7-n))&0xff]*5)
SIMB={1:[_b(i) for i in range(6)]+[bytes.fromhex('04067f0604'),bytes.fromhex('1020100804')],
 2:[bytes.fromhex(x) for x in('00007f0000','0204081020','0808080808','2010080402','00007f0000','1030ff3010','04067f0604','1020100804')]}
COR=dict(fundo='#1d2229',cartao='#272e37',borda='#3a444f',texto='#e8edf2',fraco='#93a1b0',verde='#3fb950',verm='#f0524f',amar='#e3b341',azul='#4c9be8',lcd='#a9c93a',apag='#9cbb33',ponto='#1f2a0c')
ETAPAS=[(0x10,'BASIC'),(0x21,'Voltage Cycling'),(0x22,'Page Mode'),(0x23,'Voltage Bounce'),(0x24,'March'),(0x25,'Rel. Refresh'),(0x26,'Rel. Spikes'),(0x27,'Chip-Heat'),(0x28,'Final Test'),(0x30,'SINGLE BIT'),(0x40,'AUTO-LOOP')]
ETAPAS_SRAM=[(0x10,'BASIC'),(0x20,'Retenção a 2,0 V'),(0x21,'Menor tensão'),(0x28,'Final Test')]
PULAR=[(0x0b,'BASIC'),(0x0c,'Voltage Cycling'),(0x0d,'Page Mode'),(0x0e,'Voltage Bounce'),(0x0f,'March Up/Down'),(0x10,'Relative Refresh'),(0x11,'Relative Spikes'),(0x12,'Chip-Heat'),(0x13,'Final Test')]
def app(argv=()):
    global IDIOMA
    import tkinter as tk
    from tkinter import ttk,messagebox,filedialog
    try:
        import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception: pass
    DADOS=os.path.join(PASTA,'dados')
    try: os.makedirs(DADOS,exist_ok=True); open(os.path.join(DADOS,'.t'),'w').close(); os.remove(os.path.join(DADOS,'.t'))
    except OSError: DADOS=os.path.join(os.path.expanduser('~'),'SIMCHECK Link'); os.makedirs(DADOS,exist_ok=True)
    ARQ=os.path.join(DADOS,'registro_simcheck.json'); CFG=os.path.join(DADOS,'config.json')
    def le(f,p):
        try: return json.load(open(f,encoding='utf-8'))
        except Exception: return p
    def grava(f,o):
        t=f+'.tmp'
        with open(t,'w',encoding='utf-8') as h: json.dump(o,h,ensure_ascii=False,indent=1)
        os.replace(t,f)
    cfg=dict(porta='',nome='',etiqueta='',idioma='auto'); cfg.update(le(CFG,{})); reg=le(ARQ,[])
    IDIOMA=cfg['idioma'] if cfg['idioma'] in('pt','en') else idioma_sistema(); DATA='%d/%m/%Y %H:%M' if IDIOMA=='pt' else '%Y-%m-%d %H:%M'
    R=tk.Tk(); R.novo=None; R.title('SIMCHECK Link %s - Tabajara Labs'%VERSAO); R.configure(bg=COR['fundo']); R.minsize(1120,680)
    esc=max(1.0,R.winfo_fpixels('1i')/96.0); fam='Segoe UI' if sys.platform=='win32' else 'DejaVu Sans'; mono='Consolas' if sys.platform=='win32' else 'DejaVu Sans Mono'
    F=lambda n,*e:(fam,n)+e
    st=ttk.Style(); st.theme_use('clam')
    st.configure('.',background=COR['fundo'],foreground=COR['texto'],font=F(10),bordercolor=COR['borda'],lightcolor=COR['borda'],darkcolor=COR['borda'],fieldbackground='#171b20',troughcolor=COR['fundo'],arrowcolor=COR['texto'],insertcolor=COR['texto'])
    st.configure('TNotebook',background=COR['fundo'],borderwidth=0); st.configure('TNotebook.Tab',padding=(16,7),background=COR['fundo'],foreground=COR['fraco'])
    st.map('TNotebook.Tab',expand=[('selected',(0,0,0,0))],padding=[('selected',(16,7))],background=[('selected',COR['cartao'])],foreground=[('selected',COR['texto'])])
    st.configure('C.TFrame',background=COR['cartao']); st.configure('C.TLabel',background=COR['cartao']); st.configure('CF.TLabel',background=COR['cartao'],foreground=COR['fraco'],font=F(9)); st.configure('CV.TLabel',background=COR['cartao'],font=F(12,'bold')); st.configure('F.TLabel',foreground=COR['fraco'])
    st.configure('TButton',background='#33404d',foreground=COR['texto'],padding=(12,6)); st.map('TButton',background=[('disabled','#232a32'),('active','#42525f')],foreground=[('disabled','#5f6b77')])
    st.configure('TCheckbutton',background=COR['cartao']); st.map('TCheckbutton',background=[('active',COR['cartao'])],indicatorbackground=[('selected',COR['verde']),('!selected','#171b20')],indicatorforeground=[('selected','#ffffff'),('!selected','#171b20')])
    st.configure('TScrollbar',background='#33404d',troughcolor='#171b20',bordercolor=COR['fundo'],arrowcolor=COR['fraco']); st.map('TScrollbar',background=[('disabled','#232a32'),('active','#42525f')])
    st.map('TCombobox',fieldbackground=[('readonly','#171b20')],foreground=[('readonly',COR['texto'])],selectbackground=[('readonly','#171b20')],selectforeground=[('readonly',COR['texto'])]); R.option_add('*TCombobox*Listbox.background','#171b20'); R.option_add('*TCombobox*Listbox.foreground',COR['texto'])
    st.configure('Treeview',background='#171b20',fieldbackground='#171b20',foreground=COR['texto'],rowheight=int(25*esc)); st.configure('Treeview.Heading',background=COR['cartao'],foreground=COR['fraco'],font=F(9,'bold')); st.map('Treeview',background=[('selected','#34506b')])
    fila=queue.Queue(); E=dict(lig=None,ativo=False,gravando=False)
    dec=Decodificador(); pend=set()
    # ---------------------------------------------------------------- barra de cima
    top=ttk.Frame(R,padding=(14,10,14,6)); top.pack(fill='x')
    ttk.Label(top,text='SIMCHECK Link',font=F(16,'bold')).pack(side='left'); ttk.Label(top,text='  Tabajara Labs',style='F.TLabel').pack(side='left',pady=(6,0))
    bdemo=ttk.Button(top,text=T('Demonstração')); bdemo.pack(side='right')
    bcon=ttk.Button(top,text=T('Conectar')); bcon.pack(side='right',padx=6)
    vporta=tk.StringVar(value=cfg['porta']); cb=ttk.Combobox(top,textvariable=vporta,width=26,state='readonly'); cb.pack(side='right'); ttk.Label(top,text=T('Porta: '),style='F.TLabel').pack(side='right')
    rod=ttk.Frame(R,padding=(14,4,14,8)); rod.pack(side='bottom',fill='x')
    bola=tk.Canvas(rod,width=14,height=14,bg=COR['fundo'],highlightthickness=0); bola.pack(side='left'); luz=bola.create_oval(2,2,12,12,fill='#55606b',outline='')
    vst=tk.StringVar(value=T('Desconectado')); ttk.Label(rod,textvariable=vst).pack(side='left',padx=8)
    LIN=(('auto',T('automático (%s)')%{'pt':'português','en':'English'}[idioma_sistema()]),('pt','Português'),('en','English'))
    cl2=ttk.Combobox(rod,values=[x[1] for x in LIN],state='readonly',width=22); cl2.set(dict(LIN).get(cfg['idioma'],LIN[0][1])); cl2.pack(side='right'); ttk.Label(rod,text=T('Idioma: '),style='F.TLabel').pack(side='right',padx=(12,0))
    def lingua(*_):
        n=LIN[cl2.current()][0]
        if n==cfg['idioma']: return
        if E['lig'] and not E.get('demo') and dec.fase: aviso(T('Há um teste em andamento. Aperte ESC e troque o idioma depois.')); cl2.set(dict(LIN)[cfg['idioma']]); return
        if not libera(): cl2.set(dict(LIN)[cfg['idioma']]); return
        cfg['idioma']=n; R.novo=['--conecta'] if E['lig'] and not E.get('demo') else []; R.novo+=['--geo',R.geometry()]; sai()
    cl2.bind('<<ComboboxSelected>>',lingua)
    vav=tk.StringVar(); ttk.Label(rod,textvariable=vav,foreground=COR['amar']).pack(side='right')
    def aviso(t,ms=7000):
        vav.set(t); x=t; R.after(ms,lambda: vav.get()==x and vav.set(''))
    nb=ttk.Notebook(R); nb.pack(fill='both',expand=True,padx=12)
    def cartao(pai,titulo=None,**k):
        f=ttk.Frame(pai,style='C.TFrame',padding=12)
        if titulo: ttk.Label(f,text=titulo,style='CF.TLabel').pack(anchor='w',pady=(0,6))
        return f
    # ---------------------------------------------------------------- PAINEL
    P=ttk.Frame(nb,padding=(0,10)); nb.add(P,text=T('Painel')); P.columnconfigure(0,weight=3); P.columnconfigure(1,weight=2); P.rowconfigure(0,weight=1)
    esq=ttk.Frame(P); esq.grid(row=0,column=0,sticky='nsew',padx=(0,10)); dr=ttk.Frame(P); dr.grid(row=0,column=1,sticky='nsew')
    px=max(4,int(round(6*esc))); LW=16*6*px+px*5; LH=px*24
    cl=cartao(esq); cl.pack(fill='x')
    lc=tk.Canvas(cl,width=LW,height=LH,bg=COR['lcd'],highlightthickness=max(4,px),highlightbackground='#0d1013'); lc.pack()
    dots=[]; atual=[None]*32
    for i in range(32):
        x0=px*3+(i%16)*6*px; y0=px*3+(i//16)*10*px; dots.append([[lc.create_rectangle(x0+c*px,y0+l*px,x0+c*px+px-1,y0+l*px+px-1,fill=COR['apag'],outline='') for l in range(8)] for c in range(5)])
    def pinta():
        for i in range(32):
            c=dec.lcd[i]; k=(c,dec.cgram if c<8 else 0)
            if atual[i]==k: continue
            v=atual[i]; atual[i]=k; g=lambda q: bytes(5) if q is None else (SIMB[q[1]][q[0]] if q[0]<8 else FONTE.get(q[0],bytes([0x7f]*5)))
            a,b=g(v),g(k)
            for col in range(5):
                d=a[col]^b[col]
                for l in range(8):
                    if d>>l&1: lc.itemconfig(dots[i][col][l],fill=COR['ponto'] if b[col]>>l&1 else COR['apag'])
    bts=ttk.Frame(cl,style='C.TFrame'); bts.pack(fill='x',pady=(12,0)); rot={}
    def tecla(n):
        if E['lig']: E['lig'].tecla(n)
        else: aviso(T('Conecte primeiro, ou veja a demonstração.'))
    for j,(n,t) in enumerate(((0,'ESC'),(1,'F1'),(2,'F2'),(3,'F3'))):
        bts.columnconfigure(j,weight=1,uniform='b'); f=tk.Frame(bts,bg='#33404d',cursor='hand2',highlightthickness=1,highlightbackground=COR['borda']); f.grid(row=0,column=j,sticky='nsew',padx=4)
        a=tk.Label(f,text=t,bg='#33404d',fg=COR['texto'],font=F(14,'bold')); a.pack(pady=(8,0)); b=tk.Label(f,text=' ',bg='#33404d',fg=COR['amar'],font=F(9)); b.pack(pady=(0,8)); rot[n]=b
        for w in(f,a,b):
            w.bind('<Button-1>',lambda e,n=n,f=f,a=a,b=b:([x.configure(bg='#4b6072') for x in(f,a,b)],tecla(n))); w.bind('<ButtonRelease-1>',lambda e,f=f,a=a,b=b:[x.configure(bg='#33404d') for x in(f,a,b)])
    def rotulos():
        t=''.join(dec.tela()); L={0:T('volta ao início')}; l1,l2=dec.tela()
        for lin in(l1,l2):
            for m in re.finditer(r'(ESC|F[123])=(.*?)(?=\s+(?:ESC|F[123])=|\s*$)',lin): L[{'E':0}.get(m[1][0],int(m[1][1]) if m[1][0]=='F' else 0)]=m[2].strip()
        if dec.fase==0 and 'F1=BASIC' in t: L.setdefault(2,'setup'); L.setdefault(3,'demo')
        for n in rot: rot[n].configure(text=L.get(n,' ') or ' ')
    cm=cartao(esq); vmt=tk.StringVar(value=T('CHIPS / BITS')); ttk.Label(cm,textvariable=vmt,style='CF.TLabel').pack(anchor='w',pady=(0,6)); cm.pack(fill='both',expand=True,pady=(10,0))
    mp=tk.Canvas(cm,bg=COR['cartao'],highlightthickness=0,height=int(120*esc)); mp.pack(fill='both',expand=True)
    E['opc']=0
    def mapa(*_):
        mp.delete('all'); W=max(mp.winfo_width(),300); H=max(mp.winfo_height(),90); pisca=int(time.time()*3)%2; m=montagem(dec,E['opc'])
        cores={'ok':COR['verde'],'F':COR['verm'],'?':COR['amar'] if pisca else '#8a6d24','.':'#4f6f8c'}; cor=lambda v: cores.get(v,'#39434e')
        vmt.set(T({'72':'PENTE DE 72 PINOS','30':'PENTE DE 30 PINOS','chip':'CHIP' if not(m and m.get('sram')) else 'SRAM','chips':'CHIPS NO ADAPTADOR'}.get(m and m['tipo'],'CHIPS / BITS')) if not(m and m.get('dimm')) else dec.info.get('tipo',''))
        def chip(x,y,X,Y,c,nome=None):
            v=estado(dec,c); k=cor(v); n=len(c['bits']); w=X-x; h=Y-y
            mp.create_rectangle(x,y,X,Y,fill='#171b20',outline=k,width=2); w>46*esc and mp.create_oval(x+5,y+5,x+9,y+9,fill=k,outline='')
            f=8 if w>46*esc else 7; mp.create_text((x+X)/2,y+11*esc,text=nome or c['nome'],fill=COR['texto'],font=F(f,'bold'))
            if h>50*esc and w>50*esc and c['ex'] and not nome: mp.create_text((x+X)/2,y+23*esc,text=c['ex'],fill=COR['fraco'],font=F(7))
            vs=''
            if isinstance(c['bits'][0],tuple): vs=max((dec.vbyte.get((b[0],b[1]),'') for b in c['bits']),key=lambda z:(len(z),z))
            elif n==1: vs=dec.chipvel.get(c['bits'][0],'')
            cel=max(7,min(13,h*.16)); Z=Y-cel-5 if n>1 else Y; z=y+(30 if h>50*esc and c['ex'] and not nome and w>50*esc else 18)*esc
            mp.create_text((x+X)/2,(z+Z)/2-(5*esc if vs else 0),text={'ok':'✓','F':'F','?':'?','.':'•'}.get(v,''),fill=k,font=F(14 if h>60*esc else 11,'bold'))
            if vs: mp.create_text((x+X)/2,Z-8*esc,text=vs.strip(),fill=COR['texto'],font=F(7))
            if n>1:
                q=(w-8)/n
                for j,b in enumerate(c['bits']): mp.create_rectangle(x+4+j*q+.5,Y-cel-3,x+4+(j+1)*q-.5,Y-4,fill=cor(estado(dec,c,b)),outline='')
        def texto(x,y,t,**k): return mp.create_text(x,y,text=t,**{**dict(fill=COR['fraco'],font=F(9),anchor='w'),**k})
        fi=ficha(dec,E['opc'],m) if m else []; tipo=m and m['tipo']; nota=''
        if m and m['certeza']=='deduzido': nota=T('O SIMCHECK não conta os chips: composição deduzida pelo tamanho.')+(' '+T('Clique para ver a outra (%d de %d).')%(E['opc']%m['opcoes']+1,m['opcoes']) if m['opcoes']>1 else '')
        elif m and m['certeza']=='aparelho': nota=T('Composição informada pelo próprio SIMCHECK.')
        elif m and m['certeza']=='bytes': nota=T('A estrutura (bancos e chips) aparece no fim do BASIC TEST.')
        mp.configure(cursor='hand2' if m and m['opcoes']>1 else '')
        if tipo in('72','30','chip'):
            G=W*.63; hn=18*esc if nota else 4; x,X,y=6,G-10,6; Y=H-hn-4
            if nota: texto(6,H-9*esc,nota,font=F(8))
            ly=8*esc; passo=min(33*esc,(H-hn-6)/max(7,len(fi)))          # ficha a direita
            um=passo<26*esc
            for a,b in fi:
                if um: texto(G+4,ly+4,a+':',font=F(8)); texto(G+4+78*esc,ly+4,b,fill=COR['texto'],font=F(8,'bold'),width=W-G-84*esc)
                else: texto(G+4,ly,a,font=F(8)); texto(G+4,ly+13*esc,b,fill=COR['texto'],font=F(9,'bold'))
                ly+=passo
            if not fi: texto(G+4,ly+4,T('As informações aparecem durante o teste.'),width=W-G-10,anchor='nw')
        if tipo in('72','30'):
            h=min(Y-y,(190 if len(m['linhas'])>1 or tipo=='72' else 130)*esc); Y=y+h; ruins=set(pinos_ruins(dec)) if tipo=='72' else set(); rot=16*esc if ruins else 0; Yb=Y-rot; cc=9*esc
            mp.create_rectangle(x,y,X,Yb-cc,fill='#17352a',outline=COR['verm'] if dec.erro or ruins else '#2f6b50',width=2)
            np=72 if tipo=='72' else 30; q=(X-x-16)/np
            for i in range(np):
                a=x+8+i*q+(4 if tipo=='72' and i>35 else -4 if tipo=='72' else 0); r=i+1 in ruins; mp.create_rectangle(a+q*.15,Yb-cc+1,a+q*.85,Yb,fill=COR['verm'] if r else '#b9973f',outline='')
            if ruins: texto((x+X)/2,Yb+9*esc,T('Pinos com defeito: ')+', '.join(map(str,sorted(ruins))),fill=COR['verm'],anchor='center',font=F(9,'bold'))
            nl=len(m['linhas']); lh=(Yb-cc-y-8)/nl
            for j,(b,K) in enumerate(m['linhas']):
                lm=16*esc if b else 0; yy=y+5+j*lh
                if b: mp.create_text(x+11*esc,yy+lh/2,text=T('Banco %d')%b,angle=90,fill='#8fc7ab',font=F(8,'bold'))
                w=(X-x-12-lm)/max(len(K),4); cw=min(w,120*esc); sob=(X-x-12-lm-cw*len(K))/2
                for i,c in enumerate(K): chip(x+6+lm+sob+i*cw+2,yy+1,x+6+lm+sob+(i+1)*cw-3,yy+lh-5,c)
        elif tipo=='chip':
            c=m['linhas'][0][1][0]; n=len(c['bits']); v=estado(dec,c); k=cor(v); np,sig=(m['pinos'],m['sig']) if m.get('sram') else DIP.get(c['ex'],(0,{})) if not m['zip'] else (0,{}); np=np or 18; h=min(Y-y,170*esc); Y=y+h; w=min(X-x,np/2*34*esc); cx=(x+X)/2; x,X=cx-w/2,cx+w/2; ph=22*esc; q=w/(np/2)
            for p in range(np):
                a=p if p<np//2 else np-1-p; px0=x+a*q+q*.28; py=(Y-ph,Y) if p<np//2 else (y,y+ph); r=p+1 in sig
                mp.create_rectangle(px0,py[0]+4,px0+q*.44,py[1]-4,fill='#c7d0d8' if not r else k,outline=''); 
                if r: texto(px0+q*.22,Y-ph-9*esc if p<np//2 else y+ph+9*esc,sig[p+1],fill=COR['texto'],font=F(7),anchor='center')
            mp.create_rectangle(x,y+ph-4,X,Y-ph+4,outline=k,width=2); mp.tag_lower(mp.create_rectangle(x,y+ph-4,X,Y-ph+4,fill='#171b20',outline=''))
            mp.create_arc(x-9*esc,(y+Y)/2-9*esc,x+9*esc,(y+Y)/2+9*esc,start=270,extent=180,fill=COR['cartao'],outline=k,width=2)
            mp.create_text(cx,(y+Y)/2-(14*esc if n>1 else 8*esc),text=' '.join(z for z in(c['nome'] or T('1 chip'),c['ex'] and '('+c['ex']+')') if z),fill=COR['texto'],font=F(12,'bold'))
            if n==1: mp.create_text(cx,(y+Y)/2+12*esc,text=({'ok':'✓','F':'F','?':'?','.':'•'}.get(v,'')+'  '+dec.chipvel.get(0,'')).strip(),fill=k,font=F(13,'bold'))
            else:
                cw=min(44*esc,(w-30*esc)/n)
                for i,b in enumerate(c['bits']):
                    a=cx-n*cw/2+i*cw; s=estado(dec,c,b); mp.create_rectangle(a+2,(y+Y)/2+1,a+cw-2,(y+Y)/2+20*esc,fill='#171b20',outline=cor(s),width=2); mp.create_text(a+cw/2,(y+Y)/2+10*esc,text='D%d %s'%(i+(0 if m.get('sram') else 1),{'ok':'✓','F':'F','?':'?','.':'•'}.get(s,'')),fill=cor(s),font=F(8,'bold'))
                vs=[dec.chipvel.get(b,'') for b in c['bits']]
                if any(vs): texto(cx,(y+Y)/2+29*esc,'  '.join(z.strip() or '-' for z in vs),anchor='center',font=F(7),fill=COR['texto'])
        else:
            K=m['linhas'][0][1] if m else [dict(nome='',ex='',bits=[i]) for i in range(max(9,max(dec.bits,default=0)+1))]; n=max(len(K),9); w=W/n; h=min(H-38*esc,190*esc)
            for i in range(n):
                c=K[i] if i<len(K) else None; v=estado(dec,c) if c else None; k=cor(v); a=i*w+5; X=(i+1)*w-5
                mp.create_rectangle(a,8,X,8+h,fill='#171b20',outline=k,width=2); mp.create_arc((a+X)/2-8,0,(a+X)/2+8,16,start=180,extent=180,fill=COR['cartao'],outline=k,width=2)
                if c and v: mp.create_text((a+X)/2,8+h*.2,text=c['nome'],fill=COR['texto'],font=F(8,'bold')); mp.create_text((a+X)/2,8+h*.34,text=c['ex'],fill=COR['fraco'],font=F(7))
                mp.create_text((a+X)/2,8+h*.56,text={'ok':'✓','F':'F','?':'?','.':'•'}.get(v,''),fill=k,font=F(18,'bold')); mp.create_text((a+X)/2,8+h*.82,text=dec.chipvel.get(i,''),fill=COR['texto'],font=F(8))
                mp.create_text((a+X)/2,8+h+10*esc,text=str(i+1) if i<8 else '9 (P)',fill=COR['fraco'],font=F(9))
            if fi: texto(W/2,8+h+25*esc,'   ·   '.join(a+': '+b for a,b in fi),anchor='center',font=F(8))
    def troca(*_):
        m=montagem(dec,0)
        if m and m['opcoes']>1: E['opc']=(E['opc']+1)%m['opcoes']; mapa(); ens.fichas()
    mp.bind('<Button-1>',troca)
    mp.bind('<Configure>',mapa)
    res=tk.Label(dr,text=T('Aguardando'),bg='#39434e',fg='white',font=F(17,'bold'),pady=12); res.pack(fill='x'); det=tk.Label(dr,text='',bg=COR['fundo'],fg=COR['fraco'],font=F(9),wraplength=int(360*esc),justify='left'); det.pack(anchor='w',pady=(4,6))
    def mostra(r=None,parcial=False):
        if r is None: res.configure(text=T('Aguardando'),bg='#39434e'); det.configure(text=''); return
        x=resultado(r); cor={'OK':COR['verde'],'DEFEITO':COR['verm']}.get(x,'#39434e')
        t={'OK':T('PASSOU'),'DEFEITO':T('DEFEITO')}.get(x,T('TESTANDO...') if parcial else T('INTERROMPIDO'))
        if x=='OK' and r.get('curto'): t=T('PASSOU (TESTE PARCIAL)'); cor='#9a7417'
        elif x=='OK' and parcial: t=T('BASIC OK, continua...') if r['ext']!='OK' else T('PASSOU')
        if x=='DEFEITO' and r['falhas']: um=(montagem(dec) or {}).get('tipo')=='chips'; t=T('DEFEITO: ')+(T('chip ' if um else 'bit ') if len(r['falhas'])==1 else T('chips ' if um else 'bits '))+', '.join(map(str,sorted(r['falhas'])))
        res.configure(text=t,bg=cor if not(parcial and x=='INTERROMPIDO') else COR['azul']); det.configure(text=defeito(r))
    cd=cartao(dr); cd.pack(fill='x'); val={}
    for i,(k,t) in enumerate((('fase',T('Fase')),('tipo',T('Módulo')),('tam',T('Tamanho')),('vel',T('Velocidade')),('volts',T('Tensão de teste')),('tempo',T('Tempo')),('rr','Rel. Refresh'),('rs','Rel. Spikes'),('loop',T('Voltas do loop')),('soft',T('Soft errors')))):
        cd.columnconfigure(i%2,weight=1,uniform='v'); f=ttk.Frame(cd,style='C.TFrame'); f.grid(row=i//2,column=i%2,sticky='w',pady=3); ttk.Label(f,text=t,style='CF.TLabel').pack(anchor='w'); val[k]=tk.StringVar(value='-'); ttk.Label(f,textvariable=val[k],style='CV.TLabel').pack(anchor='w')
    ce=cartao(dr,T('ETAPAS')); ce.pack(fill='both',expand=True,pady=(10,0)); etl={}; gr=ttk.Frame(ce,style='C.TFrame'); gr.pack(fill='both',expand=True)
    for i,(c,t) in enumerate(ETAPAS): gr.columnconfigure(i%2,weight=1,uniform='e'); l=ttk.Label(gr,text='○  '+t,style='C.TLabel',foreground=COR['fraco']); l.grid(row=i//2,column=i%2,sticky='w',pady=2); etl[i]=l
    feitas=set()
    def etapas():
        E7=ETAPAS_SRAM if dec.tipo=='7' else ETAPAS; f=0x10 if dec.fase==0x1f else dec.fase
        for i,l in etl.items():
            if i>=len(E7): l.configure(text=''); continue
            c,t=E7[i]; t=T(t)
            if c in feitas: l.configure(text='✓  '+t,foreground=COR['verde'])
            elif c==f: l.configure(text='▶  '+t,foreground=COR['amar'])
            else: l.configure(text='○  '+t,foreground=COR['fraco'])
    def numeros():
        u=lambda k,v: val[k].get()!=v and val[k].set(v)
        u('fase',T(nomefase(dec.fase,dec.tipo) or ('-' if dec.fase is None else hex(dec.fase)))); u('tipo',T(TIPOS.get(dec.tipo,'-')) if dec.fase else val['tipo'].get()); u('tam',(dec.tam+(' = '+capacidade(dec.tam) if dec.tipo=='6' and capacidade(dec.tam) else '')) if dec.tam else '-'); u('vel',dec.vel or '-'); u('volts',('%.1f V'%dec.volts).replace('.',',' if IDIOMA=='pt' else '.') if dec.volts else T('desligada')); u('tempo',dec.tempo or '-'); u('rr',dec.rr or '-'); u('rs',dec.rs or '-'); u('loop',dec.loop if dec.fase==0x40 else (dec.loop and val['loop'].get()) or '-'); u('soft',str(dec.soft))
    # ---------------------------------------------------------------- REGISTRO
    G=ttk.Frame(nb,padding=(0,10)); nb.add(G,text=T('Registro')); b=ttk.Frame(G); b.pack(fill='x',pady=(0,8))
    ttk.Label(b,text=T('Etiqueta do próximo teste:')).pack(side='left'); vet=tk.StringVar(value=cfg['etiqueta']); ttk.Entry(b,textvariable=vet,width=16).pack(side='left',padx=6); ttk.Label(b,text=T('(se terminar em número, ele avança sozinho)'),style='F.TLabel').pack(side='left')
    vnome=tk.StringVar(value=cfg['nome']); ttk.Entry(b,textvariable=vnome,width=24).pack(side='right'); ttk.Label(b,text=T('Nome no relatório: ')).pack(side='right')
    cols=(('n',T('Nº'),45),('inicio',T('Início'),165),('etiqueta',T('Etiqueta'),110),('tam',T('Tamanho'),80),('vel',T('Veloc.'),70),('resultado',T('Resultado'),110),('defeito',T('Detalhe'),260),('tempo',T('Tempo'),80),('obs',T('Comentário'),200))
    bx=ttk.Frame(G); bx.pack(side='bottom',fill='x',pady=(8,0)); q=ttk.Frame(G); q.pack(fill='both',expand=True); tv=ttk.Treeview(q,columns=[c[0] for c in cols],show='headings'); sb=ttk.Scrollbar(q,command=tv.yview); tv.configure(yscrollcommand=sb.set); sb.pack(side='right',fill='y'); tv.pack(fill='both',expand=True)
    for c,t,w in cols: tv.heading(c,text=t,anchor='w'); tv.column(c,width=int(w*esc),anchor='w',stretch=c in('defeito','obs'))
    tv.tag_configure('DEFEITO',foreground='#ff8a87'); tv.tag_configure('OK',foreground='#7ee08a'); tv.tag_configure('INTERROMPIDO',foreground=COR['fraco'])
    def resumo(r):
        x=defeito(r); p=[ficha72(r)] if r.get('info') else []
        if x: return ' · '.join([x]+p)
        if r.get('ext')=='OK': p.append('EXTENSIVE OK')
        elif parou(r): p.append(T('BASIC OK, EXTENSIVE interrompido'))
        if r.get('rr') or r.get('rs'): p.append('Refresh %s / Spikes %s'%(r.get('rr') or '-',r.get('rs') or '-'))
        if r.get('chips'): p.append('chips: '+' '.join('%s=%s'%(k,v[0].replace('nS','')) for k,v in sorted(r['chips'].items(),key=lambda z:int(z[0]))))
        if r.get('loops'): p.append(T('%s voltas')%r['loops'])
        return ' · '.join(p)
    def lista():
        tv.delete(*tv.get_children())
        for i,r in enumerate(reg): tv.insert('',0,iid=str(i),values=(i+1,r['inicio'],r.get('etiqueta',''),r.get('tam',''),r.get('vel',''),T(r['resultado']),resumo(r),r.get('tempo',''),r.get('obs','')),tags=(r['resultado'],))
    def salva():
        try: grava(ARQ,reg)
        except OSError as e: aviso(T('Não consegui gravar o registro: %s')%e,15000)
    def pronto(r):
        r['etiqueta']=vet.get().strip(); r['obs']=''; m=re.search(r'(\d+)$',r['etiqueta'])
        if m: vet.set(r['etiqueta'][:m.start()]+str(int(m[1])+1).zfill(len(m[1])))
        if E.get('demo'): r['obs']=T('demonstração'); mostra(r); return
        reg.append(r); salva(); lista(); mostra(r)
    ens=Ensaio(dec,pronto); ens.opc=lambda: E['opc']
    def edita(*_):
        s=tv.selection()
        if not s: return
        r=reg[int(s[0])]; d=tk.Toplevel(R,bg=COR['fundo'],padx=16,pady=14); d.title(T('Teste nº %d')%(int(s[0])+1)); d.transient(R); va=tk.StringVar(value=r.get('etiqueta','')); vb=tk.StringVar(value=r.get('obs',''))
        for i,(t,v) in enumerate(((T('Etiqueta'),va),(T('Comentário'),vb))): ttk.Label(d,text=t).grid(row=i,column=0,sticky='w',pady=4); e=ttk.Entry(d,textvariable=v,width=46); e.grid(row=i,column=1,padx=8); i or e.focus_set()
        def ok(*_): r['etiqueta']=va.get().strip(); r['obs']=vb.get().strip(); salva(); lista(); d.destroy()
        ttk.Button(d,text=T('Salvar'),command=ok).grid(row=2,column=1,sticky='e',pady=(10,0)); d.bind('<Return>',ok); d.bind('<Escape>',lambda e:d.destroy())
    tv.bind('<Double-1>',edita)
    def escolhidos(): s=sorted(map(int,tv.selection())); return [(i,reg[i]) for i in(s or range(len(reg)))]
    def expcsv():
        f=filedialog.asksaveasfilename(defaultextension='.csv',initialfile='registro_simcheck.csv' if IDIOMA=='pt' else 'simcheck_log.csv',filetypes=[(T('Planilha CSV'),'*.csv')])
        if not f: return
        with open(f,'w',newline='',encoding='utf-8-sig') as h:
            w=csv.writer(h,delimiter=';' if IDIOMA=='pt' else ','); w.writerow([T('Nº'),T('Início'),T('Etiqueta'),T('Módulo'),T('Tamanho'),T('Velocidade'),T('Resultado'),T('Defeito'),T('Etapas'),'Rel. Refresh','Rel. Spikes',T('Voltas'),T('Soft errors'),T('Tempo')]+['Chip %d'%i for i in range(1,10)]+[T('Comentário')])
            for i,r in escolhidos(): w.writerow([i+1,r['inicio'],r.get('etiqueta',''),T(r.get('tipo','')),r.get('tam',''),r.get('vel',''),T(r['resultado']),defeito(r),', '.join(r.get('fases',[])),r.get('rr',''),r.get('rs',''),r.get('loops',''),r.get('soft',''),r.get('tempo','')]+[' '.join(r.get('chips',{}).get(str(k),['',''])).strip() for k in range(1,10)]+[r.get('obs','')])
        aviso(T('Planilha gravada.'))
    def relatorio():
        L=escolhidos()
        if not L: aviso(T('Não há testes no registro.')); return
        h=html.escape; o=['<!doctype html><meta charset="utf-8"><title>'+T('Relatório SIMCHECK')+'</title><style>body{font:14px Segoe UI,Arial,sans-serif;margin:28px;color:#1b1f24}h1{font-size:22px;margin:0}p{color:#57606a}article{border:1px solid #d0d7de;border-left:8px solid #8c959f;border-radius:6px;padding:12px 16px;margin:14px 0;break-inside:avoid}.OK{border-left-color:#1a7f37}.DEFEITO{border-left-color:#cf222e}h2{font-size:16px;margin:0 0 6px}td{padding:2px 14px 2px 0}td:first-child{color:#57606a}.c td,.c th{border:1px solid #d0d7de;padding:3px 9px;color:#1b1f24;text-align:center}table.c{border-collapse:collapse;margin-top:8px}</style>','<h1>%s</h1><p>%s%s · SIMCHECK Link %s, Tabajara Labs</p>'%(T('Relatório de teste de memória'),h(vnome.get()+' · ') if vnome.get().strip() else '',datetime.datetime.now().strftime(DATA),VERSAO)]
        for i,r in L:
            o.append('<article class="%s"><h2>%s %d %s: %s</h2><table>'%(r['resultado'],T('Nº'),i+1,h(r.get('etiqueta','')),{'OK':T('PASSOU')}.get(r['resultado'],T(r['resultado']))))
            for t,v in((T('Início'),r['inicio']),(T('Módulo'),T(r.get('tipo',''))),(T('Tamanho'),r.get('tam','')))+tuple(r.get('ficha') or [(T('Velocidade'),r.get('vel',''))])+((T('Defeito'),defeito(r)),(T('Atenção'),T('o EXTENSIVE foi interrompido antes do fim') if parou(r) else ''),(T('Etapas concluídas'),', '.join((['BASIC'] if r.get('basic')=='OK' else [])+r.get('fases',[]))),('Relative Refresh / Spikes','%s / %s'%(r.get('rr') or '-',r.get('rs') or '-') if r.get('rr') or r.get('rs') else ''),(T('Voltas do AUTO-LOOP'),r.get('loops','')),(T('Tempo de teste'),r.get('tempo','')),(T('Comentário'),r.get('obs',''))):
                if v: o.append('<tr><td>%s</td><td>%s</td></tr>'%(t,h(str(v))))
            o.append('</table>'); c=r.get('chips') or {}
            if c: k=sorted(c,key=int); o.append('<table class="c"><tr><th>Chip</th>%s</tr><tr><th>%s</th>%s</tr><tr><th>%s</th>%s</tr></table>'%(''.join('<th>%s</th>'%x for x in k),T('Veloc.'),''.join('<td>%s</td>'%h(c[x][0]) for x in k),T('Resultado'),''.join('<td>%s</td>'%h(c[x][1]) for x in k)))
            o.append('</article>')
        f=os.path.join(DADOS,'relatorio.html'); open(f,'w',encoding='utf-8').write('\n'.join(o)); webbrowser.open('file:///'+f.replace('\\','/')); aviso(T('Relatório aberto no navegador: Ctrl+P imprime ou salva em PDF.'),10000)
    def apaga():
        s=sorted(map(int,tv.selection()),reverse=True)
        if s and messagebox.askyesno(T('Apagar'),T('Apagar %d teste(s) do registro? Não dá para desfazer.')%len(s)):
            for i in s: del reg[i]
            salva(); lista()
    for t,c in((T('Editar...'),edita),(T('Relatório para imprimir'),relatorio),(T('Exportar planilha (CSV)...'),expcsv),(T('Apagar'),apaga)): ttk.Button(bx,text=t,command=c).pack(side='left',padx=(0,6))
    ttk.Label(bx,text=T('Sem nada selecionado, relatório e planilha levam tudo.'),style='F.TLabel').pack(side='left',padx=8)
    # ---------------------------------------------------------------- SETUP
    S=ttk.Frame(nb,padding=(0,10)); nb.add(S,text=T('Setup')); su=dict(d=None); c1=cartao(S,T('ETAPAS PULADAS NO TESTE')); c1.pack(side='left',fill='y',padx=(0,10)); vp={}
    for i,t in PULAR: vp[i]=tk.IntVar(); ttk.Checkbutton(c1,text=T('Pular ')+t,variable=vp[i]).pack(anchor='w',pady=2)
    vcurto=tk.IntVar(); ttk.Checkbutton(c1,text=T('BASIC curto (teste parcial)'),variable=vcurto).pack(anchor='w',pady=(10,2))
    c2=cartao(S,T('SETUP DO APARELHO')); c2.pack(side='left',fill='both',expand=True); vinfo=tk.StringVar(value=T('Ainda não lido. Com o SIMCHECK em espera (standby), clique em "Ler do aparelho".')); ttk.Label(c2,textvariable=vinfo,style='C.TLabel',justify='left',wraplength=int(520*esc)).pack(anchor='w'); vhex=tk.StringVar(); tk.Label(c2,textvariable=vhex,bg=COR['cartao'],fg=COR['fraco'],font=(mono,10),justify='left').pack(anchor='w',pady=10)
    def mset(d,orig):
        su['d']=bytearray(d); dec.setup=bytearray(d)
        for i in vp: vp[i].set(1 if d[i] else 0)
        vcurto.set(1 if d[0x0a] else 0); a=[orig,'']
        a.append(T('Tamanho: ')+(T('automático') if d[0]==0x61 else T('forçado (código %02Xh, %d bits)')%(d[0],d[1]))); a.append(T('Velocidade: ')+(T('automática') if d[2]==0x61 else T('%s (índice %02Xh)')%(T('limite') if d[8] else T('forçada'),d[2])))
        x=[t for i,t in((3,'x9/PS2'),(4,'PS/2'),(7,'AST'),(0x14,'40-BIT PORT')) if d[i]]; a.append(T('Opções de módulo ligadas: ')+(', '.join(x) or T('nenhuma'))); vinfo.set('\n'.join(a)); vhex.set('700h: '+bytes(d[:11]).hex(' ')+'\n70Bh: '+bytes(d[11:22]).hex(' '))
    def pega():
        d=bytearray(su['d'])
        for i in vp: d[i]=1 if vp[i].get() else 0
        d[0x0a]=1 if vcurto.get() else 0; return bytes(d)
    def precisa():
        if not E['lig']: aviso(T('Conecte primeiro.')); return True
        if dec.fase: aviso(T('O SIMCHECK está no meio de um teste. Aperte ESC antes.')); return True
    def ler():
        if precisa(): return
        vinfo.set(T('Lendo...')); E['lig'].le_setup(T('Lido do aparelho em ')+time.strftime(DATA))
    def gravar():
        if su['d'] is None: aviso(T('Leia o setup ou abra um arquivo primeiro.')); return
        if precisa(): return
        if messagebox.askyesno(T('Gravar no aparelho'),T('Gravar este setup na memória permanente do SIMCHECK?\n\nO setup atual será trocado. Se ainda não tem cópia dele, cancele, leia e salve em arquivo primeiro.')): vinfo.set(T('Gravando e conferindo...')); E['lig'].grava_setup(pega(),T('Gravado e conferido em ')+time.strftime(DATA))
    def ssalva():
        if su['d'] is None: aviso(T('Leia o setup primeiro.')); return
        f=filedialog.asksaveasfilename(defaultextension='.scs',initialfile='setup_simcheck_%s.scs'%time.strftime('%Y%m%d'),filetypes=[(T('Setup do SIMCHECK'),'*.scs')])
        if f: json.dump(dict(tipo='setup SIMCHECK 2.54',data=time.strftime('%Y-%m-%d %H:%M'),dados=pega().hex()),open(f,'w')); aviso(T('Setup salvo.'))
    def sabre():
        f=filedialog.askopenfilename(filetypes=[(T('Setup do SIMCHECK'),'*.scs *.bin')])
        if not f: return
        try:
            d=open(f,'rb').read(); d=bytes.fromhex(json.loads(d)['dados']) if d[:1]==b'{' else d
            if len(d) not in(21,22): raise ValueError
        except Exception: messagebox.showerror(T('Setup'),T('Este arquivo não é um setup do SIMCHECK.')); return
        mset(d.ljust(22,b'\0'),T('Aberto de ')+os.path.basename(f)+T(' (ainda não gravado no aparelho)'))
    bs=ttk.Frame(c2,style='C.TFrame'); bs.pack(anchor='w',pady=8)
    for i,(t,c) in enumerate(((T('Ler do aparelho'),ler),(T('Gravar no aparelho...'),gravar),(T('Salvar em arquivo...'),ssalva),(T('Abrir arquivo...'),sabre),(T('Carregar o padrão'),lambda: mset(PADRAO,T('Padrão: tudo automático, nenhuma etapa pulada (ainda não gravado no aparelho)'))))): ttk.Button(bs,text=t,command=c).grid(row=i//3,column=i%3,sticky='ew',padx=(0,6),pady=3)
    ttk.Label(c2,text=T('Os limites de soft errors, refresh e spikes não passam pela serial: eles só se ajustam no aparelho (F2, TEST SETUP, LIMITS).'),style='CF.TLabel',wraplength=int(520*esc),justify='left').pack(anchor='w',pady=(12,0))
    # ---------------------------------------------------------------- SERIAL
    D=ttk.Frame(nb,padding=(0,10)); nb.add(D,text=T('Serial')); bd=ttk.Frame(D); bd.pack(fill='x',pady=(0,8)); vt=tk.IntVar(value=1); ttk.Checkbutton(bd,text=T('Esconder o relógio'),variable=vt).pack(side='left')
    tx=tk.Text(D,bg='#171b20',fg=COR['texto'],font=(mono,10),wrap='none',relief='flat',state='disabled'); s2=ttk.Scrollbar(D,command=tx.yview); tx.configure(yscrollcommand=s2.set); s2.pack(side='right',fill='y'); tx.pack(fill='both',expand=True); tx.tag_configure('tx',foreground=COR['amar']); mbuf=bytearray()
    def loga(s,b,tag=''):
        tx.configure(state='normal'); tx.insert('end','%s %s %-40s %s\n'%(time.strftime('%H:%M:%S'),s,''.join(chr(c) if 32<=c<127 else '·' for c in b),b.hex(' ')),tag)
        if int(tx.index('end-1c').split('.')[0])>3000: tx.delete('1.0','500.0')
        tx.see('end'); tx.configure(state='disabled')
    def logrx(b):
        mbuf.extend(b)
        while 13 in mbuf:
            i=mbuf.index(13); m=bytes(mbuf[:i]); del mbuf[:i+1]
            if m and not(vt.get() and m[:1]==b't'): loga('<',m)
    def gravacao():
        L=E['lig']
        if not L: aviso(T('Conecte primeiro.')); return
        if L.grav is None: L.grav=[]; bg.configure(text=T('Parar e salvar gravação...')); return
        g=L.grav; L.grav=None; bg.configure(text=T('Gravar sessão'))
        f=filedialog.asksaveasfilename(defaultextension='.scg',filetypes=[(T('Gravação do SIMCHECK'),'*.scg')])
        if f: json.dump(g,open(f,'w'),separators=(',',':'))
    bg=ttk.Button(bd,text=T('Gravar sessão'),command=gravacao); bg.pack(side='right')
    def abre_grav():
        f=filedialog.askopenfilename(filetypes=[(T('Gravação do SIMCHECK'),'*.scg')])
        if f:
            try: demo(json.load(open(f)),os.path.basename(f))
            except Exception as e: messagebox.showerror(T('Gravação'),str(e))
    ttk.Button(bd,text=T('Tocar gravação...'),command=abre_grav).pack(side='right',padx=6)
    # ---------------------------------------------------------------- LER E GRAVAR (so com a ROM Tabajara)
    M=ttk.Frame(nb,padding=(0,10)); nb.add(M,text=T('Ler e gravar'))
    mL=cartao(M,T('CHIP NO SOQUETE DO TESTADOR DE SRAM')); mL.pack(side='left',fill='y',padx=(0,10))
    vfam=tk.StringVar(); vmod=tk.StringVar(); vcc=tk.StringVar(value='5.0 V'); vseg=tk.StringVar(value='60')
    fams=list(CHIPS); cbf=ttk.Combobox(mL,values=[T(x) for x in fams],state='readonly',width=40,textvariable=vfam); cbf.pack(fill='x'); cbm=ttk.Combobox(mL,state='readonly',width=40,textvariable=vmod); cbm.pack(fill='x',pady=(6,0))
    vinf=tk.StringVar(); ttk.Label(mL,textvariable=vinf,style='C.TLabel',wraplength=int(330*esc),justify='left').pack(anchor='w',pady=(8,6))
    lv=ttk.Frame(mL,style='C.TFrame'); lv.pack(anchor='w'); ttk.Label(lv,text=T('Tensão: '),style='C.TLabel').pack(side='left'); ttk.Combobox(lv,values=('5.0 V','5.5 V','4.5 V','3.3 V'),state='readonly',width=7,textvariable=vcc).pack(side='left')
    gb=ttk.Frame(mL,style='C.TFrame'); gb.pack(fill='x',pady=(10,0)); gb.columnconfigure((0,1),weight=1); mbot={}
    def mbt(k,texto,cmd,l,c):
        b=ttk.Button(gb,text=T(texto),command=cmd); b.grid(row=l,column=c,sticky='ew',padx=2,pady=2); mbot[k]=b
    mrom=tk.StringVar(value=T('ROM do aparelho: ainda não verificada')); ttk.Label(mL,textvariable=mrom,style='CF.TLabel',wraplength=int(330*esc),justify='left').pack(anchor='w',pady=(10,0))
    mR=cartao(M,T('ANDAMENTO')); mR.pack(side='left',fill='both',expand=True)
    mbar=ttk.Progressbar(mR,maximum=1.0); mbar.pack(fill='x')
    mtx=tk.Text(mR,bg='#171b20',fg=COR['texto'],font=(mono,10),wrap='word',relief='flat',state='disabled',height=8); mtx.pack(fill='x',pady=(8,8))
    mhex=tk.Text(mR,bg='#171b20',fg=COR['fraco'],font=(mono,10),wrap='none',relief='flat',state='disabled'); ms=ttk.Scrollbar(mR,command=mhex.yview); mhex.configure(yscrollcommand=ms.set); ms.pack(side='right',fill='y'); mhex.pack(fill='both',expand=True)
    def mlog(t):
        mtx.configure(state='normal'); mtx.insert('end',time.strftime('%H:%M:%S  ')+t+'\n'); mtx.see('end'); mtx.configure(state='disabled')
    def mdump(d):
        mhex.configure(state='normal'); mhex.delete('1.0','end')
        mhex.insert('end','\n'.join('%05X  %-47s  %s'%(i,d[i:i+16].hex(' '),''.join(chr(c) if 32<=c<127 else '.' for c in d[i:i+16])) for i in range(0,min(len(d),0x8000),16)))
        if len(d)>0x8000: mhex.insert('end','\n'+T('... (só os primeiros 32K na tela; o arquivo tem tudo)'))
        mhex.configure(state='disabled')
    def mchip(): return mod_nomes[cbm.current()]
    mod_nomes=[]
    def mfam(*_):
        mod_nomes[:]=list(CHIPS[fams[cbf.current()]]); cbm['values']=[T(x) for x in mod_nomes]; cbm.current(0); mmod()
    def mmod(*_):
        c=acha(mchip()); p=c['pinos']; n=(32-p)//2+1
        t=T('%d bytes, %d pinos.')%(1<<c['bits'],p)+'\n'+(T('O chip ocupa o soquete inteiro.') if p==32 else T('Encoste o chip na base do soquete: o pino 1 dele vai no pino %d.')%n)
        if c.get('rel'): t+='\n'+T('Tem relógio interno.')
        if c.get('ee'): t+='\n'+T('EEPROM: grava por páginas e não perde o conteúdo sem energia.')
        vinf.set(t); mbotoes()
    def mbotoes():
        c=acha(mchip()) if mod_nomes else {}; oc=bool(E['lig'] and getattr(E['lig'],'ocupado',False)); g=fams[cbf.current()]
        pode=dict(ler=1,gravar=1,conferir=1,prep=g in('NVRAM (SRAM com bateria)','Relógio + NVRAM'),conf=g in('NVRAM (SRAM com bateria)','Relógio + NVRAM'),bat=bool(c.get('bok') or c.get('bf')),hora=bool(c.get('rel')),acerta=bool(c.get('rel')),loja=bool(c.get('loja')),solta=bool(E['lig'] and getattr(E['lig'],'mon',None)))
        for k,b in mbot.items(): b.state(['!disabled'] if (oc and k=='para') or (not oc and pode.get(k)) else ['disabled'])
    cbf.bind('<<ComboboxSelected>>',mfam); cbm.bind('<<ComboboxSelected>>',mmod)
    def mfaz(titulo,f,depois):
        L=E['lig']
        if not L or E.get('demo'): aviso(T('Conecte ao aparelho primeiro.')); return
        if dec.fase: messagebox.showwarning(T('Teste em andamento'),T('Aperte ESC e espere o aparelho voltar à tela inicial antes de usar esta aba.')); return
        nome=mchip(); v=float(vcc.get().split()[0]); E['mdepois']=depois
        def vai():
            if L.banca(nome,f,v): mlog(titulo+' - '+T(nome)); mbar['value']=0; mbotoes()
            else: aviso(T('Aguarde a operação anterior terminar.'))
        if L.mon: vai(); return
        if not messagebox.askokcancel(T('1 de 2: soquete VAZIO'),T('TIRE o chip do soquete antes de continuar.\n\nNa tela inicial o SIMCHECK testa o chip que estiver no soquete, e o teste APAGA o conteúdo.\n\nSoquete vazio? Então clique em OK.')): return
        def depois_de_abrir():
            if messagebox.askokcancel(T('2 de 2: ponha o chip'),T('O aparelho está reservado. Agora pode pôr o chip no soquete.\n\nClique em OK quando ele estiver encaixado.')): vai()
        E['aoabrir']=depois_de_abrir
        if L.reservar(): mbotoes()
        else: aviso(T('Aguarde a operação anterior terminar.'))
    def pede(salvar,nome='chip'):
        k=dict(defaultextension='.bin',filetypes=[(T('Imagem binária'),'*.bin'),(T('Todos os arquivos'),'*.*')])
        return filedialog.asksaveasfilename(initialfile=nome,**k) if salvar else filedialog.askopenfilename(**k)
    def curto(): return re.sub(r'[^A-Za-z0-9]+','_',mchip().split(' (')[0].split(' / ')[0]).strip('_').lower()
    def copia(d,nome):                      # roda na fila de envio: nada de tkinter aqui
        p=os.path.join(DADOS,'copias'); os.makedirs(p,exist_ok=True); f=os.path.join(p,'%s_%s.bin'%(nome,time.strftime('%Y%m%d_%H%M%S')))
        open(f,'wb').write(d); return f
    def le_arq(f,tam,exato=False):
        try: d=open(f,'rb').read()
        except OSError as e: messagebox.showerror(T('Arquivo'),str(e)); return None
        if not d or len(d)>tam or exato and len(d)!=tam: messagebox.showerror(T('Arquivo'),T('O arquivo tem %d bytes e o chip tem %d.')%(len(d),tam)); return None
        return d
    def difs(e): return T('IGUAL ao arquivo') if not e else T('%d bytes diferentes. O primeiro em %05X: no arquivo %02X, no chip %02X')%((len(e),)+e[0])
    def m_ler():
        f=pede(True,curto()+'.bin')
        if not f: return
        def fim(d): open(f,'wb').write(d); mdump(d); mlog(T('Lidos %d bytes e salvos em %s')%(len(d),f))
        mfaz(T('Ler'),lambda b: b.le(),fim)
    def m_gravar():
        tam=1<<acha(mchip())['bits']; f=pede(False); d=le_arq(f,tam) if f else None
        if d is None: return
        t=T('Gravar %s no chip?\n\nAntes, o conteúdo atual é lido e salvo numa cópia.')%os.path.basename(f)
        if len(d)<tam: t+='\n'+T('O arquivo é menor que o chip: só os primeiros %d bytes mudam.')%len(d)
        if not messagebox.askokcancel(T('Gravar'),t): return
        nome=curto()
        def faz(b):
            o=b.le(); c=copia(o,nome); b.diz(T('Cópia do conteúdo anterior: %s')%c); b.grava(d); return b.confere(d)
        mfaz(T('Gravar'),faz,lambda e: (mdump(d),mlog(difs(e))))
    def m_conferir():
        f=pede(False); d=le_arq(f,1<<acha(mchip())['bits']) if f else None
        if d is not None: mfaz(T('Conferir'),lambda b: b.confere(d),lambda e: mlog(difs(e)))
    def padrao(b,o):
        import random
        g=random.Random(1957); p=bytes(g.getrandbits(8) for _ in range(b.tam))
        n=(16 if any(x in b.nome for x in('M48T59','DS155','bq48')) else 8) if b.c.get('rel') in('topo','topoC') else 0
        return p[:b.tam-n]
    def m_prep():
        f=pede(True,curto()+'_original.bin')
        if not f: return
        def faz(b):
            o=b.le(); open(f,'wb').write(o); b.diz(T('Conteúdo original salvo em %s')%f); p=padrao(b,o); b.grava(p); e=b.confere(p)
            if e: b.grava(o[:len(p)]); raise ErroMon(T('o padrão não entrou; o conteúdo original foi devolvido'))
            return f
        mfaz(T('Preparar retenção'),faz,lambda f: mlog(T('Pronto. Agora TIRE o chip do soquete e espere (de preferência horas). Para conferir: clique em "Conferir retenção" e escolha o arquivo salvo; se o aparelho tiver sido liberado, só ponha o chip quando o programa pedir.')))
    def m_conf():
        f=pede(False); o=le_arq(f,1<<acha(mchip())['bits'],True) if f else None
        if o is None: return
        def faz(b):
            p=padrao(b,o); e=b.confere(p)
            if len(e)>len(p)//2: raise ErroMon(T('o chip não tem o padrão de teste (foi preparado? é o chip certo?). Nada foi alterado.'))
            b.diz(T('devolvendo o conteúdo original')); b.grava(o[:len(p)])
            if b.confere(o[:len(p)]): raise ErroMon(T('ATENÇÃO: o conteúdo original não voltou inteiro. Guarde o arquivo.'))
            return e
        mfaz(T('Conferir retenção'),faz,lambda e: mlog(T('Bateria OK: nenhum byte mudou.') if not e else T('FALHOU: %d bytes se perderam sem energia. Bateria fraca ou esgotada.')%len(e)))
    def m_bat(): mfaz(T('Bateria'),lambda b: b.bateria(),lambda r: mlog(T({'boa':'O chip informa: bateria boa.','esgotada':'O chip informa: bateria ESGOTADA.','fraca':'Bateria FRACA: o chip recusou a primeira escrita.','aceitou':'A primeira escrita foi aceita (não garante que a bateria esteja boa; confira com o teste de retenção).'}[r])))
    def mh(r):
        d,x=r; mlog((T('Relógio do chip: ')+d.strftime(DATA+':%S') if d else T('Relógio sem data válida: ')+x['bruto'].hex(' '))+(T(' - PARADO') if x['parado'] else ''))
    def m_hora(): mfaz(T('Ler relógio'),lambda b: b.hora(),mh)
    def m_acerta(): mfaz(T('Acertar relógio'),lambda b: (b.acerta(),time.sleep(1.2),b.hora())[2],mh)
    def m_loja(): mfaz(T('Guardar na memória fixa (STORE)'),lambda b: b.loja(True),lambda r: mlog(T('STORE enviado.')))
    def libera():
        L=E['lig']
        if not L or not getattr(L,'mon',None): return True
        if L.ocupado: aviso(T('Aguarde a operação anterior terminar.')); return False
        if not messagebox.askokcancel(T('Liberar o aparelho'),T('TIRE o chip do soquete antes de continuar: ao voltar à tela inicial o SIMCHECK testa o chip e APAGA o conteúdo.\n\nSoquete vazio? Então clique em OK.')): return False
        L.solta(); fim=time.time()+5
        while L.ocupado and time.time()<fim: time.sleep(.02)
        return True
    def m_solta(): libera(); mbotoes()
    def m_para():
        if E['lig']: E['lig'].para=True
    mbt('ler','Ler para arquivo...',m_ler,0,0); mbt('gravar','Gravar arquivo...',m_gravar,0,1); mbt('conferir','Conferir com arquivo...',m_conferir,1,0); mbt('bat','Bateria',m_bat,1,1)
    mbt('prep','Preparar retenção...',m_prep,2,0); mbt('conf','Conferir retenção...',m_conf,2,1); mbt('hora','Ler relógio',m_hora,3,0); mbt('acerta','Acertar relógio',m_acerta,3,1)
    mbt('loja','STORE (nvSRAM)',m_loja,4,0); mbt('para','Interromper',m_para,4,1); mbt('solta','Liberar o aparelho...',m_solta,5,0); mbot['solta'].grid(columnspan=2)
    def mevento(m):
        k=m[0]
        if k=='faz': mlog(m[1])
        elif k=='anda': mbar['value']=m[1]/max(1e-9,m[2])
        elif k=='feito':
            mbar['value']=1
            try: E['mdepois'](m[1])
            except Exception as e: mlog(T('Erro: %s')%e)
        elif k=='falhou': mlog(T('Não deu certo: ')+m[1])
        elif k=='aberta':
            f=E.pop('aoabrir',None); mlog(T('Aparelho reservado. Troque de chip à vontade entre as operações; libere só com o soquete vazio.'))
            if f: R.after(100,f)
        elif k=='livre': mbotoes()
        L=E['lig']
        if L and getattr(L,'vrom',None) is not None: mrom.set(T('ROM do aparelho: Tabajara %s')%L.vrom if L.vrom else T('ROM do aparelho: original. Esta aba precisa da ROM Tabajara; o resto do programa funciona normalmente.'))
        else: mrom.set(T('ROM do aparelho: ainda não verificada'))
    cbf.current(0); mfam()
    def mvisivel(*_):                       # preenchidas com a aba escondida, as caixas rolam o texto para fora
        for c in(cbf,cbm): c.xview_moveto(0)
    M.bind('<Map>',lambda e: R.after(50,mvisivel)); cbf.bind('<<ComboboxSelected>>',lambda e: R.after_idle(mvisivel),add='+'); cbm.bind('<<ComboboxSelected>>',lambda e: R.after_idle(mvisivel),add='+')
    mlog(T('Comece com o soquete VAZIO e o aparelho na tela inicial. O programa avisa quando pôr o chip. Não aperte ESC no aparelho com o chip no soquete.'))
    # ---------------------------------------------------------------- ligacao
    def evento(n,*a):
        if n=='fase':
            if a[0] in(0x10,0x1f): E['opc']=0; feitas.clear(); val['tipo'].set('-'); mostra(None)
            elif a[0]==0 and a[1] is None: pass
            pend.add('etapas')
        elif n=='tipo': pend.add('etapas')
        elif n=='fim_fase': feitas.add(0x10 if a[0]==0x1f else a[0]); pend.add('etapas')
        elif n=='refresh': feitas.add(0x25)
        ens.evento(n,*a)
        if n in('fase','erro','texto') and ens.r is not None: mostra(ens.r,True)
        if n=='texto' and a[0].startswith('MODE:'): aviso(T('As letras N e P (nibble ou page mode de cada chip) só aparecem no visor do aparelho.'),12000)
        pend.add(n)
    dec.ev=evento
    def portas(*_):
        try: import serial.tools.list_ports as lp; L=['%s - %s'%(p.device,re.sub(r'\s*\(COM\d+\)','',p.description or '')) for p in sorted(lp.comports(),key=lambda p:(len(p.device),p.device))]
        except ImportError: L=[]; aviso(T('Falta o pyserial: rode  py -3 -m pip install pyserial'),60000)
        for x in argv:
            if x.startswith('/dev'): L.append(x)
        cb['values']=L; d=vporta.get().split(' - ')[0]; ach=[x for x in L if x.split(' - ')[0]==d]; vporta.set(ach[0] if ach else (L[0] if len(L)==1 else ''))
    cb.configure(postcommand=portas)
    def desliga(t=T('Desconectado')):
        if E['lig']: E['lig'].fecha()
        E['lig']=None; E['demo']=False; mbotoes(); mrom.set(T('ROM do aparelho: ainda não verificada')); bcon.configure(text=T('Conectar')); bdemo.configure(text=T('Demonstração')); cb.configure(state='readonly'); vst.set(t); bola.itemconfig(luz,fill='#55606b'); bg.configure(text=T('Gravar sessão'))
    def conecta():
        if E['lig']:
            if libera(): desliga()
            return
        p=vporta.get().split(' - ')[0]
        if not p: aviso(T('Escolha a porta serial.')); return
        try: import serial; s=serial.Serial(p,9600,timeout=.02,write_timeout=2)
        except ImportError: messagebox.showerror(T('Falta o pyserial'),T('Abra o Prompt de Comando e rode:\n\npy -3 -m pip install pyserial')); return
        except Exception as e: messagebox.showerror(T('Porta ')+p,T('Não consegui abrir a porta.\nFeche a ponte ou outro programa que a esteja usando.\n\n')+str(e)); return
        limpa(); E['lig']=Ligacao(s,fila.put); E['demo']=False; cfg['porta']=p; bcon.configure(text=T('Desconectar')); cb.configure(state='disabled'); vst.set(T('%s aberta, esperando o SIMCHECK...')%p)
    def limpa():
        while not fila.empty(): fila.get()
        dec.zera(); dec.buf.clear(); mbuf.clear(); ens.r=None; feitas.clear(); mostra(None); pend.update(('tela','etapas','bits'))
    mdemo=tk.Menu(R,tearoff=0,bg=COR['cartao'],fg=COR['texto'],activebackground='#34506b',activeforeground='white',font=F(10))
    for n_,x_ in DEMOS: mdemo.add_command(label=T(n_),command=lambda n_=n_,x_=x_: demo(abre_demo(x_),T(n_)))
    def demo(d=None,nome=''):
        if E['lig'] and E.get('demo'): desliga(); return
        if not libera(): return
        if d is None: mdemo.tk_popup(bdemo.winfo_rootx(),bdemo.winfo_rooty()+bdemo.winfo_height()); return
        if E['lig']: desliga()
        limpa(); E['demo']=True; E['lig']=Replay(d,fila.put,float(os.environ.get('SIMLINK_VEL','1'))); bdemo.configure(text=T('Parar')); vst.set(T('Gravação de um teste real: ')+nome)
    bcon.configure(command=conecta); bdemo.configure(command=demo)
    def ciclo():
        n=0
        while n<400:
            try: m=fila.get_nowait()
            except queue.Empty: break
            n+=1; k=m[0]
            if k=='rx': logrx(m[1]); dec.alimenta(m[1])
            elif k=='cru': loga('<',m[1])
            elif k=='tx':
                loga('>',m[1],'tx')
                if len(m[1])==1 and m[1] in b'0123' and dec.tecla(m[1][0]-48):
                    pend.update(('tela','etapas')); aviso(T('Tela reconstruída pelo programa: o SIMCHECK não a manda pela serial.')+(' '+T('[?] = leia o setup antes, na aba Setup.') if '[?]' in dec.tela()[0] else ''))
            elif k=='aviso': aviso(m[1])
            elif k=='caiu': desliga(T('A porta caiu: ')+m[1])
            elif k=='fim_replay': desliga(T('Fim da demonstração'))
            elif k=='setup': mset(m[1],m[2])
            elif k=='setup_erro': vinfo.set(T('Não deu certo: ')+m[1])
            elif k in('faz','anda','feito','falhou','livre','aberta'): mevento(m)
        if pend:
            if pend&{'etapas'}: etapas()
            if pend&{'bits','velocidade','fase','erro','texto','tamanho','tipo','byte','tensao'}: mapa()
            numeros(); pinta(); rotulos(); pend.clear()
        elif '?' in dec.bits.values() and E['lig']: mapa()
        L=E['lig']
        if L and not E.get('demo') and not L.ocupado and not L.mon and dec.fl=='menu' and L.ult and time.time()-L.ult>3.6 and time.time()-dec.t_tecla>3.6:
            dec._pinta2(*((('TELA NAO ENVIADA','OLHE O APARELHO')) if IDIOMA=='pt' else ('SCREEN NOT SENT','SEE THE UNIT LCD'))); dec.fl='oculta'; pend.add('tela'); aviso(T('O SIMCHECK não transmite as telas do TEST FLOW. Use as teclas do programa, não as do aparelho, para vê-las aqui.'),15000)
        if L and not E.get('demo'):
            s=time.time()-L.ult if L.ult else 99
            if getattr(L,'mon',None): bola.itemconfig(luz,fill=COR['azul']); vst.set(T('Aparelho reservado pela aba "Ler e gravar"'))
            elif L.ult and s<4: bola.itemconfig(luz,fill=COR['verde']); vst.set(T('SIMCHECK conectado em %s')%cfg['porta'])
            elif L.ult: bola.itemconfig(luz,fill=COR['amar']); vst.set(T('Sem sinal há %d s (em algumas etapas do teste isso é normal)')%s)
            elif time.time()-L.t0>6: bola.itemconfig(luz,fill=COR['verm']); vst.set(T('Porta aberta, mas nada do SIMCHECK. O módulo serial precisa estar encaixado antes de ligar o aparelho.'))
        elif L: bola.itemconfig(luz,fill=COR['azul'])
        E['aft']=R.after(40,ciclo)
    def teclado(e):
        if isinstance(e.widget,(tk.Entry,ttk.Entry)) or e.widget.winfo_toplevel() is not R: return
        n={'Escape':0,'F1':1,'F2':2,'F3':3}.get(e.keysym)
        if n is not None and nb.index('current')==0 and not getattr(E['lig'],'ocupado',False): tecla(n); return 'break'
    for k in('<Escape>','<F1>','<F2>','<F3>'): R.bind(k,teclado)
    def sai():
        if not libera(): return
        ens.fecha(); cfg.update(nome=vnome.get(),etiqueta=vet.get())
        try: grava(CFG,cfg)
        except OSError: pass
        s2['para'](); desliga(); R.after_cancel(E['aft']); R.destroy()
    s2=aba_sim2(R,nb,vporta,cartao,F,mono,COR,DADOS)
    R.protocol('WM_DELETE_WINDOW',sai); portas(); lista(); etapas(); pinta(); mapa(); E['aft']=R.after(40,ciclo)
    if '--geo' in argv: R.geometry(argv[list(argv).index('--geo')+1])
    if '--demo' in argv: R.after(300,lambda: demo(abre_demo(DEMOS[0][1]),T(DEMOS[0][0])))
    if '--conecta' in argv: R.after(300,conecta)
    R._t=dict(s2=s2,m=dict(cbf=cbf,cbm=cbm,mfam=mfam,mmod=mmod,mfaz=mfaz,mbot=mbot,mtx=mtx,mdump=mdump,mlog=mlog,mrom=mrom,padrao=padrao,acoes=dict(ler=m_ler,gravar=m_gravar,conferir=m_conferir,prep=m_prep,conf=m_conf,bat=m_bat,hora=m_hora,acerta=m_acerta)),ens=ens,demo=demo,E=E,dec=dec,nb=nb,reg=reg,tecla=tecla,ler=ler,su=su,mset=mset,vinfo=vinfo,res=res,det=det,pega=pega,sai=sai,pronto=pronto,lista=lista,relatorio=relatorio,cfg=cfg,cl2=cl2,lingua=lingua,expcsv=expcsv)
    return R
if __name__=='__main__':
    a=sys.argv[1:]
    while a is not None: j=app(a); j.mainloop(); a=j.novo
