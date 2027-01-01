# Acertos depois da rota: larguras abaixo do minimo, pads de GND com poucos raios, legenda dos furos. Uso: pos.py placa REF:PINO...
import sys,re
f=sys.argv[1]; s=open(f).read(); n=0
def w(m):
    global n
    if float(m[2])<.2: n+=1; return m[1]+'0.2)'
    return m[0]
s=re.sub(r'(\(segment \(start [^)]*\) \(end [^)]*\) \(width )([\d.]+)\)',w,s)
def fim(s,i):
    k=0;q=False
    while True:
        c=s[i]
        if c=='"' and s[i-1]!='\\': q=not q
        elif not q: k+=(c=='(')-(c==')')
        i+=1
        if k==0 and not q: return i
o='';p=0;z=0;h=0
for m in re.finditer(r'\n\t\(footprint ',s):
    a=m.start()+2;b=fim(s,a);bl=s[a:b];ref=re.search(r'"Reference" "([^"]+)"',bl)[1]
    if ref[0]=='H':
        i=bl.index('(property "Reference"'); j=fim(bl,i); x=bl[i:j].replace('"F.SilkS"','"F.Fab"'); h+=x!=bl[i:j]; bl=bl[:i]+x+bl[j:]
    for a2 in sys.argv[2:]:
        r,pn=a2.split(':')
        if r==ref:
            i=bl.index('(pad "%s" '%pn); j=fim(bl,i)
            if 'zone_connect' not in bl[i:j]: bl=bl[:j-1].rstrip()+'\n\t\t\t(zone_connect 2)\n\t\t)'+bl[j:]; z+=1
    o+=s[p:a]+bl;p=b
s=o+s[p:]; open(f,'w').write(s); print('larguras',n,'pads',z,'furos',h)
