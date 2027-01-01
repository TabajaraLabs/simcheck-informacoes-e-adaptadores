import uuid,sys
NOVO=sys.argv[2]=='novo'
EN=len(sys.argv)>3 and sys.argv[3]=='en'   # textos em ingles
G=2.54
U=lambda:str(uuid.uuid4())
libs={};inst=[];itens=[];ROOT=U()
def pin(n,name,x,y,a,l=2.54): return f'(pin passive line (at {x} {y} {a}) (length {l}) (name "{name}" (effects (font (size 1.1 1.1)))) (number "{n}" (effects (font (size 1.1 1.1)))))'
def pl(*p,w=0.254,f='none'): return '(polyline (pts '+' '.join(f'(xy {a} {b})' for a,b in p)+f') (stroke (width {w}) (type default)) (fill (type {f})))'
def rect(a,b,c,d): return f'(rectangle (start {a} {b}) (end {c} {d}) (stroke (width 0.254) (type default)) (fill (type background)))'
P={}  # simbolo -> unidade -> {pino:(x,y)}
def sym(nome,ref,units,ocultar_nomes=False,ocultar_num=False):
    P[nome]={}
    s=f'(symbol "BA:{nome}" (pin_numbers (hide {"yes" if ocultar_num else "no"})) (pin_names (offset 0.5) (hide {"yes" if ocultar_nomes else "no"})) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "{ref}" (at 0 0 0) (effects (font (size 1.27 1.27)))) (property "Value" "{nome}" (at 0 0 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))'
    for i,(graf,pins) in enumerate(units,1):
        P[nome][i]={str(p[0]):(p[2],p[3]) for p in pins}
        s+=f'(symbol "{nome}_{i}_1" '+' '.join(graf)+' '+' '.join(pin(*p) for p in pins)+')'
    libs[nome]=s+')'
def caixa(nome,ref,esq,dirr,larg):
    h=max(len(esq),len(dirr)); top=(h//2)*G
    ps=[(n,t,-larg-G,top-i*G,0) for i,(n,t) in enumerate(esq)]+[(n,t,larg+G,top-i*G,180) for i,(n,t) in enumerate(dirr)]
    sym(nome,ref,[([rect(-larg,top+G,larg,top-h*G)],ps)])
sig="VCC /CAS DQ0 A0 A1 DQ1 A2 A3 GND DQ2 A4 A5 DQ3 A6 A7 DQ4 A8 A9 A10 DQ5 /W GND DQ6 A11 DQ7 QP /RAS /CASP DP VCC AUX1 VCC2".split()
caixa('SIP32','J',[],[(i+1,s) for i,s in enumerate(sig)],7.62)
caixa('74HC74','U',[(2,'1D'),(3,'1CLK'),(4,'1/PRE'),(1,'1/CLR'),(12,'2D'),(11,'2CLK'),(10,'2/PRE'),(13,'2/CLR')],[(5,'1Q'),(6,'1/Q'),(9,'2Q'),(8,'2/Q'),(14,'VCC'),(7,'GND')],7.62)
caixa('ZIF20','XU',[(i+1,'E%d'%(i+1)) for i in range(10)],[(20-i,'D%d'%(i+1)) for i in range(10)],5.08)
sym('R','R',[([rect(-1.016,2.54,1.016,-2.54)],[(1,'',0,3.81,270,1.27),(2,'',0,-3.81,90,1.27)])],True,True)
sym('C','C',[([pl((-2,.7),(2,.7),w=.4),pl((-2,-.7),(2,-.7),w=.4)],[(1,'',0,3.81,270,3.11),(2,'',0,-3.81,90,3.11)])],True,True)
sym('D','D',[([pl((-1.27,-1.27),(1.27,-1.27),(0,1.27),(-1.27,-1.27)),pl((-1.27,1.27),(1.27,1.27))],[('1','K',0,3.81,270,2.54),('2','A',0,-3.81,90,2.54)])],True,True)
sym('LED','D',[([pl((-1.27,1.27),(1.27,1.27),(0,-1.27),(-1.27,1.27)),pl((-1.27,-1.27),(1.27,-1.27)),pl((1.8,.6),(3.2,-.8)),pl((1.8,-.4),(3.2,-1.8))],[('2','A',0,3.81,270,2.54),('1','K',0,-3.81,90,2.54)])],True,True)
sym('NPN','Q',[([pl((-.6,1.9),(-.6,-1.9),w=.5),pl((-.6,.6),(2.54,2.54)),pl((-.6,-.6),(2.54,-2.54)),pl((1.1,-2.2),(2.54,-2.54),(1.8,-1.2)),'(circle (center 1 0) (radius 2.8) (stroke (width 0.254) (type default)) (fill (type none)))'],[('2','B',-5.08,0,0,4.48),('1' if NOVO else '3','C',2.54,5.08,270,2.54),('3' if NOVO else '1','E',2.54,-5.08,90,2.54)])],True,True)
polo=lambda c,nc,no:([pl((-2.54,0),(2.2,1.9),w=.4),'(circle (center -2.54 0) (radius 0.4) (stroke (width 0.2) (type default)) (fill (type outline)))','(circle (center 2.54 2.54) (radius 0.4) (stroke (width 0.2) (type default)) (fill (type outline)))','(circle (center 2.54 -2.54) (radius 0.4) (stroke (width 0.2) (type default)) (fill (type outline)))'],[(c,'COM',-5.08,0,0),(nc,'NF',5.08,2.54,180),(no,'NA',5.08,-2.54,180)])
RP=dict(b1='1',b2='16',c1='4',f1='6',a1='8',c2='13',f2='11',a2='9') if NOVO else dict(b1='1',b2='10',c1='3',f1='2',a1='4',c2='8',f2='9',a2='7')
sym('RELE','K',[([rect(-2.54,2.54,2.54,-2.54),pl((-2.54,-1.5),(2.54,1.5))],[(RP['b1'],'',0,5.08,270),(RP['b2'],'',0,-5.08,90)]),polo(RP['c1'],RP['f1'],RP['a1']),polo(RP['c2'],RP['f2'],RP['a2'])],True)
FP={'J1':'Connector_PinHeader_2.54mm:PinHeader_1x32_P2.54mm_Vertical','U1':'Package_DIP:DIP-14_W7.62mm_Socket','C2':'Capacitor_THT:CP_Radial_D5.0mm_P2.50mm','D1':'Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal','LED1':'LED_THT:LED_D5.0mm'}
def fp(ref):
    if not NOVO: return ''
    if ref in FP: return FP[ref]
    if ref[:3]=='BIT': return 'Socket:DIP_Socket-20_W4.3mm_W5.08mm_W7.62mm_W10.16mm_W10.9mm_3M_220-3342-00-0602J'
    return {'K':'Package_DIP:DIP-16_W7.62mm_Socket','T':'Package_TO_SOT_THT:TO-92_Inline_Wide','R':'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal','D':'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal','C':'Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm','H':'MountingHole:MountingHole_4.3mm_M4'}[ref[0]]
def poe(nome,ref,val,x,y,unit=1,rx=3,ry=-1,just='left',vy=2.2):
    x*=G;y*=G;u=U()
    ps=' '.join(f'(pin "{p}" (uuid "{U()}"))' for un in P[nome].values() for p in un)
    inst.append(f'(symbol (lib_id "BA:{nome}") (at {x:.3f} {y:.3f} 0) (unit {unit}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{u}") (property "Reference" "{ref}" (at {x+rx:.3f} {y+ry:.3f} 0) (effects (font (size 1.5 1.5) (bold yes)) (justify {just}))) (property "Value" "{val}" (at {x+rx:.3f} {y+ry+vy:.3f} 0) (effects (font (size 1.27 1.27)) (justify {just}))) (property "Footprint" "{fp(ref)}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes))) {ps} (instances (project "bank_adapter" (path "/{ROOT}" (reference "{ref}") (unit {unit})))))')
    return {p:(x/G+a/G,y/G-b/G) for p,(a,b) in P[nome][unit].items()}
def fio(*pts):
    for a,b in zip(pts,pts[1:]):
        itens.append(f'(wire (pts (xy {a[0]*G:.3f} {a[1]*G:.3f}) (xy {b[0]*G:.3f} {b[1]*G:.3f})) (stroke (width 0) (type default)) (uuid "{U()}"))')
def no(p): itens.append(f'(junction (at {p[0]*G:.3f} {p[1]*G:.3f}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
def rot(n,p,a=0):
    j={0:'left',180:'right',90:'left',270:'right'}[a]
    itens.append(f'(global_label "{n}" (shape passive) (at {p[0]*G:.3f} {p[1]*G:.3f} {a}) (effects (font (size 1.27 1.27)) (justify {j})) (uuid "{U()}"))')
def nc(p): itens.append(f'(no_connect (at {p[0]*G:.3f} {p[1]*G:.3f}) (uuid "{U()}"))')
TRAD={'1. ALIMENTACAO E RESET': '1. SUPPLY AND RESET', '2. MEMORIA DO CODIGO': '2. COMMAND LATCH', '3. ACIONA K4 (adaptador ATIVO)': '3. DRIVES K4 (adapter ACTIVE)', '4. ACIONA K1-K3 (chip de 18 pinos)': '4. DRIVES K1-K3 (18-pin chip)', '5. CONTATOS DO K4': '5. K4 CONTACTS', '6. CONTATOS K1-K3: UM SOQUETE, DOIS TIPOS DE CHIP  (repouso = 16 pinos, armado = 18 pinos)': '6. K1-K3 CONTACTS: ONE SOCKET, TWO CHIP TYPES  (at rest = 16 pins, energized = 18 pins)', '7. SOQUETES BIT1-BIT9: enderecos e controles em paralelo; so o dado (E2 e D3) e individual': '7. SOCKETS BIT1-BIT9: addresses and controls in parallel; only data (E2 and D3) is individual', 'furo E8, metade 1': 'hole E8, half 1', 'furo E8, metade 2': 'hole E8, half 2', 'furo D2, metade 1': 'hole D2, half 1', 'furo D2, metade 2': 'hole D2, half 2', 'furo D4': 'hole D4', 'furo E5': 'hole E5', 'bobina': 'coil', 'SIP 32 pinos': 'SIP 32 pins', 'tantalo': 'tantalum', 'ON (ambar)': 'ON (amber)', '4,7k': '4.7k', 'CONFIRMADO (fotos, medidas ou ROM): J1, U1, T1, T2, K4 inteiro, D1, C1, C2, LED e seu resistor, GND em K2.7 e K3.7, K3.8 no furo D2, codigo A10/A11 + AUX1.': 'CONFIRMED (photos, measurements or ROM): J1, U1, T1, T2, all of K4, D1, C1, C2, LED and its resistor, GND at K2.7 and K3.7, K3.8 at hole D2, command A10/A11 + AUX1.', 'Tambem medidos: D1 = GND, D5 = A7, D6 = A4, D8 = A3 e, em repouso, E3 = /W, E4 = /RAS, D2 = /CAS, E8 = VCC.': 'Also measured: D1 = GND, D5 = A7, D6 = A4, D8 = A3 and, at rest, E3 = /W, E4 = /RAS, D2 = /CAS, E8 = VCC.', 'DEDUZIDO, falta medir: em que contato de K1, K2 e K3 fica cada funcao; os outros enderecos; relogios e resets do U1 juntos; origem do VCC do LED; valores com (?).': 'INFERRED, still to be measured: which K1, K2, K3 contact does what; the other addresses; U1 clocks and resets tied together; where the LED VCC comes from; values with (?).', 'EM ABERTO: nas fotos, K1.7, K2.2 e K3.2 estao na MESMA trilha. Isso nao fecha com o desenho acima:': 'OPEN QUESTION: in the photos K1.7, K2.2 and K3.2 are on the SAME trace. That does not match the drawing above:', 'a numeracao dos contatos de K1-K3 vai mudar depois de medida.': 'the contact numbers of K1-K3 will change once measured.', 'E1-E10 = furos da esquerda e D1-D10 = furos da direita, de cima para baixo. Referencias, exceto J1, T1, T2 e C1, sao minhas.': 'E1-E10 = left holes, D1-D10 = right holes, top to bottom. References other than J1, T1, T2 and C1 are mine. FURO = hole, ATIVO = active, MODO_18P = 18-pin mode.', 'Versao nova: mesma logica da original, com K1-K4 = rele DPDT de 5 V e 8 pinos (HK19F-DC5V, G5V-2 ou igual) em soquete DIP-16. O pino 1 do rele fica no pino 1 do soquete.': 'New version: same logic as the original, K1-K4 = 5 V, 8-pin DPDT relay (HK19F-DC5V, G5V-2 or equivalent) in a DIP-16 socket. Relay pin 1 goes to socket pin 1.', 'Mudancas: D1 Schottky (sobra mais tensao para as bobinas); T1/T2 = BC337 com base de 1k (bobinas de ate 40 mA); 100 nF fixos entre VCC e GND em cada soquete.': 'Changes: D1 is a Schottky (more voltage left for the coils); T1/T2 = BC337 with 1k base resistors (coils up to 40 mA); fixed 100 nF from VCC to GND at each socket.', 'Os capacitores com jumper da original nao sao necessarios: aqui eles ficam no VCC permanente, nunca numa linha que vira endereco.': 'The jumpered capacitors of the original are not needed: here they sit on the permanent VCC, never on a line that becomes an address.', 'ANTES DE MONTAR: conferir com o ohmimetro a pinagem do rele: bobina 1-16; 4-6 e 13-11 fechados em repouso; 4-8 e 13-9 abertos.': 'BEFORE ASSEMBLY: check the relay pinout with an ohmmeter: coil 1-16; 4-6 and 13-11 closed at rest; 4-8 and 13-9 open.', 'E1-E10 = furos da esquerda e D1-D10 = furos da direita do soquete, de cima para baixo.': 'E1-E10 = left holes and D1-D10 = right holes of the socket, top to bottom. FURO = hole, ATIVO = active, MODO_18P = 18-pin mode.', 'COM': 'COM', 'NF': 'NC', 'NA': 'NO', 'SIMCHECK BANK ADAPTER - versao nova, reles DIP-16': 'SIMCHECK BANK ADAPTER - new version, DIP-16 relays', 'SIMCHECK BANK ADAPTER - original reconstruido': 'SIMCHECK BANK ADAPTER - original, redrawn', 'Compativel com a ROM 2.54 do SIMCHECK': 'Compatible with SIMCHECK ROM 2.54', 'INN-8448-8, PCB-DF-791. Engenharia reversa: fotos, medidas e ROM': 'INN-8448-8, PCB-DF-791. Reverse engineered: photos, measurements, ROM'}
def txt(t,x,y,s=1.8,b=False): itens.append(f'(text "{t}" (exclude_from_sim no) (at {x*G:.3f} {y*G:.3f} 0) (effects (font (size {s} {s}){" (bold yes)" if b else ""}) (justify left top)) (uuid "{U()}"))')
# ---------------- J1
j=poe('SIP32','J1','SIP 32 pinos',10,26,rx=-7,ry=-48)
for i,s in enumerate(sig):
    q=j[str(i+1)]; rot(s,(q[0]+2,q[1])); fio(q,(q[0]+2,q[1]))
# ---------------- alimentacao e reset
txt('1. ALIMENTACAO E RESET',24,6,2.2,True)
d=poe('D','D1','1N5817' if NOVO else '1N400x',30,13,rx=4,ry=-1)      # K em cima
rot('VCC',(30,17),270); fio(d['2'],(30,17)); fio(d['1'],(30,9)); fio((30,9),(46,9)); rot('VX',(46,9)); 
c=poe('C','C2','10 uF' if NOVO else 'tantalo',36,13); fio(c['1'],(36,9)); no((36,9)); rot('GND',(36,17),270); fio(c['2'],(36,17))
r=poe('R','R4','10k' if NOVO else '10k (?)',42,12); fio(r['1'],(42,9)); no((42,9))
c1=poe('C','C1','100 nF',42,18); fio(r['2'],c1['1']); rot('GND',(42,21),270); fio(c1['2'],(42,21))
fio((42,15),(46,15)); no((42,15)); rot('RESET',(46,15))
# ---------------- 74HC74
txt('2. MEMORIA DO CODIGO',52,6,2.2,True)
u=poe('74HC74','U1','74HC74',62,16,rx=-7.6,ry=-16.5)
for p,n in {'2':'A10','3':'AUX1','4':'VX','1':'RESET','12':'A11','11':'AUX1','10':'VX','13':'RESET'}.items():
    q=u[p]; fio(q,(q[0]-2,q[1])); rot(n,(q[0]-2,q[1]),180)
for p,n in {'5':'MODO_18P','9':'ATIVO','14':'VX','7':'GND'}.items():
    q=u[p]; fio(q,(q[0]+2,q[1])); rot(n,(q[0]+2,q[1]),0)
nc(u['6']);nc(u['8'])
# ---------------- drivers
def driver(x,y,titulo,ent,rref,q,dref,coils):
    txt(titulo,x-1,y-13,2.0,True)
    rr=poe('R',rref,'1k' if NOVO else '4,7k',x+2,y-3,rx=2.4)
    rot(ent,(x+2,y-7),90); fio((x+2,y-7),rr['1'])
    t=poe('NPN',q,'BC337' if NOVO else '2N3904',x+8,y,rx=5)
    fio(rr['2'],(x+2,y),t['2']); rot('GND',(x+9,y+4),270); fio(t['3' if NOVO else '1'],(x+9,y+4))
    top=y-9.5; bus=y-3
    fio(t['1' if NOVO else '3'],(x+9,bus)); n=len(coils); xs=[x+13+6*i for i in range(n)]
    fio((x+9,bus),(xs[-1],bus)); dd=poe('D',dref,'1N4148',x+9,y-6,rx=-3,just='right')
    fio(dd['2'],(x+9,bus)); fio(dd['1'],(x+9,top+.5)); fio((x+9,top+.5),(xs[-1],top+.5)); no((x+9,bus))
    for i,(k,xx) in enumerate(zip(coils,xs)):
        cc=poe('RELE',k,'bobina',xx,y-6,1); fio(cc['1'],(xx,top+.5)); fio(cc[RP['b2']],(xx,bus))
        if i<n-1: no((xx,bus)); no((xx,top+.5))
    fio((xs[-1],top+.5),(xs[-1]+5,top+.5)); no((xs[-1],top+.5)); rot('VX',(xs[-1]+5,top+.5))
driver(80,20,'3. ACIONA K4 (adaptador ATIVO)','ATIVO','R5','T2','D3',['K4'])
driver(108,20,'4. ACIONA K1-K3 (chip de 18 pinos)','MODO_18P','R2','T1','D2',['K1','K2','K3'])
# ---------------- K4 contatos
txt('5. CONTATOS DO K4',28,29,2.2,True)
k=poe('RELE','K4','',46,35,2,rx=-2,ry=-6)
fio(k[RP['c1']],(42,35)); rot('GND',(42,35),180); nc(k[RP['f1']])
l=poe('LED','LED1','ON (ambar)',54,34); r3=poe('R','R3','330 (?)',54,30.5) if False else None
fio(k[RP['a1']],(48,38),(54,38),(54,35.5)); 
rr=poe('R','R3','330' if NOVO else '330/390 (?)',60,31.0,rx=2.4); rot('VCC',(60,28),90); fio((60,28),rr['1']); fio(rr['2'],(60,32.5)); fio((60,32.5),(54,32.5))
k=poe('RELE','K4','',46,45,3,rx=-2,ry=-6)
fio(k[RP['c2']],(42,45)); rot('DQ4',(42,45),180)
r1=poe('R','R1','1k',54,41,rx=2.4); fio(k[RP['f2']],(54,44),(54,42.5)); rot('AUX1',(54,38.9),0) if False else None
fio(r1['1'],(56,39.5)); rot('AUX1',(56,39.5),0)
fio(k[RP['a2']],(52,46)); rot('DQ4_BIT5',(52,46),0)
# ---------------- K1-K3
txt('6. CONTATOS K1-K3: UM SOQUETE, DOIS TIPOS DE CHIP  (repouso = 16 pinos, armado = 18 pinos)',72,29,2.2,True)
def polo_(x,y,ref,un,com,nf,na,val):
    k=poe('RELE',ref,'',x,y,un,rx=-2,ry=-6); a={2:(RP['c1'],RP['f1'],RP['a1']),3:(RP['c2'],RP['f2'],RP['a2'])}[un]; txt(val,x-4,y+2,1.4)
    fio(k[a[0]],(x-4,y)); rot(com,(x-4,y),180)
    fio(k[a[1]],(x+4,y-1)); rot(nf,(x+4,y-1)); fio(k[a[2]],(x+4,y+1)); rot(na,(x+4,y+1))
polo_(84,36,'K3',2,'FURO_E8','VCC','A0','furo E8, metade 1')
polo_(104,36,'K2',2,'FURO_E8','VCC','A0','furo E8, metade 2')
polo_(126,36,'K1',2,'FURO_E5','A0','A10','furo E5')
polo_(84,45,'K3',3,'FURO_D2','/CAS','GND','furo D2, metade 1')
polo_(104,45,'K2',3,'FURO_D2','/CAS','GND','furo D2, metade 2')
polo_(126,45,'K1',3,'FURO_D4','A6','/CAS','furo D4')
# ---------------- soquetes
txt('7. SOQUETES BIT1-BIT9: enderecos e controles em paralelo; so o dado (E2 e D3) e individual',24,51,2.2,True)
E_=['A8','DATA','/W','/RAS','FURO_E5','A2','A1','FURO_E8','A6','VCC']
Dp=['GND','FURO_D2','DATA','FURO_D4','A7','A4','A5','A3','A8','A9']
for b in range(9):
    x=[34,60,86,112,138][b%5]; y=62 if b<5 else 81
    s=poe('ZIF20','BIT%d'%(b+1),'ZIF 20',x,y,rx=-5,ry=-19)
    data={4:'DQ4_BIT5',8:'DP'}.get(b,'DQ%d'%b)
    for i in range(10):
        p=s[str(i+1)]; n=E_[i] or 'A%s'%('_'+'E%d'%(i+1)); n=data if n=='DATA' else n
        fio(p,(p[0]-.5,p[1])); rot(n,(p[0]-.5,p[1]),180)
        p=s[str(20-i)]; n=Dp[i] or 'A_D%d'%(i+1); n=data if n=='DATA' else n
        if b==8 and i==2: n='QP'
        fio(p,(p[0]+.5,p[1])); rot(n,(p[0]+.5,p[1]),0)
Y=95
if not NOVO:
    txt('CONFIRMADO (fotos, medidas ou ROM): J1, U1, T1, T2, K4 inteiro, D1, C1, C2, LED e seu resistor, GND em K2.7 e K3.7, K3.8 no furo D2, codigo A10/A11 + AUX1.',24,Y,1.8)
    txt('Tambem medidos: D1 = GND, D5 = A7, D6 = A4, D8 = A3 e, em repouso, E3 = /W, E4 = /RAS, D2 = /CAS, E8 = VCC.',24,Y+2,1.8)
    txt('DEDUZIDO, falta medir: em que contato de K1, K2 e K3 fica cada funcao; os outros enderecos; relogios e resets do U1 juntos; origem do VCC do LED; valores com (?).',24,Y+4.5,1.8)
    txt('EM ABERTO: nas fotos, K1.7, K2.2 e K3.2 estao na MESMA trilha. Isso nao fecha com o desenho acima:',24,Y+6.5,1.8)
    txt('a numeracao dos contatos de K1-K3 vai mudar depois de medida.',24,Y+8.2,1.8)
    txt('E1-E10 = furos da esquerda e D1-D10 = furos da direita, de cima para baixo. Referencias, exceto J1, T1, T2 e C1, sao minhas.',24,Y+10.5,1.8)
else:
    txt('Versao nova: mesma logica da original, com K1-K4 = rele DPDT de 5 V e 8 pinos (HK19F-DC5V, G5V-2 ou igual) em soquete DIP-16. O pino 1 do rele fica no pino 1 do soquete.',24,Y,1.8)
    txt('Mudancas: D1 Schottky (sobra mais tensao para as bobinas); T1/T2 = BC337 com base de 1k (bobinas de ate 40 mA); 100 nF fixos entre VCC e GND em cada soquete.',24,Y+2,1.8)
    txt('Os capacitores com jumper da original nao sao necessarios: aqui eles ficam no VCC permanente, nunca numa linha que vira endereco.',24,Y+4,1.8)
    txt('ANTES DE MONTAR: conferir com o ohmimetro a pinagem do rele: bobina 1-16; 4-6 e 13-11 fechados em repouso; 4-8 e 13-9 abertos.',24,Y+6,1.8)
    txt('E1-E10 = furos da esquerda e D1-D10 = furos da direita do soquete, de cima para baixo.',24,Y+8,1.8)
    for b in range(9):
        x=[34,60,86,112,138][b%5]+10.5; y=62 if b<5 else 81
        c=poe('C','C%d'%(b+3),'100 nF',x,y,rx=2.2,ry=2.6,vy=2)
        rot('VCC',(x,y-1.5),90); rot('GND',(x,y+1.5),270)
o=f'(kicad_sch (version 20231120) (generator "claude") (generator_version "8.0") (uuid "{ROOT}") (paper "A3") (title_block (title "{"SIMCHECK BANK ADAPTER - versao nova, reles DIP-16" if NOVO else "SIMCHECK BANK ADAPTER - original reconstruido"}") (date "2026-12-31") (rev "1.01") (comment 1 "{"Compativel com a ROM 2.54 do SIMCHECK" if NOVO else "INN-8448-8, PCB-DF-791. Engenharia reversa: fotos, medidas e ROM"}"))\n(lib_symbols {" ".join(libs.values())})\n'+'\n'.join(itens)+'\n'+'\n'.join(inst)+'\n(sheet_instances (path "/" (page "1"))))\n'
if EN:
    for a in sorted(TRAD,key=len,reverse=True): o=o.replace('"'+a+'"','"'+TRAD[a]+'"')
open(sys.argv[1],'w').write(o)
