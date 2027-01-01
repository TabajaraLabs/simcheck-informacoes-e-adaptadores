# Gera um patch IPS so com os bytes que mudam. Uso: python3 gera_ips.py original.bin modificada.bin saida.ips
import sys
a,b=(open(f,'rb').read() for f in sys.argv[1:3])
assert len(a)==len(b)<=0xFFFFFF,'tamanhos diferentes'
o=bytearray(b'PATCH'); i=n=t=0
while i<len(a):
    if a[i]==b[i]: i+=1; continue
    j=i
    while j<len(a) and a[j]!=b[j] and j-i<0xFFFF: j+=1
    o+=i.to_bytes(3,'big')+(j-i).to_bytes(2,'big')+b[i:j]; n+=1; t+=j-i; i=j
o+=b'EOF'; open(sys.argv[3],'wb').write(o); print(n,'trechos,',t,'bytes alterados, patch com',len(o),'bytes')
