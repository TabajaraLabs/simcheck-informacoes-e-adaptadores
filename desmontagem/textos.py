# Decifra as mensagens da ROM 2.54 (rom.bin) nos enderecos conhecidos e grava textos.txt
# Chave: primeiro byte DFh, chave inicial 62h, menos 2 a cada byte; ^N = N espacos
r=open('rom.bin','rb').read()
def texto(p):
    k=d=0; o=''
    if r[p]==0xDF: k,d=0x62,2; p+=1
    def prox():
        nonlocal p,k
        c=(r[p]-k)&255; k=(k-d)&255; p+=1
        return c
    while len(o)<32:   # o LCD tem 2 x 16
        c=prox()
        if c in(0,0x7D): break
        if c==0x5E: o+=' '*max(0,(prox()-0x30)&255 if d else prox()-0x30); continue
        o+=chr(c) if 32<=c<127 else '{%02X}'%c
    return o
with open('textos.txt','w') as f:
    for l in open('enderecos_textos.txt'):
        a=int(l,16); f.write('%04X |%s|\n'%(a,texto(a)))
