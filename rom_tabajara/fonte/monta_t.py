# Monta a ROM Tabajara T1.02 (2.55): ROM 2.54 original + testes de bancada + monitor + remendos.
# Uso: python3 monta_t.py "ROM ORIGINAL 2.54.BIN" saida.bin [saida.ips]     (precisa do GNU as/ld para x86)
import sys,hashlib,subprocess,os,tempfile,re
AQ=os.path.dirname(os.path.abspath(__file__))
orig,saida=sys.argv[1:3]; d=bytearray(open(orig,'rb').read()); o=bytes(d)
assert hashlib.md5(d).hexdigest()=='fe029bedc1bc7f9c304a8c39dcd44d08','nao e a ROM 2.54 esperada'
T=tempfile.mkdtemp()
def monta(s,end):
    subprocess.check_call(['as','--32','-o',T+'/t.o',os.path.join(AQ,s)]); subprocess.check_call(['ld','-m','elf_i386','-e',hex(end),'-Ttext=%#x'%end,'-o',T+'/t.elf',T+'/t.o'])
    subprocess.check_call(['ld','-m','elf_i386','-e',hex(end),'-Ttext=%#x'%end,'--oformat=binary','-o',T+'/t.bin',T+'/t.o'])
    sy={l.split()[2]:int(l.split()[0],16) for l in subprocess.check_output(['nm',T+'/t.elf']).decode().split('\n') if len(l.split())==3}
    b=open(T+'/t.bin','rb').read(); assert not any(d[end:end+len(b)]),'area ocupada em %#x'%end; d[end:end+len(b)]=b; return end+len(b),sy
def salto(a,t,op=0xE8):
    assert d[a]==0xE8 or op==0xE9,hex(a); r=(t-(a+3))&0xffff; d[a:a+3]=bytes([op,r&255,r>>8])
fim,_=monta('simteste_v1.01.s',0x6D66); ini=(fim+15)&~15; fim2,S=monta('monitor_v1.02.s',ini); assert fim2<=0x8000,hex(fim2)
# F3 no standby: testes de bancada no lugar da DEMO
salto(0xE425,0x6D66,0xE9)
def dec(p):
    k=0x62;r='';p+=1
    while True:
        c=(d[p]-k)&255;k=(k-2)&255;p+=1
        if c in(0,0x7d):return r,c
        r+=chr(c)
t,f=dec(0x3E87); n='F2=TEST SETUP^3F3=TESTE 32 PINO'; k=0x62; p=0x3E88; assert len(n)<=len(t)
for c in n.encode()+bytes([f]): d[p]=(c+k)&255;k=(k-2)&255;p+=1
# serial
salto(0x012F,S['novo_cmd'],0xE9)                      # '{' sozinho ou com letra estranha nao trava mais; {L com a versao; {M
assert d[0x20B:0x20D]==b'\x75\x35'; d[0x20C]=0x58     # erro de linha: ignora o byte em vez de fechar o canal ate desligar
# tela de abertura: a versao no lugar do "2.54", sem atrasar a partida
t,f=dec(0x5643); assert t=='INNOVENTIONS IncSIMCHECK Ver2.54'; k=0x62; p=0x5644
for c in (t[:16]+'SIMCHECK Ver2.55').encode(): d[p]=(c+k)&255;k=(k-2)&255;p+=1
assert dec(0x5643)==(t[:16]+'SIMCHECK Ver2.55',f)
# visor: posicao do cursor sempre conhecida
assert d[0xBCCC:0xBCCF]==b'\xfa\xe6\xa1' and d[0xBC7E:0xBC81]==b'\x50\x51\x06'
salto(0xBCCC,S['hook_cmd'],0xE9); salto(0xBC7E,S['hook_dado'],0xE9)
IMP,PC,DADO,NUM,HEX=0xBDE9,0xBDDF,0xBC7E,0xA500,0xBE8C
def troca(a,era,novo):
    r=(d[a+1]|d[a+2]<<8)+a+3&0xffff; assert d[a]==0xE8 and r==era,(hex(a),hex(r)); salto(a,novo)
for a in(0x08E5,0x08F7,0x090D,0x0923,0x6D3C,0x5B5B,0xAE96,0xA0F8,0x980F,0x285B): troca(a,IMP,PC)           # telas inteiras
for a in(0x09C3,0x0C70,0x1389,0xB658,0xB675,0x337A,0x61D3,0x6101,0xB5EC,0xE338): troca(a,IMP,S['imp_aqui'])   # texto na posicao atual
for a in(0x09DF,0x09E9,0x09F3,0xFC8A,0xFCB8): troca(a,DADO,S['dado_aqui'])
troca(0x338C,HEX,S['hex_aqui']); troca(0x610B,NUM,S['num_aqui']); troca(0x6119,NUM,S['num_aqui']); troca(0x09B9,0xBD72,S['limpa1'])
open(saida,'wb').write(d); print('testes 6D66-%04X, monitor %04X-%04X (%d bytes), livres %d; md5 %s'%(0x6d66+len(open(T+'/t.bin','rb').read())*0+ini-1,ini,fim2-1,fim2-ini,0x8000-fim2,hashlib.md5(d).hexdigest()))
if len(sys.argv)>3:
    ips=b'PATCH'; i=0
    while i<65536:
        if d[i]!=o[i]:
            j=i; u=i
            while j<65536 and j-u<8 and j-i<60000:
                if d[j]!=o[j]: u=j
                j+=1
            ips+=i.to_bytes(3,'big')+(u+1-i).to_bytes(2,'big')+bytes(d[i:u+1]); i=u+1
        else: i+=1
    open(sys.argv[3],'wb').write(ips+b'EOF'); print('ips',len(ips)+3,'bytes')
open(os.path.join(os.path.dirname(os.path.abspath(saida)),'simbolos.txt'),'w').write('\n'.join('%04X %s'%(v,k) for k,v in sorted(S.items(),key=lambda x:x[1]) if 0x6d66<=v<0x8000))
