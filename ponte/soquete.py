# Soquete do testador de SRAM do SIMCHECK, comandado pelo monitor da ROM Tabajara
import struct,time
from simmon import Erro
V20={12:0,11:1,10:2,9:3,8:4,7:5,23:6,4:7,25:8,3:9,6:10,5:11,2:12,31:13,1:14}      # pino do soquete -> linha de endereco do V20
PC={26:0,27:1,28:2,30:3,32:4}                                                      # pino do soquete -> bit da porta 88Ah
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
        alto = pinos ligados as linhas do V20 que ficam em 1"""
        s.bits=bits; s.pinos=pinos; s.rota=(0xC0 if pinos==24 else 0x80) if rota is None else rota
        s.fixo=(0x3c if pinos==24 else 0x18 if pinos==28 else 0x10)
        for p in fixos: s.fixo|=1<<PC[p]
        s.va=[(i,V20[p]) for i,p in enumerate(AP[:bits]) if p in V20]; s.ca=[(i,PC[p]) for i,p in enumerate(AP[:bits]) if p in PC]
        for i,b in s.ca: s.fixo&=~(1<<b)
        s.base=sum(1<<V20[p] for p in alto)
        # trechos continuos na janela do V20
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
        s.p20|=0x10; s.m.sai(0x20,s.p20); s._A(s.rota|0x3f); s._B(s.b|0x10); s._C(0,True); s.on=False      # porta C zerada: ela leva tensao ao VCC do chip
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
