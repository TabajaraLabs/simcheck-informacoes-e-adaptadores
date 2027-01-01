import os,sys,pickle; AQ=os.getcwd(); sys.path.insert(0,AQ)
from gal16v8 import *; import serpal
mut=sys.argv[3] if len(sys.argv)>3 else ''
GF=le(open(AQ+'/SERPAL_GAL16V8_v1.01.jed').read())[0]
if mut: 
    EQ=dict(serpal.EQ)
    if mut=='ma10': # troca MA10
        EQ={k:(a,o,[{p:(1-v if p==5 else v) for p,v in t.items()} for t in ts]) for k,(a,o,ts) in EQ.items()}
    if mut=='w': EQ={k:(a,o,[{p:(1-v if p==4 else v) for p,v in t.items()} for t in ts]) for k,(a,o,ts) in EQ.items()}
    GF=gera(EQ)
D0=os.environ['HOME']+'/work/ser'; os.chdir(D0); __file__=D0+'/x.py'; sys.path.insert(0,D0); sys.argv=[D0+'/x.py']+sys.argv[1:3]
exec(open('serial_emu.py').read())
class E24:
    """24C01A: escravo I2C"""
    def __init__(s,m): s.m=list(m); s.sda=s.scl=1; s.out=1; s.st='idle'; s.n=0; s.b=0; s.a=0; s.ini=0; s.grav=[]
    def nivel(s,scl,sda):
        if s.scl and scl:
            if s.sda and not sda: s.st='dev'; s.n=0; s.b=0; s.out=1; s.ini+=1
            elif not s.sda and sda: s.st='idle'; s.out=1
        elif not s.scl and scl:
            if s.st in('dev','end','dado') and s.n<8: s.b=(s.b<<1|sda)&255; s.n+=1
            elif s.st=='le' and s.n==8: s.nack=sda; s.n=9
            elif s.st in('dev','end','dado') and s.n==8: s.n=9
        elif s.scl and not scl:
            if s.st in('dev','end','dado'):
                if s.n==8: 
                    if s.st=='dev' and s.b>>4!=0xA: s.st='idle'; s.out=1
                    else: s.out=0
                elif s.n==9:
                    s.out=1; s.n=0
                    if s.st=='dev': s.rw=s.b&1; s.st='le' if s.rw else 'end'
                    elif s.st=='end': s.a=s.b&127; s.st='dado'
                    else: s.m[s.a]=s.b; s.grav.append((s.a,s.b)); s.a=s.a+1&127
                    s.b=0
                    if s.st=='le': s.r=s.m[s.a]; s.a=s.a+1&127; s.out=s.r>>7&1
            elif s.st=='le':
                if s.n==9: 
                    s.n=0
                    if s.nack: s.st='idle'; s.out=1
                    else: s.r=s.m[s.a]; s.a=s.a+1&127; s.out=s.r>>7&1
                else:
                    s.n+=1; s.out=s.r>>(7-s.n)&1 if s.n<8 else 1
        s.scl,s.sda=scl,sda
class M(S):
    conf=0; cols=0; acessos=0; uart_fora=0
    def bus(s,port,rd,wr):
        # MA = linha (A0-7) e depois coluna (A8-15); MA10 = bits 4/5 da porta 40h
        t=s.ctl(); w=1 if t['W']=='n' else t['W']; cen=1
        for reg,r,wn,col in((1,1,1,0),(0,1,1,0),(0,rd,wr,0),(0,rd,wr,1),(0,1,1,1),(1,1,1,1)):
            a=port>>8 if col else port&255
            ext={2:a>>3&1,3:a>>4&1,4:w,5:s.p40>>(5 if col else 4)&1,6:reg,7:wn,8:r,9:1,11:1}
            for _ in range(4):
                v=s.e.out; assert s.g.passo(ext,{13:v,12:1}),'oscila'
                p=s.g.p
                if s.g.oe[13] and p[13] and not s.e.out: s.conf+=1
                s.e.nivel(p[12],p[13]&s.e.out)
            if reg==0 and (r==0 or wn==0): cen=min(cen,s.g.p[15])
        return cen
    def inp(s,u,port,size,_):
        if port>>5&7==4 and port not in(0x888,0x889,0x88a):
            s.acessos+=1; c=s.bus(port,0,1)
            if port==0x1090: s.uart_fora+=(c==0); return 0xff
            if c: return 0xff
            if port==0x585: return 0x40 if s.g.p[13]&s.e.out else 0
        return S.inp(s,u,port,size,_)
    def outp(s,u,port,size,v,_):
        if port>>5&7==4 and not 0x880<=port<=0x88b:
            s.acessos+=1; c=s.bus(port,1,0)
            if port==0x1090: s.uart_fora+=(c==0)
            if c: return
        return S.outp(s,u,port,size,v,_)
ee=[0xff]*128; ee[0]=0xBF; ee[1:27]=[0x61,1,0x61,0,0,0,0x10]+[0]*19; ee[11]=1
ch={b:dict(t=64) for b in range(8)}; s=M(r,N[0],N[1],chips=ch); s.g=Chip(GF); s.e=E24(ee)
vistos=[]
s.boot()
for _ in range(int(float(sys.argv[2]))):
    s.roda(1); t=s.tela()
    if not vistos or vistos[-1]!=t: vistos.append(t)
sys.stdout.reconfigure(line_buffering=True)
print('telas:',[v.encode('ascii','replace').decode() for v in vistos][:9])
print('RAM 700h:',bytes(s.u.mem_read(0x700,22)).hex(' ')); print('EEPROM  :',bytes(ee[1:23]).hex(' '))
print('partidas I2C',s.e.ini,'acessos',s.acessos,'conflitos no SDA',s.conf,'UART selecionada em 1090h:',s.uart_fora)
if not mut:
    novo=[0x61,1,0x61,0,0,0,0x10]+[(37*i+5)&255 for i in range(15)]; a=len(s.msgs or [])
    s.rxq=b'{S'+bytes(novo); s.roda(150)
    print('enviado ',bytes(novo).hex(' ')); print('EEPROM  ',bytes(s.e.m[1:23]).hex(' ')); print('RAM 700h',bytes(s.u.mem_read(0x700,22)).hex(' ')); print('eco',b''.join(m for m,p,t in s.msgs[a:])[:60])
    print('gravacoes',s.e.grav[:30]); print('EEPROM = enviado?',s.e.m[1:23]==novo,'assinatura %02X'%s.e.m[0],'conflitos',s.conf)
