from gal16v8 import *
N={1:'NC1',2:'MA3',3:'MA4',4:'nW',5:'MA10',6:'nREG4',7:'nWR',8:'nRD',9:'TXD',11:'RXD',12:'SCL',13:'SDA',14:'SDAQ',15:'nCEN',16:'OEQ',17:'SCLQ',18:'nLED2',19:'nLED1'}
I={v:k for k,v in N.items()}
def T(**k): return {I[a]:b for a,b in k.items()}
def trinco(q,cond):
    # liga com escrita, desliga com leitura; escrito de modo a nao ter pulsos espurios
    sel=dict(nREG4=0,MA4=1,MA3=0,**cond)
    return [T(nWR=0,**sel),{I[q]:1,I['nRD']:1}]+[{I[q]:1,I[a]:1-b} for a,b in sel.items()]
EQ={12:(1,None,[T(SCLQ=1)]),
    13:(1,T(OEQ=1,SDAQ=0),[T(SDAQ=1)]),   # coletor aberto: o 1 vem de R1
    14:(1,None,trinco('SDAQ',dict(nW=1,MA10=0))),
    16:(1,None,trinco('OEQ',dict(nW=1,MA10=1))),
    17:(1,None,trinco('SCLQ',dict(nW=0))),
    15:(0,None,[T(nREG4=0,MA4=0,MA3=0)]),
    18:(0,None,[T(TXD=0)]),
    19:(0,None,[T(RXD=1)])}
if __name__=='__main__':
    F=gera(EQ,'SERPAL11')
    cab='SERPAL v1.01 - GAL16V8 - modulo serial do SIMCHECK (INN-8448-11)\r\nTabajara Labs - 01/01/2027 - equacoes reconstruidas, nao e copia da PEEL'
    s=jed(F,cab); open('SERPAL_GAL16V8_v1.01.jed','w',newline='').write(s)
    G,c,k=le(s); assert G==F and c==k; print('checksum %04X'%c); print('\n'.join(texto(G,N)))
