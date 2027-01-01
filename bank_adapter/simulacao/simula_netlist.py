# Simula a placa a partir da NETLIST do KiCad + a ROM do SIMCHECK
from emu import *
import xml.etree.ElementTree as E
SIP="VCC /CAS DQ0 A0 A1 DQ1 A2 A3 GND DQ2 A4 A5 DQ3 A6 A7 DQ4 A8 A9 A10 DQ5 /W GND DQ6 A11 DQ7 QP /RAS /CASP DP VCC AUX1 VCC2".split()
# pinos dos chips: funcao -> pino
C16={'A0':5,'A1':7,'A2':6,'A3':12,'A4':11,'A5':10,'A6':13,'A7':9,'D':2,'W':3,'RAS':4,'VCC':8,'Q':14,'CAS':15,'GND':16}
C18={'D':1,'W':2,'RAS':3,'A0':5,'A1':6,'A2':7,'A3':8,'VCC':9,'A4':10,'A5':11,'A6':12,'A7':13,'A8':14,'A9':15,'CAS':16,'Q':17,'GND':18}
def pinos(t):
    if t==64: return C16,16,0
    if t==256: return dict(C16,A8=1),16,0
    if t==1024: return C18,18,1
    return dict(C18,A10=4),18,1
def furo(p,n,desl):     # pino do chip -> pino do soquete ZIF20
    return p+desl if p<=n//2 else 20-(n-p)-desl
class Placa(Sim):
    def __init__(s,rom,xml,rele,curtos=(),abertos=(),**k):
        r=E.parse(xml).getroot(); s.net={}; s.comp={c.get('ref'):c.findtext('value') for c in r.iter('comp')}
        for n in r.iter('net'):
            for x in n.iter('node'): s.net[(x.get('ref'),x.get('pin'))]=n.get('name')
        for a in abertos: s.net[a]='ABERTO_%s_%s'%a
        s.RP=rele; s.curtos=curtos; s.lat=0; s.cache={}
        s.j={i+1:s.net[('J1',str(i+1))] for i in range(32)}; s.nome={}
        for i,x in s.j.items(): s.nome.setdefault(SIP[i-1],x)
        Sim.__init__(s,rom,**k)
    def estado(s):
        ch=(s.vdd(),s.lat)
        if ch in s.cache: return s.cache[ch]
        q1,q2=s.lat>>1&1,s.lat&1; vdd=s.vdd()
        pai={}
        def f(x):
            while pai.setdefault(x,x)!=x: x=pai[x]
            return x
        def u(a,b): pai[f(a)]=f(b)
        for a,b in s.curtos: u(s.net[a],s.net[b])
        base=dict(pai)
        def forte(net):  # nivel de um no de baixa impedancia
            V=f(s.nome['VCC'])
            if f(net)==V or f(net)==f(s.net[('U1','14')]): return vdd
            if f(net)==f(s.net[('U1','5')]): return q1&vdd
            if f(net)==f(s.net[('U1','9')]): return q2&vdd
            return None
        def liga(t):
            b=f(s.net[(t,'2')])
            for ref in s.comp:
                if ref[0]!='R' : continue
                p,q=s.net.get((ref,'1')),s.net.get((ref,'2'))
                for a,c in((p,q),(q,p)):
                    if a and c and f(a)==b and forte(c)==1: return True
            return False
        on={}
        GND=f(s.nome['GND']); 
        for k in('K1','K2','K3','K4'):
            on[k]=False
            col=f(s.net[(k,s.RP['b2'])]); 
            for t in('T1','T2'):
                pc,pe=('1','3') if s.novo() else ('3','1')
                if f(s.net[(t,pc)])==col and f(s.net[(t,pe)])==GND and f(s.net[(k,s.RP['b1'])])==f(s.net[('U1','14')]) and vdd and liga(t): on[k]=True
        for k in on:
            for c,n,a in((s.RP['c1'],s.RP['f1'],s.RP['a1']),(s.RP['c2'],s.RP['f2'],s.RP['a2'])):
                x=s.net.get((k,a if on[k] else n)); y=s.net.get((k,c))
                if x and y and not x.startswith('unconnected'): u(y,x)
        an,ca=f(s.net[('LED1','2')]),f(s.net[('LED1','1')])
        led=vdd and ca==f(s.nome['GND']) and not any(f(s.net[(t,'2')])==an for t in('T1','T2'))
        # sinais fortes em curto?
        raiz={}
        for n in set(SIP)-{'VCC2'}: raiz.setdefault(f(s.nome[n]),[]).append(n)
        conf=[v for v in raiz.values() if len(v)>1]
        rr={f(s.net[('R1','1')]),f(s.net[('R1','2')])}; idd=[i for i in range(8) if rr=={f(s.nome['AUX1']),f(s.nome['DQ%d'%i])}]
        qs={}
        for b,c in s.chips.items():
            m,n,d=pinos(c['t']); w={k:raiz.get(f(s.net[('BIT%d'%(b+1),str(furo(p,n,d)))]),[]) for k,p in m.items()}
            sinal=lambda k:w[k][0] if w[k] else None
            dq=('DQ%d'%b,)*2 if b<8 else('DP','QP')
            bom=sinal('VCC')=='VCC' and sinal('GND')=='GND' and sinal('CAS')=='/CAS' and sinal('W')=='/W' and sinal('RAS')=='/RAS' and sinal('D')==dq[0] and sinal('Q')==dq[1]
            qs[b]=(bom,[sinal(k) for k in sorted(m,key=str) if k[0]=='A'],{k:sinal(k) for k in m})
        s.cache[ch]=r=dict(on=on,led=led,conf=conf,id=idd,q=qs); return r
    def novo(s): return s.RP['b2']=='16'
    def relay(s): e=s.estado(); return bool(e['id']),e['on']['K1']
    def viva(s,b): return b in s.chips and s.vdd()==1 and s.estado()['q'][b][0]
    def cell(s,a,b):
        A=s.linhas(a); return tuple(A[int(x[1:])] if x and x[0]=='A' and x[1:].isdigit() else (1,1) for x in s.estado()['q'][b][1])
    def acesso(s,a,wr,v):
        s.adapt='none'; r=Sim.acesso(s,a,wr,v)
        if not wr and not s.aux() and s.p20&0x40:
            for i in s.estado()['id']: r&=~(1<<i)
        return r
ORIG=dict(b1='1',b2='10',c1='3',f1='2',a1='4',c2='8',f2='9',a2='7')
NOVO=dict(b1='1',b2='16',c1='4',f1='6',a1='8',c2='13',f2='11',a2='9')
