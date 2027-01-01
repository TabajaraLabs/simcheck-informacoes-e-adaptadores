# Monta a ROM de teste: original + codigo em 6D66h, DEMO -> teste, texto do standby
import sys,hashlib,subprocess
orig,saida,binf=sys.argv[1:4]
d=bytearray(open(orig,'rb').read())
assert hashlib.md5(d).hexdigest()=='fe029bedc1bc7f9c304a8c39dcd44d08','ROM original diferente'
b=open(binf,'rb').read()
A=0x6D66
assert len(b)<=0x8000-A and not any(d[A:A+len(b)]),'area ocupada'
d[A:A+len(b)]=b
# E425h: jmp 6D66h
rel=(A-(0xE425+3))&0xFFFF
d[0xE425:0xE428]=bytes([0xE9,rel&255,rel>>8])
# texto cifrado 3E87h
def dec(p):
    k=0x62;o='';p+=1
    while True:
        c=(d[p]-k)&255;k=(k-2)&255;p+=1
        if c in(0,0x7d):return o,c
        o+=chr(c)
t,fim=dec(0x3E87); print(repr(t),fim)
n='F2=TEST SETUP^3F3=TESTE 32 PINO'
assert len(n)<=len(t)
k=0x62;p=0x3E88
for c in n.encode()+bytes([fim]):
    d[p]=(c+k)&255;k=(k-2)&255;p+=1
print(repr(dec(0x3E87)[0]))
open(saida,'wb').write(d)
print(len(b),'bytes de codigo; md5',hashlib.md5(d).hexdigest())
