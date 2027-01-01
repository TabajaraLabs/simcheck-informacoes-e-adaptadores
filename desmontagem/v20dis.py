import capstone,sys,pickle,collections
from capstone import x86
rom=open('rom.bin','rb').read()
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_16); md.detail=True
BASE=0  # offset=IP, CS=F000
ins={}; calls=collections.defaultdict(set); jumps=collections.defaultdict(set)
R8=['al','cl','dl','bl','ah','ch','dh','bh'];R16=['ax','cx','dx','bx','sp','bp','si','di']
def modrm(a):
    m=rom[a];mod=m>>6;rm=m&7
    base=['bx+si','bx+di','bp+si','bp+di','si','di','bp','bx'][rm]
    if mod==3: return None,1
    if mod==0 and rm==6: return f'[{rom[a+1]|rom[a+2]<<8:#x}]',3
    if mod==0: return f'[{base}]',1
    if mod==1: return f'[{base}+{rom[a+1]:#x}]',2
    return f'[{base}+{rom[a+1]|rom[a+2]<<8:#x}]',3
def nec(a):
    op=rom[a+1]
    if 0x10<=op<=0x1f:
        nm=['test1','clr1','set1','not1'][(op>>1)&3];w=op&1;e,n=modrm(a+2)
        if e is None: e=(R16 if w else R8)[rom[a+2]&7]
        sz=2+n
        src='cl'
        if op&8: src=str(rom[a+sz]); sz+=1
        return sz,'nec_'+nm,f'{e}, {src}'
    names={0x20:'add4s',0x22:'sub4s',0x26:'cmp4s'}
    if op in names: return 2,'nec_'+names[op],''
    if op in(0x28,0x2a):
        e,n=modrm(a+2); return 2+n,'nec_rol4' if op==0x28 else 'nec_ror4',e or R8[rom[a+2]&7]
    if op in(0x31,0x33): return 3,'nec_ins' if op==0x31 else 'nec_ext',f'{R8[rom[a+2]&7]}, {R8[(rom[a+2]>>3)&7]}'
    if op in(0x39,0x3b): return 4,'nec_ins' if op==0x39 else 'nec_ext',f'{R8[rom[a+2]&7]}, {rom[a+3]}'
    if op==0xff: return 3,'nec_brkem',hex(rom[a+2])
    return None
def trace(entry):
    st=[entry]
    while st:
        a=st.pop()
        while 0<=a<0x10000 and a not in ins:
            if rom[a]==0x0f:
                n=nec(a)
                if n: ins[a]=n; a+=n[0]; continue
                break
            i=next(md.disasm(rom[a:a+8],a,1),None)
            if not i: break
            ins[a]=(i.size,i.mnemonic,i.op_str)
            m=i.mnemonic
            tgt=None
            if m in('call','jmp') or m.startswith('j') or m.startswith('loop'):
                if i.operands and i.operands[0].type==x86.X86_OP_IMM and m not in('ljmp','lcall'):
                    tgt=i.operands[0].imm&0xffff
                    (calls if m=='call' else jumps)[tgt].add(a); st.append(tgt)
            if m in('ljmp',):
                if i.bytes[0]==0xea and i.bytes[3:5]==b'\x00\xf0': st.append(i.bytes[1]|i.bytes[2]<<8)
                break
            if m in('jmp','ret','retf','iret','hlt'): break
            a+=i.size
trace(0x8000); trace(0xAB6C)
textos=[]
for l in open('textos.txt'):
    p=int(l[:4],16); textos.append(p)
orfas=[]
def plausivel(a):
    n=0;p=a
    while n<40 and p<0x10000:
        if p in ins: return n>=2
        if rom[p]==0x0f:
            x=nec(p)
            if not x: return False
            p+=x[0]; n+=1; continue
        i=next(md.disasm(rom[p:p+8],p,1),None)
        if not i or i.mnemonic in('insb','insw','outsb','outsw','hlt','into','aaa','daa','das','aas','arpl','bound','lock add','salc','int1','les','lds') and n<3: return False
        if i.bytes[:2]==b'\x00\x00': return False
        p+=i.size;n+=1
        if i.mnemonic in('ret','jmp','iret'): return n>=2
    return n>=40
for volta in range(30):
    novo=0
    ends=sorted(a+v[0] for a,v in ins.items() if v[1] in('ret','jmp','iret','retf'))
    for e in ends:
        if e in ins: continue
        q=e
        while q<0x10000 and rom[q] in(0x90,0xc3): ins.setdefault(q,(1,'nop' if rom[q]==0x90 else 'ret','')); q+=1
        if q in ins or q>=0x10000: continue
        if rom[q] in (0x50,0x51,0x52,0x53,0x56,0x57,0x26,0xb0,0xb8,0xe8,0x8c,0xba,0xb4,0xb9,0x80,0xfa,0x33,0x06,0x1e,0x3c,0x8a,0xc6,0xbc,0xbb,0xbe,0xbf,0x8b,0x88,0x32,0x02,0x04,0x24,0x0c,0x75,0x74,0xfe,0xf6,0xfc,0xeb,0xe9,0xa0,0x55,0x9c,0x60) and plausivel(q):
            orfas.append(q); trace(q); novo+=1
    if not novo: break
pickle.dump((ins,dict(calls),dict(jumps),orfas),open('dis.pkl','wb'))
cov=sum(v[0] for v in ins.values()); print('ins',len(ins),'bytes',cov,'funcs',len(calls))
def out(f,a,b):
    p=a
    while p<b:
        if p in ins:
            s,m,o=ins[p]
            if p in calls: f.write(f'\n; ===== sub_{p:04X}  <- {len(calls[p])} chamadas\n')
            elif p in jumps: f.write(f'L{p:04X}:\n')
            f.write(f'{p:04X}  {m} {o}\n'); p+=s
        else:
            q=p
            while q<b and q not in ins: q+=1
            chunk=rom[p:q]
            f.write(f'{p:04X}  .dados {len(chunk)} bytes: {chunk[:24].hex()} |{"".join(chr(c) if 32<=c<127 else "." for c in chunk[:60])}|\n'); p=q
with open('raw.asm','w') as f: out(f,0,0x10000)
