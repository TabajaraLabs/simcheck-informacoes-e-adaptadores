import uuid,sys
NOVO=True

G=2.54
_n=[0]
def U(): _n[0]+=1; return str(uuid.uuid5(uuid.NAMESPACE_URL,'tabajara-serial-%s-%d'%(QUAL,_n[0])))
libs={};inst=[];itens=[];ROOT=U()
def pin(n,name,x,y,a,l=2.54): return f'(pin passive line (at {x} {y} {a}) (length {l}) (name "{name}" (effects (font (size 1.1 1.1)))) (number "{n}" (effects (font (size 1.1 1.1)))))'
def pl(*p,w=0.254,f='none'): return '(polyline (pts '+' '.join(f'(xy {a} {b})' for a,b in p)+f') (stroke (width {w}) (type default)) (fill (type {f})))'
def rect(a,b,c,d): return f'(rectangle (start {a} {b}) (end {c} {d}) (stroke (width 0.254) (type default)) (fill (type background)))'
P={}  # simbolo -> unidade -> {pino:(x,y)}
def sym(nome,ref,units,ocultar_nomes=False,ocultar_num=False):
    P[nome]={}
    s=f'(symbol "SER:{nome}" (pin_numbers (hide {"yes" if ocultar_num else "no"})) (pin_names (offset 0.5) (hide {"yes" if ocultar_nomes else "no"})) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "{ref}" (at 0 0 0) (effects (font (size 1.27 1.27)))) (property "Value" "{nome}" (at 0 0 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))'
    for i,(graf,pins) in enumerate(units,1):
        P[nome][i]={str(p[0]):(p[2],p[3]) for p in pins}
        s+=f'(symbol "{nome}_{i}_1" '+' '.join(graf)+' '+' '.join(pin(*p) for p in pins)+')'
    libs[nome]=s+')'
def caixa(nome,ref,esq,dirr,larg):
    h=max(len(esq),len(dirr)); top=(h//2)*G
    ps=[(n,t,-larg-G,top-i*G,0) for i,(n,t) in enumerate(esq)]+[(n,t,larg+G,top-i*G,180) for i,(n,t) in enumerate(dirr)]
    sym(nome,ref,[([rect(-larg,top+G,larg,top-h*G)],ps)])
sym('R','R',[([rect(-1.016,2.54,1.016,-2.54)],[(1,'',0,3.81,270,1.27),(2,'',0,-3.81,90,1.27)])],True,True)
sym('C','C',[([pl((-2,.7),(2,.7),w=.4),pl((-2,-.7),(2,-.7),w=.4)],[(1,'',0,3.81,270,3.11),(2,'',0,-3.81,90,3.11)])],True,True)
sym('D','D',[([pl((-1.27,-1.27),(1.27,-1.27),(0,1.27),(-1.27,-1.27)),pl((-1.27,1.27),(1.27,1.27))],[('1','K',0,3.81,270,2.54),('2','A',0,-3.81,90,2.54)])],True,True)
sym('LED','D',[([pl((-1.27,1.27),(1.27,1.27),(0,-1.27),(-1.27,1.27)),pl((-1.27,-1.27),(1.27,-1.27)),pl((1.8,.6),(3.2,-.8)),pl((1.8,-.4),(3.2,-1.8))],[('2','A',0,3.81,270,2.54),('1','K',0,-3.81,90,2.54)])],True,True)
def poe(nome,ref,val,x,y,unit=1,rx=3,ry=-1,just='left',vy=2.2):
    x*=G;y*=G;u=U()
    ps=' '.join(f'(pin "{p}" (uuid "{U()}"))' for un in P[nome].values() for p in un)
    inst.append(f'(symbol (lib_id "SER:{nome}") (at {x:.3f} {y:.3f} 0) (unit {unit}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{u}") (property "Reference" "{ref}" (at {x+rx:.3f} {y+ry:.3f} 0) (effects (font (size 1.5 1.5) (bold yes)) (justify {just}))) (property "Value" "{val}" (at {x+rx:.3f} {y+ry+vy:.3f} 0) (effects (font (size 1.27 1.27)) (justify {just}))) (property "Footprint" "{FPS[ref]}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes))) {ps} (instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))')
    return {p:(x/G+a/G,y/G-b/G) for p,(a,b) in P[nome][unit].items()}
def fio(*pts):
    for a,b in zip(pts,pts[1:]):
        itens.append(f'(wire (pts (xy {a[0]*G:.3f} {a[1]*G:.3f}) (xy {b[0]*G:.3f} {b[1]*G:.3f})) (stroke (width 0) (type default)) (uuid "{U()}"))')
def no(p): itens.append(f'(junction (at {p[0]*G:.3f} {p[1]*G:.3f}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
def rot(n,p,a=0):
    j={0:'left',180:'right',90:'left',270:'right'}[a]
    itens.append(f'(global_label "{n}" (shape passive) (at {p[0]*G:.3f} {p[1]*G:.3f} {a}) (effects (font (size 1.27 1.27)) (justify {j})) (uuid "{U()}"))')
def nc(p): itens.append(f'(no_connect (at {p[0]*G:.3f} {p[1]*G:.3f}) (uuid "{U()}"))')
def txt(t,x,y,s=1.8,b=False): itens.append(f'(text "{t}" (exclude_from_sim no) (at {x*G:.3f} {y*G:.3f} 0) (effects (font (size {s} {s}){" (bold yes)" if b else ""}) (justify left top)) (uuid "{U()}"))')
