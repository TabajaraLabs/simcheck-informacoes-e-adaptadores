#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ponte_simcheck_v2.py (01/01/2027) - ponte serial do SIMCHECK (9600 8N1), com log em bytes crus.
# A v2 fala tambem com o monitor da ROM Tabajara T1.xx (simmon.py) e com o soquete do testador de SRAM (soquete.py).
# Roda no Windows.  Uso: py -3 ponte_simcheck_v2.py --port COM9 --dir "..\RE Simcheck\serial"
#   serial.log : cada rajada com hora em ms, sentido (< do SIMCHECK, > para ele), hex e texto
#   serial.bin : tudo o que o SIMCHECK mandou, sem tratamento
#   envio\*.txt: um comando por linha; depois o arquivo vai para envio\enviados
#      tecla 0|1|2|3      (0=ESC 1=F1 2=F2 3=F3)
#      pausa N            segundos
#      espera TEXTO [N]   ate aparecer TEXTO na recepcao (ate N s, padrao 30)
#      silencio N [MAX]   ate ficar N s sem receber nada (ate MAX s, padrao 60)
#      lesetup ARQ        {R: le o setup, confere a soma e grava em ARQ
#      gravasetup ARQ     {S: manda 22 bytes, um por vez, conferindo o eco (byte+1)
#      nota TEXTO         so escreve no log
#      versao             {L: qual ROM esta no aparelho (com a original nao ha versao)
#   So com a ROM Tabajara:
#      mon entra [BPS]    entra no monitor (38400)          mon sai
#      mon le SEG DESL N ARQ      mon grava SEG DESL ARQ     (numeros em hexa; N em decimal)
#      mon in PORTA       mon out PORTA VALOR
#      mon chama SEG DESL [AX [BL [CX]]]
#      chip monta BITS PINOS [pino em 1 ...]     ex.: chip monta 17 32 30   (128Kx8 com CE2)
#      chip liga [VOLTS]  chip desliga  chip tensao V
#      chip le ARQ        chip grava ARQ     chip confere ARQ
#      banca NOME DO CHIP    (um dos nomes de chips.py)   banca liga [V]   banca desliga   banca le ARQ   banca grava ARQ   banca confere ARQ
#      banca bateria   banca retencao SEG   banca hora   banca acerta
# Cuidados tirados da ROM 2.54: ela le 1 byte a cada 200 ms e guarda no maximo 3; por isso ha
# 0,45 s entre teclas. "{" e a letra seguinte vao sempre juntos, 90 ms depois de uma resposta a
# uma tecla: "{" sozinho trava o aparelho.
import argparse,os,sys,time,datetime,threading,shutil,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import simmon,soquete,chips
try: import serial, serial.tools.list_ports as lp
except ImportError: sys.exit('Falta o pyserial. Rode uma vez:  py -3 -m pip install pyserial')
def sem_edicao_rapida():
    try:
        import ctypes; k=ctypes.windll.kernel32; h=k.GetStdHandle(-10); m=ctypes.c_uint()
        k.GetConsoleMode(h,ctypes.byref(m)); k.SetConsoleMode(h,(m.value&~0x40)|0x80)
    except Exception: pass
class Fio:
    """transporte do monitor"""
    def __init__(f,p): f.p=p; f.i=len(p.rx)
    def tx(f,b):
        b=bytes(b)
        for i in range(0,len(b),512): f.p.ser.write(b[i:i+512]); f.p.ser.flush()
    def rx(f,n,t):
        p=f.p; fim=time.time()+t
        while len(p.rx)-f.i<n and time.time()<fim and not p.fim: time.sleep(.0005)
        r=bytes(p.rx[f.i:f.i+n]); f.i+=len(r); return r
    def limpa(f): f.i=len(f.p.rx)
    def baud(f,b): f.p.ser.baudrate=b; time.sleep(.01)
class Ponte:
    def __init__(s,ser,pasta):
        s.ser=ser; s.d=pasta; s.lk=threading.Lock(); s.rx=bytearray(); s.t=0.0; s.ult=0.0; s.cru=False; s.fim=False; s.mudo=False; s.m=None; s.q=None
        for p in('','envio','envio/enviados'): os.makedirs(os.path.join(pasta,p),exist_ok=True)
        s.log=open(os.path.join(pasta,'serial.log'),'a',encoding='utf-8',buffering=1); s.bin=open(os.path.join(pasta,'serial.bin'),'ab',buffering=0)
    def diz(s,t):
        l=datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]+' '+t
        with s.lk: print(l,flush=True); s.log.write(l+'\n')
    def dados(s,c,b): s.diz(f'{c} {b.hex(" ")}  |'+''.join(chr(x) if 32<=x<127 else '.' for x in b)+'|')
    def leitor(s):
        buf=bytearray(); ult=time.time()
        while not s.fim:
            try: b=s.ser.read(s.ser.in_waiting or 1)
            except Exception as e: s.diz(f'!! porta: {e}'); s.fim=True; return
            if b:
                s.rx+=b; s.ult=time.time()
                if s.mudo: buf.clear(); continue
                s.bin.write(b); buf+=b; ult=s.ult
            # mostra por mensagem (ate CR) ou quando parar
            while 13 in buf and not s.cru:
                i=buf.index(13)+1; s.dados('<',bytes(buf[:i])); del buf[:i]
            if buf and time.time()-ult>.12: s.dados('<',bytes(buf)); buf.clear()
    def manda(s,b): s.ser.write(b); s.ser.flush(); s.dados('>',b)
    def byte(s,i,t=1.0):
        f=time.time()+t
        while time.time()<f:
            if len(s.rx)>i: return s.rx[i]
            time.sleep(.001)
        return None
    def quieto(s,n,m=60):
        f=time.time()+m; s.ult=max(s.ult,time.time()-n/2 if not s.ult else s.ult)
        while time.time()<f:
            if time.time()-s.ult>=n: return True
            time.sleep(.01)
        return False
    def espera(s,txt,m,ini):
        f=time.time()+m
        while time.time()<f:
            if txt.encode() in s.rx[ini:]: return True
            time.sleep(.02)
        return False
    def chave(s,c):
        """ESC (volta ao standby), acha o instante em que a ROM le a serial e manda '{'+c 90 ms depois"""
        i=len(s.rx); s.manda(b'0')
        if s.byte(i,2) is None: s.diz('!! sem resposta ao ESC; nao mando o comando'); return None
        t0=time.time(); s.quieto(1.2,20)
        # a ROM le a cada 200 ms contados do ESC: manda no meio de um intervalo
        n=int((time.time()-t0)/.2)+2; time.sleep(max(0,t0+n*.2+.09-time.time()))
        i=len(s.rx); s.cru=True; s.manda(b'{'+c); return i
    def lesetup(s,arq):
        i=s.chave(b'R')
        try:
            if i is None: return
            a=s.byte(i,2)
            if a!=0x2a: s.diz(f'!! {{R respondeu {a}'); return
            if s.byte(i+23,2) is None: s.diz('!! setup incompleto'); return
            d=bytes(s.rx[i+1:i+22]); c,k=s.rx[i+22],s.rx[i+23]; ok=c==0x43 and k==sum(d)&255
            s.diz(f'setup {d.hex(" ")} soma {"OK" if ok else "ERRADA"}')
            if ok: open(os.path.join(s.d,os.path.basename(arq)),'wb').write(d)
        finally: time.sleep(.2); s.cru=False
    def gravasetup(s,arq):
        d=open(os.path.join(s.d,os.path.basename(arq)),'rb').read(); d=d+b'\0'*(22-len(d))
        if len(d)!=22: s.diz('!! o setup tem de ter 21 ou 22 bytes'); return
        i=s.chave(b'S')
        try:
            if i is None: return
            a=s.byte(i,2)
            if a!=0x2a: s.diz(f'!! {{S respondeu {a}'); return
            for n,x in enumerate(d):
                s.ser.write(bytes([x])); e=s.byte(i+1+n,1)
                if e!=(x+1)&255: s.diz(f'!! eco errado no byte {n}: {e}; parei (o aparelho nao grava)'); return
            s.diz('setup enviado; final '+str(s.byte(i+23,2)))
        finally: time.sleep(.2); s.cru=False
    def versao(s):
        i=s.chave(b'L')
        try:
            if i is None: return None
            if s.byte(i+1,2) is None or s.rx[i]!=0x2a: s.diz('!! {L sem resposta'); return None
            time.sleep(.15); r=bytes(s.rx[i+2:]).split(b'\r')[0].decode('latin1'); v=r if r[:1]=='T' and '.' in r else ''
            s.diz('ROM: '+('Tabajara '+v if v else 'original, sem monitor')); return v
        finally: time.sleep(.1); s.cru=False
    def mon(s,p):
        h=lambda x:int(x,16); c=p[0]; arq=lambda n:os.path.join(s.d,os.path.basename(n))
        if c=='entra':
            v=s.versao()
            if not v: return
            i=s.chave(b'M'); s.mudo=True; f=Fio(s); f.i=i
            if f.rx(2,2)!=b'*M': s.mudo=s.cru=False; s.diz('!! nao entrou no monitor'); return
            s.m=simmon.Monitor(f); s.q=soquete.Soquete(s.m); s.m.velocidade(int(p[1]) if len(p)>1 else 38400); s.diz('monitor %s a %d'%(s.m.ident(),s.m.bps)); return
        if s.m is None: s.diz('!! fora do monitor'); return
        t=time.time()
        if c=='sai': s.m.fim(); s.m=s.q=None; s.mudo=s.cru=False; s.diz('monitor encerrado')
        elif c=='le': d=s.m.le(h(p[1]),h(p[2]),int(p[3])); open(arq(p[4]),'wb').write(d); s.diz('lidos %d bytes em %.1f s, md5 %s'%(len(d),time.time()-t,hashlib.md5(d).hexdigest()))
        elif c=='grava': d=open(arq(p[3]),'rb').read(); s.m.grava(h(p[1]),h(p[2]),d); s.diz('gravados %d bytes em %.1f s'%(len(d),time.time()-t))
        elif c=='in': s.diz('porta %s = %02X'%(p[1],s.m.ent(h(p[1]))))
        elif c=='out': s.m.sai(h(p[1]),h(p[2])); s.diz('porta %s <- %s'%(p[1],p[2]))
        elif c=='chama': a=[h(x) for x in p[1:]]; s.diz('AX=%04X'%s.m.chama(*a[:4],**({'cx':a[4]} if len(a)>4 else {})))
        else: s.diz('!! mon '+c+'?')
    def chip(s,p):
        if s.q is None: s.diz('!! fora do monitor'); return
        c=p[0]; q=s.q; t=time.time(); arq=lambda n:os.path.join(s.d,os.path.basename(n))
        if c=='monta': q.monta(int(p[1]),int(p[2]),[int(x) for x in p[3:]]); s.diz('chip de %d bytes, %d pinos'%(1<<q.bits,q.pinos))
        elif c=='liga': q.liga(float(p[1]) if len(p)>1 else 5.0); s.diz('soquete ligado, %.1f V'%q.volt)
        elif c=='desliga': q.desliga(); s.diz('soquete desligado')
        elif c=='tensao': q.tensao(float(p[1])); s.diz('%.1f V'%q.volt)
        elif c=='le': d=q.le(); open(arq(p[1]),'wb').write(d); s.diz('chip lido: %d bytes em %.1f s, md5 %s, FF=%d 00=%d'%(len(d),time.time()-t,hashlib.md5(d).hexdigest(),d.count(255),d.count(0)))
        elif c=='grava': d=open(arq(p[1]),'rb').read(); q.grava(d); s.diz('chip gravado: %d bytes em %.1f s'%(len(d),time.time()-t))
        elif c=='confere': d=open(arq(p[1]),'rb').read(); r=q.le(0,len(d)); e=[i for i in range(len(d)) if d[i]!=r[i]]; s.diz('confere: '+('IGUAL' if not e else '%d diferentes, 1o em %05X: era %02X, veio %02X'%(len(e),e[0],d[e[0]],r[e[0]]))+' (%.1f s)'%(time.time()-t))
        else: s.diz('!! chip '+c+'?')
    def banca(s,p):
        if s.m is None: s.diz('!! fora do monitor'); return
        c=p[0]; b=getattr(s,'b',None); t=time.time(); arq=lambda n:os.path.join(s.d,os.path.basename(n)); dt=lambda: ' (%.1f s)'%(time.time()-t)
        if c=='liga': b.liga(float(p[1]) if len(p)>1 else 5.0); s.diz('ligado, %.1f V'%s.q.volt)
        elif c=='desliga': b.desliga(); s.diz('desligado')
        elif c=='le': d=b.le(); open(arq(p[1]),'wb').write(d); s.diz('lidos %d bytes, md5 %s, FF=%d 00=%d'%(len(d),hashlib.md5(d).hexdigest(),d.count(255),d.count(0))+dt())
        elif c=='grava': d=open(arq(p[1]),'rb').read(); b.grava(d); s.diz('gravados %d bytes'%len(d)+dt())
        elif c=='confere': e=b.confere(open(arq(p[1]),'rb').read()); s.diz('confere: '+('IGUAL' if not e else '%d diferentes: %s'%(len(e),['%05X era %02X veio %02X'%x for x in e[:4]]))+dt())
        elif c=='bateria': s.diz('bateria: '+b.bateria()+dt())
        elif c=='retencao': e=b.retencao(float(p[1])); s.diz('retencao: '+('nenhum byte mudou' if not e else '%d bytes mudaram'%len(e))+dt())
        elif c=='hora': d,x=b.hora(); s.diz('relogio: %s %s%s'%(d,x['bruto'].hex(' '),' PARADO' if x['parado'] else ''))
        elif c=='acerta': b.acerta(); s.diz('relogio acertado pelo PC')
        else: s.b=chips.Banca(s.q,' '.join(p),s.diz); s.diz('chip: '+s.b.nome)
    def roda(s,f):
        s.diz('== '+os.path.basename(f)); ini=len(s.rx)
        for l in open(f,encoding='utf-8').read().splitlines():
            p=l.split()
            if not p or l.startswith('#'): continue
            c=p[0].lower()
            try:
                if c=='tecla': ini=len(s.rx); s.manda(p[1][:1].encode()); time.sleep(.45)
                elif c=='pausa': time.sleep(float(p[1]))
                elif c=='silencio': s.quieto(float(p[1]),float(p[2]) if len(p)>2 else 60)
                elif c=='espera':
                    m=30.0; q=p[1:]
                    if len(q)>1 and q[-1].replace('.','').isdigit(): m=float(q.pop())
                    s.diz('espera "%s": %s'%(' '.join(q),s.espera(' '.join(q),m,ini)))
                elif c=='lesetup': s.lesetup(p[1])
                elif c=='gravasetup': s.gravasetup(p[1])
                elif c=='versao': s.versao()
                elif c=='mon': s.mon(p[1:])
                elif c=='chip': s.chip(p[1:])
                elif c=='banca': s.banca(p[1:])
                elif c=='nota': s.diz('-- '+' '.join(p[1:]))
                else: s.diz('!! comando desconhecido: '+l)
            except Exception as e: s.diz(f'!! {l}: {e}')
        s.diz('== fim '+os.path.basename(f))
    def principal(s):
        threading.Thread(target=s.leitor,daemon=True).start(); e=os.path.join(s.d,'envio')
        while not s.fim:
            for n in sorted(os.listdir(e)):
                p=os.path.join(e,n)
                if os.path.isfile(p) and n.lower().endswith('.txt'):
                    time.sleep(.2); s.roda(p); shutil.move(p,os.path.join(e,'enviados',time.strftime('%H%M%S_')+n))
            time.sleep(.2)
def main():
    a=argparse.ArgumentParser(); a.add_argument('--port',default=''); a.add_argument('--baud',type=int,default=9600); a.add_argument('--dir',required=True); a=a.parse_args()
    sem_edicao_rapida(); ps=sorted(lp.comports(),key=lambda p:p.device)
    print('Portas deste PC:'); [print('  ',p.device,'-',p.description) for p in ps]
    porta=a.port or (ps[0].device if len(ps)==1 else '')
    while True:
        if not porta:
            porta=input('Qual porta esta no SIMCHECK? (ex.: COM9) ').strip().upper()
            if porta.isdigit(): porta='COM'+porta
        try: ser=serial.Serial(porta,a.baud,timeout=.02,write_timeout=2); break
        except Exception as e: print('Nao abriu',porta,':',e); porta=''
    p=Ponte(ser,a.dir); p.diz(f'== ponte_simcheck_v2 aberta em {porta}, {a.baud} 8N1. Deixe esta janela aberta (Ctrl+C fecha).')
    try: p.principal()
    except KeyboardInterrupt: p.diz('== ponte fechada')
    ser.close()
if __name__=='__main__': main()
