# Esquemas do modulo serial do SIMCHECK com passagem de 50 vias. Uso: gera.py clone|pico2 saida.kicad_sch
import sys
QUAL,SAI=sys.argv[1:3]; exec(open('sch.py').read())
VER='1.00'; PROJ='simcheck_serial_%s_v%s'%(QUAL,VER)
SL="V9 V9 +5V +5V GND MA0 MA1 MA2 MA3 MA4 MA5 MA6 GND MA7 MA8 MA9 MA10 MA11 IO/-M PA0 PA1 -RD -RCIIR CS_TIM PIO1 REG4 GND -SIMR PD0 PD1 PD2 PD3 PD4 PD5 PD6 PD7 GND -CAS9 -WR -W +W -CAS GND -RAS DATA_LD RESET GND PCK INTR GND".split()
assert len(SL)==50
caixa('SLOT50','J',[(i+1,SL[i]) for i in range(0,50,2)],[(i+1,SL[i]) for i in range(1,50,2)],7.62)
IDC='Connector_IDC:IDC-Header_2x25_P2.54mm_Horizontal'; RF='Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'
CF='Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm'; EF='Capacitor_THT:CP_Radial_D5.0mm_P2.50mm'; LF='LED_THT:LED_D3.0mm_Horizontal_O1.27mm_Z6.0mm'; DF='Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal'
FPS=dict(J1=IDC,J2=IDC,LED1=LF,LED2=LF,H1='MountingHole:MountingHole_3.2mm_M3')
for h in('H2','H3','H4'): FPS[h]=FPS['H1']
sym('FURO','H',[(['(circle (center 0 0) (radius 1.5) (stroke (width 0.3) (type default)) (fill (type none)))'],[])],True,True)
def liga(c,mapa,l=2):
    """rotulos nos pinos de uma caixa; None = nao ligado"""
    for p,(x,y) in c.items():
        n=mapa[p]; e=-1 if p in ESQ[id(c)] else 1
        if n is None: nc((x,y)); continue
        fio((x,y),(x+e*l,y)); rot(n,(x+e*l,y),180 if e<0 else 0)
ESQ={}
def ci(nome,ref,val,x,y,mapa,**k):
    k['ry']=-(max(len([1 for q in P[nome][1].values() if q[0]<0]),len([1 for q in P[nome][1].values() if q[0]>0]))//2+2.9)*G; k['rx']=min(a for a,b in P[nome][1].values())+G; k['vy']=2.1; c=poe(nome,ref,val,x,y,**k); xs=min(a for a,b in c.values()); ESQ[id(c)]={p for p,(a,b) in c.items() if a==xs}; liga(c,mapa); return c
S={str(i+1):n for i,n in enumerate(SL)}
txt('CONECTOR DE UM LADO',8,5,2.2,True); txt('CONECTOR DO OUTRO LADO',137,5,2.2,True)
ci('SLOT50','J1','IDC 50 macho 90 graus',17,24,S,rx=-7.6/2.54-4.5,ry=-34.5); ci('SLOT50','J2','IDC 50 macho 90 graus',146,24,S,rx=-7.6/2.54-4.5,ry=-34.5)
txt('Os dois conectores sao iguais, pino a pino:',8,39.5,1.6); txt('tanto faz qual vai no SIMCHECK e qual vai no periferico.',8,41.2,1.6)
def vert(nome,ref,val,x,y,a,b,fa=1,fb=1,**k):
    """componente de 2 pinos com um rotulo em cada ponta"""
    c=poe(nome,ref,val,x,y,**k); ks=sorted(c,key=lambda p:c[p][1])
    for p,n,s,ang in((ks[0],a,-1,90),(ks[1],b,1,270)):
        if n: q=(c[p][0],c[p][1]+s); fio(c[p],q); rot(n,q,ang)
    return c
if QUAL=='clone':
    FPS.update(U1='Package_DIP:DIP-8_W7.62mm_Socket',U2='Package_DIP:DIP-20_W7.62mm_Socket',U3='Package_DIP:DIP-24_W7.62mm_Socket',U4='Package_DIP:DIP-16_W7.62mm_Socket',Y1='Crystal:Crystal_HC49-4H_Vertical',D1=DF,J3='Connector_Dsub:DSUB-9_Socket_Horizontal_P2.77x2.84mm_EdgePinOffset7.70mm_Housed_MountingHolesOffset9.12mm',C1=CF,C2=CF,C3=CF,C8='Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm',C9=CF)
    for r in('R1','R2','R3','R4'): FPS[r]=RF
    for r in('C4','C5','C6','C7'): FPS[r]=EF
    caixa('GAL16V8','U',[(1,'I1/CLK'),(2,'MA3'),(3,'MA4'),(4,'-W'),(5,'MA10'),(6,'REG4'),(7,'-WR'),(8,'-RD'),(9,'TXD'),(11,'RXD')],[(20,'VCC'),(19,'LED1'),(18,'LED2'),(17,'F17'),(16,'F16'),(15,'-CEN'),(14,'F14'),(13,'SDA'),(12,'SCL'),(10,'GND')],10.16)
    caixa('SCC2691','U',[(14,'CEN'),(1,'RDN'),(23,'WRN'),(8,'A0'),(7,'A1'),(6,'A2'),(11,'RESET'),(9,'X1/CLK'),(10,'X2'),(2,'RxD'),(3,'TxD'),(5,'MPI')],[(22,'D0'),(21,'D1'),(20,'D2'),(19,'D3'),(18,'D4'),(17,'D5'),(16,'D6'),(15,'D7'),(13,'INTRN'),(4,'MPO'),(24,'VCC'),(12,'GND')],10.16)
    caixa('MAX232','U',[(1,'C1+'),(3,'C1-'),(4,'C2+'),(5,'C2-'),(11,'T1IN'),(10,'T2IN'),(12,'R1OUT'),(9,'R2OUT')],[(16,'VCC'),(2,'V+'),(6,'V-'),(15,'GND'),(14,'T1OUT'),(7,'T2OUT'),(13,'R1IN'),(8,'R2IN')],10.16)
    caixa('24C01','U',[(1,'A0'),(2,'A1'),(3,'A2'),(4,'GND')],[(8,'VCC'),(7,'WP'),(6,'SCL'),(5,'SDA')],7.62)
    caixa('DB9F','J',[(1,'1'),(2,'TxD (sai)'),(3,'RxD (entra)'),(4,'4'),(5,'GND'),(6,'6'),(7,'7'),(8,'8'),(9,'9'),('SH','blindagem')],[],7.62)
    sym('XTAL','Y',[([rect(-2,.8,2,-.8),pl((-2,1.4),(2,1.4),w=.4),pl((-2,-1.4),(2,-1.4),w=.4)],[(1,'',0,3.81,270,2.41),(2,'',0,-3.81,90,2.41)])],True,True)
    txt('DECODIFICACAO (no original, PEEL18CV8 SERPAL)',38,5,2.2,True)
    ci('GAL16V8','U2','GAL16V8 SERPAL v1.01',50,16,{'1':'F14','2':'MA3','3':'MA4','4':'-W','5':'MA10','6':'REG4','7':'-WR','8':'-RD','9':'TXD','11':'RXD','20':'+5V','19':'LED_VD','18':'LED_VM','17':None,'16':None,'15':'-CEN','14':'F14','13':'SDA','12':'SCL','10':'GND'},rx=-4,ry=-17)
    txt('UART',80,5,2.2,True)
    ci('SCC2691','U3','SCC2691AC1N24',92,17,{'14':'-CEN','1':'-RD','23':'-WR','8':'PA0','7':'PA1','6':'MA2','11':'RESET','9':'X1','10':'X2','2':'RXD','3':'TXD','5':'SDA',**{str(22-i):'PD%d'%i for i in range(8)},'13':None,'4':None,'24':'+5V','12':'GND'},rx=-4,ry=-19.5)
    txt('NIVEIS RS-232',38,29,2.2,True)
    ci('MAX232','U4','MAX232',50,39,{'1':'C1P','3':'C1N','4':'C2P','5':'C2N','11':None,'10':'TXD','12':None,'9':'RXD','16':'+5V','2':'VP','6':'VN','15':'GND','14':None,'7':'T2O','13':None,'8':'RX232'},rx=-4,ry=-14.5)
    txt('SETUP (EEPROM)',80,29,2.2,True)
    ci('24C01','U1','24C01 / 24C02',92,37,{'1':'GND','2':'GND','3':'GND','4':'GND','8':'+5V','7':'GND','6':'SCL','5':'SDA'},rx=-4,ry=-9.5)
    vert('XTAL','Y1','3,6864 MHz',112,14,'X1','X2'); vert('C','C8','22 pF',120,14,'X1','GND'); vert('C','C9','22 pF',127,14,'X2','GND')
    vert('R','R1','10k',112,27,'+5V','SDA',rx=2.4); 
    for i,(r,n) in enumerate((('C1','U2'),('C2','U4'),('C3','U3'))): vert('C',r,'100 nF (%s)'%n,112+9*i,38,'+5V','GND')
    txt('BOMBA DE CARGA DO MAX232',38,50,2.2,True)
    for i,(r,a,b) in enumerate((('C4','C1P','C1N'),('C5','C2P','C2N'),('C6','VP','+5V'),('C7','GND','VN'))): vert('C',r,'10 uF',42+10*i,57,a,b); txt('+',40.3+10*i,55,2.2,True)
    txt('SAIDA TXD E DB9',86,49,2.2,True)
    d=poe('D','D1','1N4148',92,58,rx=3,ry=-1); fio(d['2'],(92,61)); rot('T2O',(92,61),270); fio(d['1'],(92,55)); rot('TX232',(92,55),90)
    vert('R','R4','4k7',101,58,'TX232','VN',rx=2.4)
    j=ci('DB9F','J3','DB9 femea 90 graus',128,58,{'1':None,'2':'TX232','3':'RX232','4':None,'5':'GND','6':None,'7':None,'8':None,'9':None,'SH':'GND'},rx=-3,ry=-17)
    def led(i,ref,cor,rr,n,x):
        r=poe('R',rr,'470',x,76,rx=2.4); rot('+5V',(x,73.5),90); fio((x,73.5),r['1']); l=poe('LED',ref,cor,x,80.5,rx=4); fio(r['2'],l['2']); rot(n,(x,83.5),270); fio(l['1'],(x,83.5))
    txt('LEDS',38,69,2.2,True); led(0,'LED1','verde - RX','R3','LED_VD',44); led(1,'LED2','vermelho - TX','R2','LED_VM',58)
    N=['Mesmo circuito do modulo original INN-8448-11, com GAL16V8 no lugar da PEEL (testada no aparelho em 01/01/2027).',
       'Os pinos 1 e 14 da U2 estao ligados, como na placa original: a PEEL original tambem serve neste soquete.',
       'D1 e R4: a saida so puxa para cima e o R4 puxa para V-.',
       'Referencias iguais as da placa original, exceto C8, C9 e Y1. R2, R3, R4, C8 e C9: valores escolhidos, nao lidos.']
    tit='SIMCHECK SERIAL - clone com passagem de 50 vias'
else:
    FPS.update(U1='Module:RaspberryPi_Pico_Common_THT',D1='Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal',R1=RF,R2=RF)
    esq=['GP0','GP1','GND','GP2','GP3','GP4','GP5','GND','GP6','GP7','GP8','GP9','GND','GP10','GP11','GP12','GP13','GND','GP14','GP15']
    dr=['VBUS','VSYS','GND','3V3_EN','3V3','ADC_VREF','GP28','AGND','GP27','GP26','RUN','GP22','GND','GP21','GP20','GP19','GP18','GND','GP17','GP16']
    caixa('PICO2','U',[(i+1,n) for i,n in enumerate(esq)],[(40-i,n) for i,n in enumerate(dr)],12.7)
    GP={'GP%d'%i:'PD%d'%i for i in range(8)}; GP.update(GP8='PA0',GP9='PA1',GP10='MA2',GP11='MA3',GP12='MA4',GP13='MA10',GP14='-W',GP15='REG4',GP16='-RD',GP17='-WR',GP18='RESET',GP19='LED_VM',GP20='LED_VD',VSYS='VSYS',GND='GND',AGND='GND')
    m={str(i+1):GP.get(n) for i,n in enumerate(esq)}; m.update({str(40-i):GP.get(n) for i,n in enumerate(dr)})
    txt('O MODULO INTEIRO',62,5,2.2,True); ci('PICO2','U1','Raspberry Pi Pico 2',78,23,m,rx=-4,ry=-29.5)
    txt('ALIMENTACAO',46,43,2.2,True)
    d=poe('D','D1','1N5817',52,52,rx=3,ry=-1); fio(d['2'],(52,55)); rot('+5V',(52,55),270); fio(d['1'],(52,49)); rot('VSYS',(52,49),90)
    def led(ref,cor,rr,n,x):
        r=poe('R',rr,'330',x,51,rx=2.4); rot(n,(x,48.5),90); fio((x,48.5),r['1']); l=poe('LED',ref,cor,x,55.5,rx=4); fio(r['2'],l['2']); rot('GND',(x,58.5),270); fio(l['1'],(x,58.5))
    txt('LEDS',78,43,2.2,True); led('LED1','verde - RX','R1','LED_VD',82); led('LED2','vermelho - TX','R2','LED_VM',98)
    N=['O Pico 2 faz o papel da PEEL, da SCC2691, do MAX232, da 24C01 e do cristal. A conversa com o PC sai pela USB dele.',
       'Use o Pico 2 (RP2350), nao o Pico comum: as entradas dele aceitam os 5 V do barramento enquanto ele esta alimentado.',
       'D1 impede que a USB do PC alimente o SIMCHECK quando ele esta desligado. NAO trocar por um fio.',
       'AINDA NAO TESTADA NO APARELHO: ensaiar com um Pico 2 em fios antes de fabricar.']
    tit='SIMCHECK SERIAL - Pico 2 com passagem de 50 vias'
for i,h in enumerate(('H1','H2','H3','H4')): poe('FURO',h,'M3',112+6*i,88,rx=-1,ry=-3.5)
for i,t in enumerate(N): txt(t,8,91+2.2*i,1.8)
o=f'(kicad_sch (version 20231120) (generator "claude") (generator_version "8.0") (uuid "{ROOT}") (paper "A3") (title_block (title "{tit}") (date "2027-01-01") (rev "{VER}") (company "Tabajara Labs") (comment 1 "Orgulhosamente projetado e construido no Brasil"))\n(lib_symbols {" ".join(libs.values())})\n'+'\n'.join(itens)+'\n'+'\n'.join(inst)+'\n(sheet_instances (path "/" (page "1"))))\n'
open(SAI,'w').write(o); print(SAI,len(inst),'simbolos')
