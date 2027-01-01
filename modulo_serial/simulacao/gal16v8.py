# Gerador e leitor de JEDEC da GAL16V8, modo complexo (SYN=1 AC0=1 AC1=1). Tabajara Labs, 2027
COL={2:0,1:2,3:4,18:6,4:8,17:10,5:12,16:14,6:16,15:18,7:20,14:22,8:24,13:26,9:28,11:30}
OL=[19,18,17,16,15,14,13,12]
def gera(eq,assin='SERPAL1',titulo=''):
    """eq: pino -> (ativo_alto, termo_OE ou None, [termos]); termo = {pino:nivel}"""
    F=[0]*2194
    def linha(r,t):
        for c in range(32): F[r*32+c]=1
        for p,v in t.items(): F[r*32+COL[p]+(0 if v else 1)]=0
    for i,o in enumerate(OL):
        if o not in eq: 
            F[2048+i]=1; continue      # OE=0: saida solta
        alto,oe,ts=eq[o]; assert len(ts)<=7,(o,len(ts))
        linha(i*8,oe or {})
        for k,t in enumerate(ts): linha(i*8+1+k,t)
        F[2048+i]=int(alto)
    for i,ch in enumerate(assin.ljust(8)[:8]):
        for b in range(8): F[2056+i*8+b]=ord(ch)>>(7-b)&1
    for i in range(8): F[2120+i]=1
    for i in range(64): F[2128+i]=1
    F[2192]=1; F[2193]=1
    return F
def jed(F,cab):
    c=sum(b<<(i%8) for i,b in enumerate(F))&0xffff
    L=['\x02'+cab,'*QP20','*QF2194','*G0','*F0']
    for i in range(0,2048,32):
        if any(F[i:i+32]): L.append('*L%04d %s'%(i,''.join(map(str,F[i:i+32]))))
    for a,b in((2048,2056),(2056,2120),(2120,2128),(2128,2192),(2192,2193),(2193,2194)): L.append('*L%04d %s'%(a,''.join(map(str,F[a:b]))))
    L+=['*C%04X'%c,'*']; s='\r\n'.join(L)+'\r\n\x03'
    return s+'%04X\r\n'%(sum(map(ord,s))&0xffff)
def le(txt):
    import re
    txt=txt[txt.index('\x02')+1 if '\x02' in txt else 0:]; n=int(re.search(r'QF(\d+)',txt).group(1)); d=re.search(r'\*\s*F([01])',txt); F=[int(d.group(1)) if d else 0]*n
    for m in re.finditer(r'L(\d+)\s+([01\s]+)\*',txt):
        a=int(m.group(1))
        for ch in re.sub(r'\s','',m.group(2)): F[a]=int(ch); a+=1
    c=re.search(r'\*\s*C([0-9A-Fa-f]{4})',txt)
    return F,(int(c.group(1),16) if c else None),sum(b<<(i%8) for i,b in enumerate(F))&0xffff
def texto(F,nomes={}):
    inv={v:k for k,v in COL.items()}; out=[]
    def t(r):
        f=F[r*32:r*32+32]
        if not F[2128+r] or any(f[c]==0 and f[c+1]==0 for c in range(0,32,2)): return None
        return ' & '.join(('' if f[c]==0 else '!')+nomes.get(inv[c],'p%d'%inv[c]) for c in range(0,32,2) if 0 in f[c:c+2]) or '1'
    for i,o in enumerate(OL):
        ts=[x for x in(t(i*8+k) for k in range(1,8)) if x]
        out.append('%s%s = %s ; OE = %s'%('' if F[2048+i] else '!',nomes.get(o,'p%d'%o),' | '.join(ts) or '0',t(i*8) or '0'))
    return out
class Chip:
    """avalia a partir dos fusiveis; ext: pino->nivel imposto de fora"""
    def __init__(s,F): s.F=F; s.p={p:1 for p in range(1,21)}; assert F[2192]==1 and F[2193]==1 and all(F[2120:2128])
    def linha(s,r):
        f=s.F[r*32:r*32+32]
        for p,c in COL.items():
            if f[c]==0 and not s.p[p]: return 0
            if f[c+1]==0 and s.p[p]: return 0
        return 1
    def passo(s,ext,puxa):
        for _ in range(30):
            a=dict(s.p); s.p.update(ext); s.oe={}
            n={}
            for i,o in enumerate(OL):
                oe=s.linha(i*8); s.oe[o]=oe; v=max(s.linha(i*8+k) for k in range(1,8)); v=v if s.F[2048+i] else 1-v
                n[o]=v if oe else puxa.get(o,1)
            s.p.update(n); s.p[1]=s.p[14]     # ligados entre si na placa
            if s.p==a: return True
        return False
