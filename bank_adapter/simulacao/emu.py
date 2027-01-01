# Emula SIMCHECK + Bank Adapter o suficiente para conferir a ROM
import sys; sys.path.insert(0,__import__('os').environ['HOME']+'/work/uc')
from unicorn import *; from unicorn.x86_const import *
class Sim:
    def __init__(s,rom,**k):
        s.u=u=Uc(UC_ARCH_X86,UC_MODE_16)
        u.mem_map(0,0x10000); u.mem_map(0xF0000,0x10000); u.mem_write(0xF0000,rom)
        u.mem_map(0x10000,0x30000)
        u.mmio_map(0x40000,0x80000,s.rd,None,s.wr,None)
        u.mem_map(0xC0000,0x30000)
        s.p20=s.p40=s.pa=0; s.pc=0; s.lcd=[' ']*128; s.cur=0; s.pb=0; s.key=0xF0
        s.q=0; s.lat=0; s.mem={}; s.log=[]; s.acc=[]; s.k=k
        s.chips=k.get('chips',{}); s.adapt=k.get('adapt','bank'); s.wire=k.get('wire'); s.n=0; s.cg=False
        s.bridge=k.get('bridge',False)
        u.hook_add(UC_HOOK_INSN,s.inp,aux1=UC_X86_INS_IN); u.hook_add(UC_HOOK_INSN,s.outp,aux1=UC_X86_INS_OUT)
        u.hook_add(UC_HOOK_INTR,lambda *a:None)
    def aux(s): return s.pa>>4&1
    def vdd(s): return 0 if s.pa&8 else 1
    def linhas(s,a):
        """niveis no conector para o ciclo de endereco fisico a: (linha,coluna)"""
        A=[(a>>i&1, a>>(i+8)&1) for i in range(8)]
        A.append((a>>16&1,a>>17&1))
        pa19=0 if a&0x80000 else 1; pa18=(s.p20>>3&1) if s.p20&2 else (s.p20>>3&1)&pa19
        A.append((pa18,pa19)); A.append((s.p40>>4&1,s.p40>>5&1)); A.append((s.p40>>6&1,s.p40>>7&1))
        return A
    def ctl(s):
        fr=s.p20&3
        return dict(RAS={3:'n',1:'n',2:0,0:1}[fr],CAS=('n' if not s.p20&4 else 1-(s.p40&1)),W=('n' if not s.p20&16 else s.p40>>1&1),P=0 if not s.p20&0x40 else 1)
    def relay(s):
        id_on=not(s.lat&1); m18=bool(s.lat&2)
        if not s.vdd(): return True,False
        if s.bridge: m18=True
        return id_on,m18
    def cell(s,a,b):
        c=s.chips[b]; A=s.linhas(a); op=c.get('aberta',[])
        n=8 if c['t']==64 else 9 if c['t']==256 else 10
        return tuple(A[i] if i not in op else (1,1) for i in range(n))
    def viva(s,b):
        c=s.chips.get(b)
        if not c or not s.vdd(): return False
        idon,m18=s.relay()
        if s.adapt=='bank':
            if m18!=(c['t']>256): return False
            if b==4 and idon: return False
        return True
    def acesso(s,a,wr,v):
        t=s.ctl(); par=t['P']==0
        r=0xff
        if t['RAS']=='n' and t['CAS']=='n':
            for b in ([8] if par else range(8)):
                bit=0 if b==8 else b
                if not s.viva(b): continue
                c=s.cell(a,b)
                if wr: s.mem[(b,c)]=v>>bit&1
                else:
                    x=s.mem.get((b,c),1)
                    if s.chips[b].get('preso') is not None: x=s.chips[b]['preso']
                    if not x: r&=~(1<<bit)
        if not wr:
            if s.adapt!='none':
                dq={'bank':4,'x1':7,'x4':6,'zip':5}[s.adapt]
                on=s.relay()[0] if s.adapt=='bank' else True
                if on and not s.aux() and not par: r&=~(1<<dq)
            if s.wire and not par and s.nivel(s.wire,a)==0: r&=~1
        return r
    def nivel(s,w,a):
        t=s.ctl(); A=s.linhas(a)
        if w[0]=='A' and w[1:].isdigit(): return A[int(w[1:])][1]
        if w=='AUX1': return s.aux()
        if w=='GND': return 0
        if w=='VCC': return 1
        x=t[w]; return 1 if x=='n' else x
    def rd(s,u,off,size,_):
        a=off+0x40000; r=0
        for i in range(size): r|=s.acesso(a+i,False,0)<<(8*i)
        s.reg(a,'R',None); return r
    def wr(s,u,off,size,v,_):
        a=off+0x40000
        for i in range(size): s.acesso(a+i,True,v>>(8*i)&255)
        s.reg(a,'W',v&0xff)
    def reg(s,a,op,v):
        if len(s.acc)<200000: s.acc.append((a,op,v,s.p20,s.p40,s.aux()))
    def inp(s,u,port,size,_):
        if port==0xa2: return s.key|s.pc&15
        if port in(0x888,0x889,0x88a): return 0xff
        if port==0xa1: return 0
        return 0xff
    def outp(s,u,port,size,v,_):
        v&=0xff
        if port==0x20: s.p20=v
        elif port==0x40: s.p40=v
        elif port==0xa0:
            up=v&0x10 and not s.pa&0x10; s.pa=v
            if up and s.vdd(): s.lat=(s.p40>>6&1)|((s.p40>>4&1)<<1)
            if not s.vdd(): s.lat=0
        elif port==0xa1: s.pb=v
        elif port==0xa3 and not v&0x80:
            b=v>>1&7; o=s.pc; s.pc=(s.pc|1<<b) if v&1 else s.pc&~(1<<b)
            if b==2 and o&4 and not v&1:
                if s.pc&2:
                    if not s.cg: s.lcd[s.cur&127]=chr(s.pb) if s.pb>=32 else '#'; s.cur+=1
                elif s.pb&0x80: s.cur=s.pb&0x7f; s.cg=False
                elif s.pb&0x40: s.cg=True
                elif s.pb==1: s.lcd=[' ']*128; s.cur=0
    def tela(s): return ''.join(s.lcd[:16])+'|'+''.join(s.lcd[0x40:0x50])
    def irq(s):
        u=s.u
        if not u.reg_read(UC_X86_REG_EFLAGS)&0x200: return False
        sp=u.reg_read(UC_X86_REG_SP); ss=u.reg_read(UC_X86_REG_SS)
        for v in(u.reg_read(UC_X86_REG_EFLAGS),u.reg_read(UC_X86_REG_CS),u.reg_read(UC_X86_REG_IP)):
            sp=(sp-2)&0xffff; u.mem_write(ss*16+sp,int(v&0xffff).to_bytes(2,'little'))
        u.reg_write(UC_X86_REG_SP,sp); u.reg_write(UC_X86_REG_EFLAGS,u.reg_read(UC_X86_REG_EFLAGS)&~0x200)
        u.reg_write(UC_X86_REG_CS,0xF000); u.reg_write(UC_X86_REG_IP,0xAB6C); return True
    def roda(s,ticks,ins=60000):
        u=s.u
        for _ in range(ticks):
            u.emu_start((u.reg_read(UC_X86_REG_CS)<<4)+u.reg_read(UC_X86_REG_IP),0xffffffff,count=ins)
            for _ in range(200):
                if s.irq(): break
                u.emu_start((u.reg_read(UC_X86_REG_CS)<<4)+u.reg_read(UC_X86_REG_IP),0xffffffff,count=7)
    def boot(s):
        s.u.reg_write(UC_X86_REG_CS,0xF000); s.u.reg_write(UC_X86_REG_IP,0x8000)
        s.u.reg_write(UC_X86_REG_SS,0)
    def tecla(s,k,t=3):
        s.key={1:0xE0,2:0xD0,3:0xB0,4:0x70}[k]; s.roda(1); s.key=0xF0; s.roda(t)
