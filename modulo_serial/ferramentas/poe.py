# Posiciona as pecas, contorno, textos e classes. Uso: poe.py clone|pico2 cru.kicad_pcb saida.kicad_pcb
import sys,re,uuid,json,os
Q,ENT,SAI=sys.argv[1:4]; U=lambda:str(uuid.uuid4()); OX,OY=50,50; W,H=100,92
L=dict(J1=(10,76.48,180),J2=(90,15.52,0),H1=(5,5,0),H2=(95,5,0),H3=(5,87,0),H4=(95,87,0),LED1=(72,89.5,0),LED2=(79,89.5,0))
if Q=='clone':
    L.update(J3=(55.54,84.26,0),U2=(21,14.5,0),U3=(36,14.5,0),U4=(38,56.5,0),U1=(21,45.5,0),Y1=(35.5,48.5,0),C8=(22.3,41,0),C9=(45.8,48.5,0),C1=(22.3,9.7,0),C3=(37.3,9.7,0),C2=(49,55,90),
      C4=(31.8,55.5,0),C5=(31.8,62.9,0),C6=(31.8,70.4,0),C7=(23,70.4,0),D1=(50,70.5,0),R4=(50,75,0),R1=(21,58,0),R3=(73.5,76.5,90),R2=(80.5,76.5,90))
    L['C2']=(50,61.5,90); L['R3']=(73.3,85.3,90); L['R2']=(80.3,85.3,90)
else:
    L.update(U1=(58.89,90.63,180),D1=(33,76,90),R1=(74.5,85.3,90),R2=(81.5,85.3,90))
s=open(ENT).read(); out=[]; i=0
def rodar(bl,r):
    """soma r aos angulos de pads e textos (no arquivo sao absolutos)"""
    def f(m):
        a=(float(m[4] or 0)+r)%360; return f'{m[1]}(at {m[2]} {m[3]}{" %g"%a if a else ""})'
    bl=re.sub(r'(\(pad "[^"]*" \w+ \w+\s*)\(at (\S+) ([^\s)]+)(?: ([^\s)]+))?\)',f,bl)
    bl=re.sub(r'(\((?:property|fp_text) (?:"(?:[^"\\]|\\.)*"|\w+) "(?:[^"\\]|\\.)*"\s*)\(at (\S+) ([^\s)]+)(?: ([^\s)]+))?\)',f,bl); return bl
def fim(s,i):
    n=0; q=False
    while True:
        c=s[i]
        if c=='"' and s[i-1]!='\\': q=not q
        elif not q: n+=(c=='(')-(c==')')
        i+=1
        if n==0 and not q: return i
p=0; res=''; vis=set()
for m in re.finditer(r'\n\t\(footprint ',s):
    a=m.start()+2; b=fim(s,a); bl=s[a:b]; ref=re.search(r'"Reference" "([^"]+)"',bl)[1]; x,y,r=L[ref]; vis.add(ref)
    if r: bl=rodar(bl,r)
    bl,n=re.subn(r'\(at [^)]*\)',f'(at {OX+x:g} {OY+y:g}{" %g"%r if r else ""})',bl,count=1); assert n
    res+=s[p:a]+bl; p=b
res+=s[p:]; assert vis==set(L),(set(L)^vis)
s=res; g=[]
R=3
def li(a,b): g.append(f'\t(gr_line (start {OX+a[0]} {OY+a[1]}) (end {OX+b[0]} {OY+b[1]}) (stroke (width 0.1) (type default)) (layer "Edge.Cuts") (uuid "{U()}"))')
P=[(R,0),(W-R,0),(W,R),(W,H-R),(W-R,H),(R,H),(0,H-R),(0,R)]   # cantos chanfrados
for k in range(8): li(P[k],P[(k+1)%8])
def txt(t,x,y,z,layer,e=None,just='',rot=0):
    j=' (justify %s)'%(' '.join(filter(None,[just,'mirror' if layer[0]=='B' else '']))) if just or layer[0]=='B' else ''
    g.append(f'\t(gr_text "{t}" (at {OX+x} {OY+y}{" %g"%rot if rot else ""}) (layer "{layer}") (uuid "{U()}") (effects (font (size {z} {z}) (thickness {e or round(z*.16,3)})){j}))')
ver='v1.00'
txt('SIMCHECK SERIAL - '+('CLONE ' if Q=='clone' else 'PICO 2 ')+ver,50,3.2,1.6,'F.SilkS',.26)
txt('Tabajara Labs',50,6,1.4,'F.SilkS',.24)
txt('50 VIAS: SIMCHECK OU PERIFERICO',15.6,46,1.1,'F.SilkS',.18,rot=90); txt('50 VIAS: SIMCHECK OU PERIFERICO',84.6,46,1.1,'F.SilkS',.18,rot=90)
txt('RX',73.3 if Q=='clone' else 69.5,90.2,1.1,'F.SilkS',.2) if 0 else None
txt('Orgulhosamente projetado e construido no Brasil',50,2.9,1.4,'B.Cu',.25)
txt('Tabajara Labs   www.tabalabs.com.br   www.radiotron.com.br',50,5.9,1.3,'B.Cu',.23)
def area(x1,y1,x2,y2):
    g.append(f'\t(zone (net 0) (net_name "") (layer "B.Cu") (uuid "{U()}") (name "TEXTO") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no) (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour allowed) (footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts '+' '.join(f'(xy {OX+a} {OY+b})' for a,b in((x1,y1),(x2,y1),(x2,y2),(x1,y2)))+')))')
area(12,1.2,88,7.4)
import math
def livre(x,y,r=4.6):   # nada de trilha debaixo dos apoios e das cabecas dos parafusos
    pts=' '.join(f'(xy {OX+x+r*math.cos(k*math.pi/8):.3f} {OY+y+r*math.sin(k*math.pi/8):.3f})' for k in range(16))
    for l in('F.Cu','B.Cu'): g.append(f'\t(zone (net 0) (net_name "") (layer "{l}") (uuid "{U()}") (name "TEXTO") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no) (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour allowed) (footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {pts})))')
for h in('H1','H2','H3','H4'): livre(L[h][0],L[h][1])
i=s.rstrip().rindex(')'); open(SAI,'w').write(s[:i].rstrip()+'\n'+'\n'.join(g)+'\n)\n')
def classe(n,w): return dict(name=n,clearance=.2,track_width=w,via_diameter=.8,via_drill=.4,microvia_diameter=.3,microvia_drill=.1,diff_pair_gap=.25,diff_pair_width=.2,diff_pair_via_gap=.25,wire_width=6,bus_width=12,line_style=0,pcb_color='rgba(0, 0, 0, 0.000)',schematic_color='rgba(0, 0, 0, 0.000)',priority=2147483647 if n=='Default' else 0)
n=os.path.basename(SAI)[:-10]
json.dump(dict(board=dict(design_settings=dict(rules=dict(min_clearance=.2,min_track_width=.2,min_via_annular_width=.15,min_via_diameter=.5,min_copper_edge_clearance=.4,min_hole_clearance=.25,min_through_hole_diameter=.3))),meta=dict(filename=n+'.kicad_pro',version=3),net_settings=dict(classes=[classe('Default',.25),classe('Alimentacao',.8)],meta=dict(version=4),netclass_patterns=[dict(netclass='Alimentacao',pattern=p) for p in('V9','+5V','GND','VSYS')])),open(SAI[:-4]+'_pro' if 0 else SAI.replace('.kicad_pcb','.kicad_pro'),'w'),indent=2); print('ok',SAI)
