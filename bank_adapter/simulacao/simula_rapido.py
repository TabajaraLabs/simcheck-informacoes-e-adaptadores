import re,sys,os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'casos.py')).read(); exec(src[:src.index('s=Q(r')])
class F(Q):
    """mesma placa (netlist), memoria indexada por inteiro"""
    M=None
    def prep(s):
        e=s.estado(); vivos=0; m=0
        for b in s.chips:
            if e['q'][b][0] and s.vdd()==1 and b<8: vivos|=1<<b
        if vivos:
            mm=set()
            for b in s.chips:
                if not vivos>>b&1: continue
                m=0
                for x in e['q'][b][1]:
                    n=int(x[1:])
                    m|={8:3<<16,9:3<<18,10:3<<20,11:3<<22}.get(n,(1<<n|1<<(n+8)) if n<8 else 0)
                mm.add(m)
            assert len(mm)==1; m=mm.pop()
        return vivos,m,e['id']
    def key(s,a): return (a&0x3ffff)|((s.p20>>3&1)<<18)|((0 if a&0x80000 else 1)<<19)|((s.p40>>4)<<20)
    def a9(s,a):
        w=0 if a&0x80000 else 1
        return w<<19|((s._b&w) if s._w else s._b)<<18
    def pre(s):
        k=(s.p20,s.p40,s.pa,s.lat)
        if k!=getattr(s,'_k',None):
            s._k=k; s._v=s.prep(); t=s.ctl(); s._ok=t['RAS']=='n' and t['CAS']=='n' and t['P']!=0
            s._c=((s.p40>>4)<<20); s._b=s.p20>>3&1; s._w=not s.p20&2
    def rd(s,u,off,size,_):
        s.pre(); viv,m,idd=s._v; r=0; D=s.D
        for i in range(size):
            a=off+0x40000+i; v=0xff
            if s._ok and viv: v=D.get(((a&0x3ffff)|s._c|s.a9(a))&m,0xff)|(~viv&0xff)
            if not s.aux() and s.p20&0x40:
                for q in idd: v&=~(1<<q)
            r|=v<<(8*i)
        return r
    def wr(s,u,off,size,v,_):
        s.pre(); viv,m,idd=s._v
        if s._ok and viv:
            for i in range(size):
                a=off+0x40000+i; s.D[((a&0x3ffff)|s._c|s.a9(a))&m]=v>>(8*i)&255
    D={}
s=F(r,x,rp,curtos=cu,chips=ch); s.boot(); s.roda(70); s.tecla(1,0); t=time.time(); u=''; led=0; ut=0
while time.time()-t<float(sys.argv[2]):
    s.roda(1); led|=bool(s.estado()['led'])
    w=s.tela()
    if w!=u and (w[4:]!=u[4:] or time.time()-ut>40): ut=time.time(); print('%.0f'%(ut-t),n,'|',w,'| reles',[k for k,v in s.estado()['on'].items() if v],'LED',bool(led),flush=True)
    u=w
    if 'BASIC TEST OK' in w or 'ERROR' in w: break
