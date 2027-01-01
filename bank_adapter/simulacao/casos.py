from simula_netlist import *
import sys,os,time
T=os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])),'')
r=open(os.environ.get('SIMCHECK_ROM','rom.bin'),'rb').read()   # dump da sua EPROM 2.54
N,O=(T+'bank_adapter_dip16_v1.01.xml',NOVO),(T+'bank_adapter_original_v1.01.xml',ORIG)
c=lambda t,n=1:{b:dict(t=t) for b in range(n)}
P=[('NOVO 1x 4164',N,c(64),()),('NOVO 9x 4164',N,c(64,9),()),('NOVO 1x 41256',N,c(256),()),('NOVO 5x 1Mx1',N,c(1024,5),()),('NOVO 1x 4Mx1',N,c(4096),()),
('ORIG 1x 4164',O,c(64),()),('ORIG 4164 + GOTA',O,c(64),[(('R2','2'),('R3','2'))]),('NOVO sem chip',N,{},())]
n,(x,rp),ch,cu=P[int(sys.argv[1])]
class Q(Placa):
    def cell(s,a,b):   # 4Mx1 precisa de A10
        return Placa.cell(s,a,b)
s=Q(r,x,rp,curtos=cu,chips=ch); s.boot(); s.roda(70); print(n,'| standby',s.tela(),flush=True); s.tecla(1,1); t=time.time(); u='';leds=0
fim=False
while time.time()-t<900 and not fim:
    s.acc.clear(); s.roda(1); leds|=bool(s.estado()['led'])
    if s.tela()[:4]!=u[:4] or s.tela()[17:]!=u[17:]:
        u=s.tela()
        if any(k in u for k in('ERROR','OK','CHECK','NO MEM')): print(n,'|',u,'| LED acendeu:',bool(leds),'| reles',[k for k,v in s.estado()['on'].items() if v],flush=True)
        if 'BASIC TEST OK' in u or ('PUT 1' in u and time.time()-t>890) or 'EXIT' in u: fim=True
