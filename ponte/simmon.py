# Monitor da ROM Tabajara T1.xx pela serial (lado do PC). Transporte t: t.tx(b), t.rx(n,seg)->bytes, t.limpa(), t.baud(bps)
import struct
CSR={9600:(0xbb,0x0a),38400:(0xcc,0x0a),4800:(0x99,0x0a)}
class Erro(IOError): pass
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
        raise Erro('o monitor não respondeu ao comando %s (veio %r)'%(c,r))
    def ressinc(s):
        for i in range(4):
            s.t.tx(b'\0'*3); x=s.t.rx(64,1.6)       # quadro incompleto: em 1 s o monitor responde '?'
            if x[-1:]==b'?': return
        raise Erro('perdi o contato com o monitor')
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
            else: raise Erro('leitura com erro em %04X:%04X'%(seg,o))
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
            else: raise Erro('gravação com erro em %04X:%04X'%(seg,off+i))
            i+=len(b)
            if anda: anda(i,len(dados))
    def ent(s,porta): s._vai('i',porta); return s._b(s.t.rx(1,1))
    def sai(s,porta,v): s._vai('o',porta,0,v&255)
    def _b(s,r):
        if not r: raise Erro('sem resposta')
        return r[0]
    def chama(s,seg,off,ax=0,bl=0,cx=None,dx=0,si=0,di=0,bp=0,t=5.0):
        if cx is not None or dx or si or di or bp: s.grava(0,s.REGS,struct.pack('<5H',cx or 0,dx,si,di,bp))
        s._vai('C',off,seg,ax,bl); r=s.t.rx(3,t)
        if len(r)!=3 or r[:1]!=b'c': raise Erro('a rotina %04X:%04X não voltou (%r)'%(seg,off,r))
        return r[1]|r[2]<<8
    def velocidade(s,bps):
        if bps==s.bps: return
        c,a=CSR[bps]; s._vai('B',0,0,c,a); s.t.baud(bps); s.t.tx(b'\x55')
        if s.t.rx(1,1)!=b'\xaa': s.t.baud(9600); s.bps=9600; s.ressinc(); raise Erro('não consegui mudar para %d'%bps)
        s.bps=bps
    def fim(s):
        try: s._vai('X')
        finally: s.t.baud(9600); s.bps=9600
