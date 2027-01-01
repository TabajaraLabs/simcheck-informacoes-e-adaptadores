# Memorias que cabem no testador de SRAM do SIMCHECK e o que da para fazer com elas pelo monitor da ROM Tabajara.
import time,struct,datetime,os
from simmon import Erro
RAM=bytes.fromhex('eb0490eb2990b800408ec0f3a44f4e8a1cb90010268a0538d87507268a0538d87409e2f04d75eab80100cb31c0cbb800408ec0ba8a08ac3cff7401eead89c709c07807ac268805e2edcb81e7ff7f268a05880446e2e0cb')
LISTA=0x900; MAXL=1400
# nome: (familia, fabricante e equivalentes, bits de endereco, pinos, pinos do soquete em 1 (CE2), extra)
#   relogio: 'topo' = 8 registros no fim da memoria; 'topoC' = idem, com o seculo no controle; 'fantasma' = padrao de 64 bits no DQ0
#   bok: o chip recusa a 1a escrita depois de ligar quando a bateria esta fraca
#   alto: pinos ligados a linhas do V20 que ficam em 1 (ex.: NE dos STK10C)
def C(bits,pinos,ce2=(),**k): return dict(bits=bits,pinos=pinos,ce2=tuple(ce2),**k)
CHIPS={
'NVRAM (SRAM com bateria)':{
 'DS1220 (2K)':C(11,24),'DS1225 (8K)':C(13,28),'DS1230 / DS1235 / DS1630 (32K)':C(15,28),'DS1245 / DS1645 (128K)':C(17,32),'DS1249 (256K)':C(18,32),'DS1250 / DS1650 (512K)':C(19,32),
 'M48Z02 / M48Z12 (2K)':C(11,24,bok=1),'M48Z08 / M48Z18 / M48Z58 (8K)':C(13,28,bok=1),'M48Z35 (32K)':C(15,28,bok=1),'M48Z128 (128K)':C(17,32),'M48Z512 (512K)':C(19,32),
 'bq4010 (8K)':C(13,28),'bq4011 (32K)':C(15,28),'bq4013 (128K)':C(17,32),'bq4014 (256K)':C(18,32),'bq4015 (512K)':C(19,32)},
'Relógio + NVRAM':{
 'M48T02 / M48T12 / MK48T02 (2K)':C(11,24,rel='topo',bok=1),'M48T08 / M48T18 / MK48T08 (8K)':C(13,28,(28,),rel='topo',bok=1),'M48T58 (8K)':C(13,28,(28,),rel='topo',bok=1),'M48T59 (8K)':C(13,28,rel='topo',bok=1),
 'M48T35 (32K)':C(15,28,rel='topo',bok=1),'M48T128 (128K)':C(17,32,rel='topo'),'M48T512 (512K)':C(19,32,rel='topo'),
 'DS1642 (2K)':C(11,24,rel='topo'),'DS1643 (8K)':C(13,28,(28,),rel='topo'),'DS1644 (32K)':C(15,28,rel='topo'),'DS1646 (128K)':C(17,32,rel='topo'),'DS1647 (512K)':C(19,32,rel='topo'),
 'DS1742 (2K)':C(11,24,rel='topoC',bf=1),'DS1743 (8K)':C(13,28,(28,),rel='topoC',bf=1),'DS1744 (32K)':C(15,28,rel='topoC',bf=1),'DS1746 (128K)':C(17,32,rel='topoC',bf=1),'DS1747 (512K)':C(19,32,rel='topoC',bf=1),
 'DS1553 (8K)':C(13,28,rel='topoC'),
 'bq4822 (8K)':C(13,28,rel='topo'),'bq4830 (32K)':C(15,28,rel='topo'),'bq4842 (128K)':C(17,32,rel='topo'),
 'DS1243 (8K)':C(13,28,rel='fantasma'),'DS1244 (32K)':C(15,28,rel='fantasma'),'DS1248 (128K)':C(17,32,rel='fantasma'),'DS1251 (512K)':C(19,32,rel='fantasma'),
 'DS1216 com SRAM de 2K':C(11,24,rel='fantasma'),'DS1216 com SRAM de 8K':C(13,28,(28,),rel='fantasma'),'DS1216 com SRAM de 32K':C(15,28,rel='fantasma')},
'EEPROM paralela':{
 '28C04 / X2804 (512)':C(9,24,ee=1),'28C16 / 2816A / X2816 (2K)':C(11,24,ee=1),'28C17 (2K, 28 pinos)':C(11,28,ee=1),'28C64 / 2864A / X28C64 (8K)':C(13,28,ee=1,sdp=(0x1555,0x0AAA)),'28C256 / X28C256 (32K)':C(15,28,ee=1,sdp=(0x5555,0x2AAA))},
'FRAM e nvSRAM':{
 'FM1608 / FM16W08 (8K)':C(13,28),'FM1808 / FM18W08 (32K)':C(15,28),'STK11C68 (8K)':C(13,28,loja=1),'STK11C88 / STK14C88 (32K)':C(15,28,loja=1),'STK10C68 (8K, NE em 1)':C(13,28,alto=(3,))},
'SRAM comum':{
 '6116 (2K)':C(11,24,sram=1),'6264 (8K)':C(13,28,(28,),sram=1),'62256 (32K)':C(15,28,sram=1),'628128 (128K)':C(17,32,(30,),sram=1),'628512 (512K)':C(19,32,sram=1)}}
def acha(n):
    for g,d in CHIPS.items():
        if n in d: return d[n]
    raise KeyError(n)
bcd=lambda v:v//10<<4|v%10
dec=lambda b:(b>>4)*10+(b&15)
PADRAO64=bytes.fromhex('C53AA35CC53AA35C')
class Banca:
    """um chip no soquete"""
    def __init__(s,q,nome,diz=lambda t:None,anda=lambda a,b:None,para=lambda:False):
        s.q=q; s.m=q.m; s.nome=nome; s.c=acha(nome); s.diz=diz; s.anda=anda; s.para=para; s.tam=1<<s.c['bits']; q.monta(s.c['bits'],s.c['pinos'],s.c['ce2'],alto=s.c.get('alto',())); s.carregado=False; s.pag=None
    # --- energia e toques
    def liga(s,v=5.0): s.q.liga(v); s.virgem=True
    def desliga(s): s.q.desliga()
    def _ram(s):
        if not s.carregado: s.m.grava(0,0x800,RAM); s.carregado=True
    def toques(s,l):
        """l = [(endereco do chip, dado ou None para ler)]; devolve o que foi lido. Nada se mete no meio."""
        s._ram(); r=[]; ant=None; b=bytearray()
        for a,d in l:
            c,v=s.q.end(a); b+=struct.pack('<BHB',c if c!=ant else 0xff,v|(0x8000 if d is None else 0),d or 0); ant=c
        for i in range(0,len(l),MAXL):
            k=b[i*4:(i+MAXL)*4]; n=len(k)//4; s.m.grava(0,LISTA,k); s.m.chama(0,0x803,cx=n,si=LISTA)
            if any(d is None for a,d in l[i:i+MAXL]): z=s.m.le(0,LISTA,len(k)); r+=[z[j*4+3] for j in range(n) if l[i+j][1] is None]
        s.q.ccat=ant; return r
    # --- conteudo
    def le(s,ini=0,n=None): return s.q.le(ini,n,s.anda)
    def _pronta(s):
        """com a bateria fraca, alguns chips recusam a 1a escrita depois de ligar: gasta essa vez regravando um byte com o que ja estava la"""
        if s.virgem and not s.c.get('ee'): s.virgem=False; x=s.toques([(0,None)])[0]; s.toques([(0,x)])
    def grava(s,d,ini=0):
        if s.c.get('ee'): return s._eeprom(d,ini)
        s._pronta()
        s.q.grava(d,ini,s.anda)
    def confere(s,d,ini=0): r=s.le(ini,len(d)); return [(ini+i,x,y) for i,(x,y) in enumerate(zip(d,r)) if x!=y]
    def _pagina(s,a,d):
        """grava d (dentro de uma pagina de ate 64) em a; A0-A5 do chip sao A0-A5 do V20"""
        c,v=s.q.end(a); s.q._C(c); s.m.grava(0,LISTA,d); return s.m.chama(0,0x800,cx=len(d),si=LISTA,di=v,bp=2,t=4)==0
    def _eeprom(s,d,ini):
        s._ram(); n=len(d); i=0
        def tenta(p,a,b):
            for k in range(0,len(b),p):
                if not s._pagina(a+k,b[k:k+p]): return False
            return s.le(a,len(b))==b
        # acha o tamanho de pagina gravando o proprio conteudo; se nem byte a byte entra, tira a protecao por software
        a0=ini; b0=d[:min(n,64-ini%64)]
        for volta in (0,1):
            for p in ((s.pag,) if s.pag else (64,32,16,1)):
                if p>1 and a0%p: continue
                if tenta(p,a0,b0): s.pag=p; break
            else:
                if volta==0 and s.c.get('sdp'): s.diz('a EEPROM recusou a escrita: tirando a proteção por software'); s.protege(False); s.pag=None; continue
                raise Erro('a EEPROM não aceita a escrita')
            break
        s.diz('página de %d bytes'%s.pag if s.pag>1 else 'gravação byte a byte'); i=len(b0)
        while i<n:
            if s.para(): raise Erro('interrompido')
            k=min(s.pag-(ini+i)%s.pag,n-i); s._pagina(ini+i,d[i:i+k]); i+=k; s.anda(i,n)
    def protege(s,sim):
        a,b=s.c['sdp']; s.toques([(a,0xAA),(b,0x55),(a,0xA0)] if sim else [(a,0xAA),(b,0x55),(a,0x80),(a,0xAA),(b,0x55),(a,0x20)]); time.sleep(.02)
    # --- bateria e retencao
    def bateria(s,fora=1.0):
        """desliga, liga e ve se a 1a escrita entra. Devolve 'fraca', 'aceitou' ou o bit BF ('boa'/'esgotada')"""
        if s.c.get('bf'):
            x=s.toques([(s.tam-4,None)])[0]; return 'boa' if x&0x80 else 'esgotada'
        s.desliga(); time.sleep(fora); s.liga(); a=0; x=s.toques([(a,None)])[0]
        y=s.toques([(a,x^0xff),(a,None)])[0]; s.toques([(a,x)]); z=s.toques([(a,None)])[0]; s.virgem=False
        if z!=x: raise Erro('não consegui devolver o byte do teste (era %02X, ficou %02X)'%(x,z))
        return 'aceitou' if y==x^0xff else 'fraca'
    def retencao(s,seg,original=None):
        """guarda o conteudo, grava um padrao, desliga por seg segundos, confere e devolve tudo ao lugar"""
        o=original if original is not None else s.le(); import random
        g=random.Random(1957); p=bytes(g.getrandbits(8) for _ in range(s.tam)); fim=s.tam
        if s.c.get('rel') in('topo','topoC'): fim-=16 if 'M48T59' in s.nome or 'DS155' in s.nome or 'bq48' in s.nome else 8; p=p[:fim]+o[fim:]
        s.diz('conteúdo guardado; gravando o padrão'); s.grava(p[:fim]); e=s.confere(p[:fim])
        if e: s.grava(o[:fim]); raise Erro('o padrão não entrou: %d bytes errados, o 1º em %05X'%(len(e),e[0][0]))
        s.diz('desligado por %g s'%seg); s.desliga(); t=time.time()
        while time.time()-t<seg:
            if s.para(): break
            s.anda(time.time()-t,seg); time.sleep(.1)
        s.liga(); e=s.confere(p[:fim]); s.diz('devolvendo o conteúdo original'); s.grava(o[:fim]); f=s.confere(o[:fim])
        if f: raise Erro('ATENÇÃO: o conteúdo original não voltou inteiro (%d bytes)'%len(f))
        return e
    # --- relogio
    def hora(s):
        """(datetime ou None, detalhes)"""
        s._pronta()
        r=s.c['rel']; t=s.tam
        if r=='fantasma':
            b=s._fantasma(); h=b[3]; hh=dec(h&0x3f) if not h&0x80 else dec(h&0x1f)%12+(12 if h&0x20 else 0); v=(dec(b[7]),dec(b[6]&0x1f),dec(b[5]&0x3f),hh,dec(b[2]&0x7f),dec(b[1]&0x7f)); par=bool(b[4]&0x20)
        else:
            c=s.toques([(t-8,None)])[0]; s.toques([(t-8,c&0x3f|0x40)]); b=bytes(s.toques([(t-8+i,None) for i in range(8)])); s.toques([(t-8,c&0x3f)])
            v=(dec(b[7]),dec(b[6]&0x1f),dec(b[5]&0x3f),dec(b[3]&0x3f),dec(b[2]&0x7f),dec(b[1]&0x7f)); par=bool(b[1]&0x80)
        try: d=datetime.datetime(2000+v[0] if v[0]<80 else 1900+v[0],*v[1:])
        except ValueError: d=None
        return d,dict(parado=par,bruto=bytes(b))
    def acerta(s,d=None):
        s._pronta(); d=d or datetime.datetime.now(); w=d.isoweekday()%7+1; t=s.tam; r=s.c['rel']
        if r=='fantasma': s._fantasma(bytes([0,bcd(d.second),bcd(d.minute),bcd(d.hour),0x10|w,bcd(d.day),bcd(d.month),bcd(d.year%100)])); return
        c=s.toques([(t-8,None)])[0]; cal=bcd(d.year//100)&0x3f if r=='topoC' else c&0x3f; s.toques([(t-8,c&0x3f|0x80)])
        s.toques([(t-7,bcd(d.second)),(t-6,bcd(d.minute)),(t-5,bcd(d.hour)),(t-4,w),(t-3,bcd(d.day)),(t-2,bcd(d.month)),(t-1,bcd(d.year%100)),(t-8,cal|0x80),(t-8,cal)])
    def _fantasma(s,novo=None):
        a=0; x=s.toques([(a,None)]*65)[0]                                            # fecha um acesso que tenha ficado aberto
        bits=lambda b:[b[i>>3]>>(i&7)&1 for i in range(64)]
        l=[(a,None)]+[(a,x&0xfe|k) for k in bits(PADRAO64)]
        if novo is None: r=s.toques(l+[(a,None)]*64)[1:]; s.toques([(a,x)]); return bytes(sum((r[i*8+j]&1)<<j for j in range(8)) for i in range(8))
        s.toques(l+[(a,x&0xfe|k) for k in bits(novo)]); s.toques([(a,x)])
    # --- nvSRAM Simtek: STORE e RECALL por software
    def loja(s,guarda=True):
        k=0x1fff if s.c['bits']==13 else 0x7fff; q=(0x0000,0x1555,0x0AAA,0x1FFF,0x10F0,0x0F0F if guarda else 0x0F0E) if s.c['bits']==13 else (0x0E38,0x31C7,0x03E0,0x3C1F,0x303F,0x0FC0 if guarda else 0x0C63)
        s.toques([(x,None) for x in q]); time.sleep(.05)
