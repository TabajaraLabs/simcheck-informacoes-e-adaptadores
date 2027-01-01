# ROM 2.54 (x86, unicorn) <-> firmware do Pico 2 (ELF, Cortex-M33, unicorn), barramento ciclo a ciclo
import os,sys,struct,collections
ELF=sys.argv[1]; SEG=float(sys.argv[2]); FOLGA=int(sys.argv[3]) if len(sys.argv)>3 else 0
H=os.environ['HOME']; D0=H+'/work/ser'; os.chdir(D0); __file__=D0+'/x.py'; sys.path.insert(0,D0); sys.argv=[D0+'/x.py','0','70']
sys.path.insert(0,H+'/work/uc')
exec(open('serial_emu.py').read())
import unicorn.arm_const as A
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_CODE
class Pico:
    def __init__(s,elf):
        d=open(elf,'rb').read(); sh=struct.unpack_from('<I',d,32)[0]; pho=struct.unpack_from('<I',d,28)[0]; phn=struct.unpack_from('<H',d,44)[0]; shn=struct.unpack_from('<H',d,48)[0]
        u=s.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS); u.ctl_set_cpu_model(A.UC_CPU_ARM_CORTEX_M33)
        u.mem_map(0x20000000,0x84000); u.mem_map(0x10000000,0x400000)
        S=[struct.unpack_from('<10I',d,sh+40*i) for i in range(shn)]
        # segmentos: carrega no endereco VIRTUAL (o boot copia da flash para a RAM)
        for i in range(phn):
            t,off,va,pa,fs,ms,fl,al=struct.unpack_from('<8I',d,pho+32*i)
            if t==1 and fs: u.mem_write(va,d[off:off+fs])
        s.sym={}
        for x in S:
            if x[1]==2:
                st=S[x[6]][4]
                for o in range(x[4],x[4]+x[5],16):
                    n,v,sz=struct.unpack_from('<3I',d,o); nm=d[st+n:d.index(b'\0',st+n)].decode(); s.sym[nm]=(v,sz)
        s.N=s.sym['N'][0]; s.t=0; s.onda=[]; s.out=0; s.oe=0; s.hist=[]; s.lat=[]
        u.mmio_map(0xd0000000,0x1000,s.le,None,s.es,None)
        u.hook_add(UC_HOOK_CODE,s.tic)
        u.reg_write(A.UC_ARM_REG_SP,0x20081000); s.pc=s.sym['barramento'][0]|1
        s.ocioso=(1<<15)|(1<<16)|(1<<17)|(1<<14)
        s.p=s.ocioso
    def tic(s,u,a,n,_): s.t+=1
    def nivel(s):
        while s.onda and s.onda[0][0]<=s.t: s.p=s.onda.pop(0)[1]
        return s.p
    def le(s,u,o,n,_):
        if o==4: return s.nivel()
        if o==0x10: return s.out
        if o==0x30: return s.oe
        raise Exception('SIO le %x'%o)
    def es(s,u,o,n,v,_):
        if o==0x28: s.out^=v; s.hist.append((s.t,'out',s.out&255))
        elif o==0x20: s.out&=~v
        elif o==0x38: s.oe|=v; s.hist.append((s.t,'oe',s.oe&255))
        elif o==0x40: s.oe&=~v; s.hist.append((s.t,'oe',s.oe&255))
        else: raise Exception('SIO es %x'%o)
    def corre(s,ate):
        while s.t<ate:
            s.u.emu_start(s.pc,0xffffffff,count=max(1,ate-s.t)); s.pc=s.u.reg_read(A.UC_ARM_REG_PC)|1
    def ciclo(s,port,rd,dado,w,ma10):
        """um acesso de E/S: devolve o dado que a CPU le (None = ninguem respondeu)"""
        def g(byte,reg4,nrd,nwr,d=None):
            p=(port&3)<<8|(byte>>2&7)<<10|ma10<<13|w<<14|reg4<<15|nrd<<16|nwr<<17; return p|(d if d is not None else 0xA5 if nrd else 0)
        t=s.t+3; L=port&255; C=port>>8; s.hist=[]
        s.onda=[(t,g(L,1,1,1)),(t+4,g(L,0,1,1))]
        T=t+4+FOLGA                                   # FOLGA: instrucoes entre a selecao e o -RD/-WR
        if rd: s.onda+=[(T,g(L,0,0,1)),(T+12,g(C,0,0,1)),(T+60,g(C,0,1,1)),(T+62,g(C,1,1,1)),(T+66,s.ocioso)]
        else: s.onda+=[(T,g(L,0,1,0,dado)),(T+12,g(C,0,1,0,dado)),(T+60,g(C,0,1,1,dado)),(T+62,g(C,1,1,1)),(T+66,s.ocioso)]
        s.corre(T+60); oe=s.oe&255; v=s.out&255
        if rd and oe==255:
            pr=max([x[0] for x in s.hist if x[1]=='oe' and x[2]==255][:1]+[x[0] for x in s.hist if x[1]=='out']); s.lat.append((port,pr-T))
        s.corre(T+260); solta=[x[0] for x in s.hist if x[1]=='oe' and x[2]==0]
        assert not s.oe,'barramento preso'
        if solta: s.solta=max(getattr(s,'solta',0),solta[0]-(T+60))
        assert rd or not any(x[1]=='oe' for x in s.hist),'acionou o barramento numa escrita'
        return v if oe==255 else None
    def mem(s,o,n): return bytes(s.u.mem_read(s.N+o,n))
    def u32(s,o): return struct.unpack('<I',s.mem(o,4))[0]
    def pc_manda(s,b):
        e=s.u32(4352); s.u.mem_write(s.N+(e&255),bytes([b])); s.u.mem_write(s.N+4352,struct.pack('<I',(e+1)&0xffffffff))
    def pc_recebe(s):
        e,q=s.u32(4360),s.u32(4364); o=bytearray()
        while q!=e: o+=s.mem(256+(q&4095),1); q=q+1&0xffffffff
        s.u.mem_write(s.N+4364,struct.pack('<I',q)); return bytes(o)
P=Pico(ELF); assert P.sym['N'][1] in(4524,),P.sym['N']
ee=[0]*128; ee[:8]=[0xBF,0x61,1,0x61,0,0,0,0x10]; ee[11]=1
P.u.mem_write(P.N+4376,bytes([1,1,0])+bytes(ee)+bytes([1,1,1]))
class M(S):
    mudo=collections.Counter(); ac=0
    def b(s,port,rd,d=0):
        s.ac+=1; w=s.ctl()['W']; return P.ciclo(port,rd,d,1 if w=='n' else w,s.p40>>4&1)
    def inp(s,u,port,size,_):
        if port>>5&7==4:
            v=s.b(port,1)
            if v is not None: return v
            s.mudo[hex(port)]+=1
            if 0x888<=port<=0x88b: return S.inp(s,u,port,size,_)
            return 0xff
        return S.inp(s,u,port,size,_)
    def outp(s,u,port,size,v,_):
        if port>>5&7==4:
            s.b(port,0,v&255)
            for c in P.pc_recebe(): s.tx(c)
            if not 0x888<=port<=0x88b: return
        return S.outp(s,u,port,size,v,_)
ch={b:dict(t=64) for b in range(8)}; s=M(r,N[0],N[1],chips=ch); sys.stdout.reconfigure(line_buffering=True)
vis=[]; s.boot()
for _ in range(int(SEG)):
    s.roda(1); t=s.tela()
    if not vis or vis[-1]!=t: vis.append(t)
print('telas:',[v.encode('ascii','replace').decode() for v in vis][:8])
print('RAM 700h:',bytes(s.u.mem_read(0x700,22)).hex(' ')); print('EEPROM  :',bytes(ee[1:23]).hex(' ')); print('acessos',s.ac,'sem resposta (esperado):',dict(s.mudo))
L=collections.defaultdict(list)
for p,x in P.lat: L[hex(p)].append(x)
print('instrucoes ARM do -RD ate o dado pronto:',{k:(min(v),max(v)) for k,v in L.items()},'| do fim do -RD ate soltar: max',P.solta)
a=len(s.msgs or []); 
for c in b'{R': P.pc_manda(c)
s.roda(40); print('{R ->',b''.join(m for m,p,t in s.msgs[a:])[:40])
novo=[0x61,1,0x61,0,0,0,0x10]+[(37*i+5)&255 for i in range(15)]; a=len(s.msgs)
for c in b'{S'+bytes(novo): P.pc_manda(c)
s.roda(150); m=list(P.mem(4379,128)); dif=[i for i in range(22) if m[1+i]!=novo[i]]
print('{S gravou; bytes diferentes do enviado (esperado: so o 8, que a ROM zera):',dif,'assinatura %02X'%m[0],'gravacoes',P.u32(4520)); print('ecos',b''.join(m for m,p,t in s.msgs[a:])[:30])
