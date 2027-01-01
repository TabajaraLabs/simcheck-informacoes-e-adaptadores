#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SIMCHECK Link v1.02 (01/01/2027) - Tabajara Labs - www.tabalabs.com.br
# Programa de PC para o SIMCHECK / SIMCHECK PLUS classico (INNOVENTIONS, firmware 2.54) com o
# modulo de interface serial: tela do aparelho no PC, teclas remotas, mapa dos chips, registro
# dos testes, relatorio e copia do setup. NAO e para o SIMCHECK II.
# Protocolo levantado da ROM e conferido no aparelho; ver secao 12 do manual do firmware.
# Precisa de Python 3 para Windows e do pyserial (py -3 -m pip install pyserial).
# Em portugues ou ingles, conforme o idioma do sistema (da para trocar no rodape).
# Licenca CC BY-NC 4.0. Sem garantia.
import os,sys,time,json,queue,threading,datetime,csv,html,webbrowser,re
VERSAO='1.02'
PASTA=os.path.dirname(os.path.abspath(sys.executable if getattr(sys,'frozen',False) else __file__))
# ------------------------------------------------------------------ protocolo
FASES={0:'STANDBY',0x10:'BASIC TEST',0x1f:'BASIC TEST (curto)',0x20:'EXTENSIVE TEST',0x21:'Voltage Cycling',0x22:'Page Mode',0x23:'Voltage Bounce',
 0x24:'March Up/Down',0x25:'Relative Refresh',0x26:'Relative Spikes',0x27:'Chip-Heat',0x28:'Final Test',0x30:'SINGLE BIT TEST',0x40:'AUTO-LOOP TEST',0x60:'DEMO',0x80:'SETUP',0xff:'DIAGNOSTIC'}
TIPOS={'0':'SIMM/SIP de 30 pinos','1':'SIMM PS/2','2':'SIMM AST','3':'SIMM x16','5':'Chips no adaptador','6':'40-BIT PORT','7':'RAM estática'}
ERROS={'1':'sem memória ou falha geral','2':'erro de ligação, curto ou endereço','3':'bit com defeito','4':'limite de velocidade','5':'Presence Detect não confere'}
# onde cada campo aparece no LCD: fase -> (tamanho, velocidade, tempo, mapa de bits, tensao)
_B=(0x40,0x4a,0,7,None); _R=(None,0x40,0x49,None,None)
CAMPOS={0x10:_B,0x1f:_B,0x20:_B,0x28:_B,0x21:(0x48,0x4a,0,7,0x40),0x22:(None,)*5,0x23:(None,0x40,0x49,None,0),0x24:_R,0x25:_R,0x26:_R,0x27:_R,
 0x30:(0,0x40,0x49,7,None),0x40:(0x49,0,8,None,None),0x60:_B}
_TMEIO=re.compile(rb't(?:\.\d|\d?\d:\d\d(?:[:.]\d+)*(?:\.\d)?)$')
class Decodificador:
    """Transforma os bytes do SIMCHECK (firmware 2.54) em estado + eventos."""
    def __init__(s,evento=lambda *a:None): s.ev=evento; s.buf=bytearray(); s.zera()
    def zera(s):
        s.lcd=[32]*32; s.fase=None; s.cgram=1; s.volts=None; s.tam=''; s.vel=''; s.tipo=''; s.tempo=''; s.bits={}; s.chipvel={}; s.rr=s.rs=s.loop=''; s.erro=''; s.soft=0; s.bitatual=None; s.titulo=False; s.deriva=0
    # --- LCD
    def _esc(s,p,b):
        i=(p&0x40 and 16)+(p&0x3f)
        for c in b:
            if (p&0x3f)<16 or i>=16: 
                if i<32: s.lcd[i]=c
            i+=1
    def _limpa(s,a=0,b=32): s.lcd[a:b]=[32]*(b-a)
    def tela(s): return [''.join(chr(c) if 32<=c<127 else '#' for c in s.lcd[i:i+16]) for i in(0,16)]
    def _campo(s,n): return CAMPOS.get(s.fase,(None,)*5)[n]
    # --- entrada
    def alimenta(s,dados):
        for c in dados:
            if c!=13: s.buf.append(c); continue
            m=bytes(s.buf); s.buf.clear()
            if not m: continue
            if m[0]!=0x74:       # o relogio (interrupcao) pode cair no meio de outra mensagem
                k=_TMEIO.search(m,1)
                if k: s._msg(k[0]); s.buf+=m[:k.start()]; continue
            s._msg(m)
    def _msg(s,m):
        k=chr(m[0]); d=m[1:]; t=d.decode('latin1')
        if s.titulo and k in 'zsadvcqt' and t!='00' and not (s.fase==0x21 and k=='z'): s.titulo=False; s._limpa()
        if k=='l' and d: s._fase(d[0])
        elif k=='x' and d:
            if d[0]==0x40: s.deriva=2
            s.ev('fim_fase',d[0])
        elif k=='w': s._texto(d)
        elif k=='a' and d: s._pos(d[0]&0x7f,d[1:])
        elif k=='g':
            if s.tela()[0].startswith('ERROR:') and len(d)>7: s._limpa(0,16)
            s._esc(7,d)
            if s.fase==0x22 and d[:1]==b'X': pass
            else: s._mapa(d)
        elif k=='z':
            if s.fase!=0: s.tam=t.strip(); s.ev('tamanho',s.tam)
            p=s._campo(0)
            if p is not None: s._esc(p,d)
        elif k=='s':
            s.vel=t.strip(); p=s._campo(1)
            if s.deriva:
                if s.deriva==2: s._limpa(); s._esc(0,b'SPEED DRIFT:'); s._esc(0x46,b'~      ~F1')
                p=0x40 if s.deriva==1 else 0x47; s.deriva-=1
            if p is not None: s._esc(p,d)
            if s.fase==0x30 and s.bitatual is not None and s.bits.get(s.bitatual)=='?': s.chipvel[s.bitatual]=s.vel
            s.ev('velocidade',s.vel)
        elif k=='t':
            if t=='00': s.tempo=''; return
            if t[:1]=='.': s.tempo=s.tempo[:-1]+t[1:] if s.tempo else ''
            else: s.tempo=t
            p=s._campo(2)
            if p is not None and s.tempo:
                x=s.tempo[:16-(p&0xf)] if (p&0xf)<9 else s.tempo[-7:].rjust(7); s._esc(p,x.encode())
            s.ev('tempo',s.tempo)
        elif k=='v' and d:
            s.volts={'0':6.5,'1':5.5,'2':5.0,'3':4.5,'4':4.5,'5':4.0,'6':3.8,'7':3.6}.get(t[0])
            p=s._campo(4)
            if p is not None and s.volts: s._esc(p,b'%.1fV'%s.volts)
            s.ev('tensao',s.volts)
        elif k=='d' and len(d)>1:
            g,n=d[0]-0x30,d[1]-0x30; p=s._campo(3)
            if p is not None: s._esc(p,bytes([g])*n+(b'-' if n==8 else b''))
            for i in range(n): s.bits[i]='ok' if g==7 else '.'
            s.ev('bits')
        elif k=='q' and len(d)>1:
            i=d[0]-0x30; s.bitatual=i; s._esc(7+i,d[1:2]); s.bits[i]={63:'?',7:'ok',0x46:'F'}.get(d[1],'.'); s.ev('bits')
        elif k=='b': s.cgram=2 if t[:1]=='2' else 1
        elif k=='m': s.tipo=t[:1]; s.ev('tipo',TIPOS.get(s.tipo,'?'))
        elif k=='r': s.rr=t[:1]; s.ev('refresh',s.rr)
        elif k=='k': s.rs=t[:1]; s.ev('spikes',s.rs)
        elif k=='y': s.loop=t; s.ev('contador',t)
        elif k=='f' and d: s.soft=d[0]; s.ev('soft',s.soft)
        elif k=='e': s.erro=t[:1]; s.ev('erro',s.erro)
        elif k=='c':
            if t[:1]=='1': s._limpa(16)
            elif t[:1]=='0' and s.fase==0: s._limpa()
            elif t[:1]=='5': s._limpa()
        s.ev('tela')
    def _mapa(s,d):
        for i,c in enumerate(d[:9]):
            if c in(0x46,0x5f,7,0x2d): s.bits[i]={0x46:'F',0x5f:'.',7:'ok',0x2d:None}[c]
            if s.bits.get(i,1) is None: del s.bits[i]
        s.ev('bits')
    def _fase(s,f):
        ant=s.fase; s.fase=f; s.deriva=0
        if f==0x10 or f==0x1f: s.bits={}; s.chipvel={}; s.tam=s.vel=s.tempo=s.rr=s.rs=s.loop=s.erro=''; s.soft=0; s.bitatual=None; s._limpa()
        elif f in(0x21,0x23,0x24,0x25,0x26,0x27,0x28): s._limpa()
        s.ev('fase',f,ant)
    def _texto(s,d):
        if d[:15] in(b'SINGLE BIT TEST',b' AUTO-LOOP TEST',b' VOLTAGE-CYCLIN'): s.titulo=True
        if d[:10]==b'SINGLE BIT': s.bits={}
        if s.fase==0x40 and d[:4]==b'Rel.': s._limpa()
        s._esc(0,d[:16]); 
        if len(d)>16: s._esc(0x40,d[16:32].ljust(16))
        s.ev('texto',d.decode('latin1'))
    def _pos(s,p,d): s._esc(p,d); s.ev('texto',d.decode('latin1'))
# ------------------------------------------------------------------ idioma
def idioma_sistema():
    """'pt' se o sistema estiver em portugues; senao 'en'."""
    try:
        import ctypes; return 'pt' if ctypes.windll.kernel32.GetUserDefaultUILanguage()&0x3ff==0x16 else 'en'
    except Exception: pass
    for v in('LC_ALL','LC_MESSAGES','LANG'):
        x=os.environ.get(v)
        if x: return 'pt' if x.lower().startswith('pt') else 'en'
    return 'en'
IDIOMA='pt'
def T(s): return EN.get(s,s) if IDIOMA=='en' else s
EN={
'o SIMCHECK não respondeu. Ele está ligado e com o cabo serial?':'SIMCHECK did not answer. Is it on, with the serial cable connected?',
'Isto é a demonstração: as teclas só funcionam com o aparelho ligado.':'This is the demo: the keys only work with a real unit connected.',
'sem aparelho na demonstração':'there is no unit in the demo',
'o aparelho não aceitou (está no meio de um teste?)':'the unit refused (is a test running?)',
'resposta incompleta':'incomplete answer','a soma de verificação não confere':'checksum mismatch','faltou a confirmação final':'the final confirmation is missing',
'bit/chip ':'bit/chip ','bits/chips ':'bits/chips ','código ':'code ','gravei, mas a releitura veio diferente':'written, but it read back differently',
'eco errado no byte %d; nada foi gravado na memória do aparelho':'wrong echo at byte %d; nothing was written to the unit',
'Erro: %s':'Error: %s','chip não informado: o teste foi interrompido antes de o aparelho dizer qual':'chip not reported: the test was stopped before the unit told which one',
'sem memória ou falha geral':'no memory or major failure','erro de ligação, curto ou endereço':'wiring, short or address error','bit com defeito':'bad bit','limite de velocidade':'speed limit','Presence Detect não confere':'Presence Detect mismatch',
'SIMM/SIP de 30 pinos':'30-pin SIMM/SIP','SIMM PS/2':'PS/2 SIMM','SIMM AST':'AST SIMM','SIMM x16':'x16 SIMM','Chips no adaptador':'Chips in the adapter','RAM estática':'Static RAM','BASIC TEST (curto)':'BASIC TEST (short)',
'CHIPS / BITS':'CHIPS / BITS','ETAPAS':'TEST PHASES','ETAPAS PULADAS NO TESTE':'PHASES TO SKIP','SETUP DO APARELHO':'UNIT SETUP',
'Desconectado':'Disconnected','Demonstração':'Demo','Conectar':'Connect','Desconectar':'Disconnect','Parar':'Stop','Painel':'Panel','Registro':'Test log','Setup':'Setup','Serial':'Serial',
'volta ao início':'back to start','Aguardando':'Waiting','Início':'Start','Etiqueta':'Label','Tamanho':'Size','Veloc.':'Speed','Resultado':'Result','Detalhe':'Details','Tempo':'Time','Comentário':'Comment','Nº':'No.',
'demonstração':'demo','Planilha gravada.':'Spreadsheet saved.','Relatório aberto no navegador: Ctrl+P imprime ou salva em PDF.':'Report opened in your browser: Ctrl+P prints it or saves a PDF.',
'Editar...':'Edit...','Relatório para imprimir':'Printable report','Exportar planilha (CSV)...':'Export spreadsheet (CSV)...','Apagar':'Delete',
'Ainda não lido. Com o SIMCHECK em espera (standby), clique em "Ler do aparelho".':'Not read yet. With SIMCHECK in standby, click "Read from unit".',
'Lendo...':'Reading...','Gravar no aparelho':'Write to unit','Gravar no aparelho...':'Write to unit...','Ler do aparelho':'Read from unit','Salvar em arquivo...':'Save to file...','Abrir arquivo...':'Open file...','Carregar o padrão':'Load defaults',
'Gravar este setup na memória permanente do SIMCHECK?\n\nO setup atual será trocado. Se ainda não tem cópia dele, cancele, leia e salve em arquivo primeiro.':'Write this setup to the permanent memory of SIMCHECK?\n\nThe current setup will be replaced. If you have no copy of it, cancel, read it and save it to a file first.',
'Gravar sessão':'Record session','Parar e salvar gravação...':'Stop and save recording...','Tocar gravação...':'Play recording...','Esconder o relógio':'Hide the clock',
'Demonstração: gravação de um teste real com 8 chips 4164':'Demo: recording of a real test with eight 4164 chips','Fim da demonstração':'End of the demo',
'Conecte primeiro, ou veja a demonstração.':'Connect first, or watch the demo.','TESTANDO...':'TESTING...','BASIC OK, continua...':'BASIC OK, going on...','PASSOU':'PASSED','DEFEITO: ':'FAULT: ',
'Fase':'Phase','Módulo':'Module','Velocidade':'Speed','Tensão de teste':'Test voltage','Voltas do loop':'Loop count','Soft errors':'Soft errors','desligada':'off','Voltas':'Loops','Etapas':'Phases',
'Teste nº %d':'Test no. %d','Não há testes no registro.':'The test log is empty.','Relatório SIMCHECK':'SIMCHECK report','Relatório de teste de memória':'Memory test report',
'Tamanho: ':'Size: ','Velocidade: ':'Speed: ','Opções de módulo ligadas: ':'Module options on: ','nenhuma':'none','automático':'automatic','automática':'automatic','forçada':'forced','limite':'limit','forçado (código %02Xh, %d bits)':'forced (code %02Xh, %d bits)','%s (índice %02Xh)':'%s (index %02Xh)',
'Conecte primeiro.':'Connect first.','O SIMCHECK está no meio de um teste. Aperte ESC antes.':'SIMCHECK is running a test. Press ESC first.','Lido do aparelho em ':'Read from the unit on ','Leia o setup ou abra um arquivo primeiro.':'Read the setup or open a file first.','Gravando e conferindo...':'Writing and checking...','Leia o setup primeiro.':'Read the setup first.','Setup salvo.':'Setup saved.',' (ainda não gravado no aparelho)':' (not written to the unit yet)',
'Gravado e conferido em ':'Written and checked on ','Este arquivo não é um setup do SIMCHECK.':'This file is not a SIMCHECK setup.','Aberto de ':'Opened from ',
'Padrão: tudo automático, nenhuma etapa pulada (ainda não gravado no aparelho)':'Defaults: everything automatic, no phase skipped (not written to the unit yet)',
'Os limites de soft errors, refresh e spikes não passam pela serial: eles só se ajustam no aparelho (F2, TEST SETUP, LIMITS).':'The soft error, refresh and spikes limits do not go through the serial link: set them on the unit (F2, TEST SETUP, LIMITS).',
'Escolha a porta serial.':'Choose the serial port.','%s aberta, esperando o SIMCHECK...':'%s open, waiting for SIMCHECK...','Porta: ':'Port: ','Porta ':'Port ',
'Etiqueta do próximo teste:':'Label for the next test:','(se terminar em número, ele avança sozinho)':'(a trailing number goes up by itself)','Nome no relatório: ':'Name on the report: ',
'BASIC OK, EXTENSIVE interrompido':'BASIC OK, EXTENSIVE stopped','%s voltas':'%s loops','Defeito':'Fault','Atenção':'Note','Etapas concluídas':'Completed phases','Voltas do AUTO-LOOP':'AUTO-LOOP count','Tempo de teste':'Test time',
'Apagar %d teste(s) do registro? Não dá para desfazer.':'Delete %d test(s) from the log? This cannot be undone.','Sem nada selecionado, relatório e planilha levam tudo.':'With nothing selected, report and spreadsheet include everything.',
'BASIC curto (teste parcial)':'Short BASIC (partial test)','Pular ':'Skip ',
'Falta o pyserial: rode  py -3 -m pip install pyserial':'pyserial is missing: run  py -3 -m pip install pyserial','Falta o pyserial':'pyserial is missing','Abra o Prompt de Comando e rode:\n\npy -3 -m pip install pyserial':'Open the Command Prompt and run:\n\npy -3 -m pip install pyserial',
'chip ':'chip ','chips ':'chips ','Não consegui gravar o registro: %s':'Could not save the test log: %s','Salvar':'Save','Planilha CSV':'CSV spreadsheet','o EXTENSIVE foi interrompido antes do fim':'EXTENSIVE was stopped before the end',
'Setup do SIMCHECK':'SIMCHECK setup','Gravação do SIMCHECK':'SIMCHECK recording','Gravação':'Recording','Não consegui abrir a porta.\nFeche a ponte ou outro programa que a esteja usando.\n\n':'Could not open the port.\nClose any other program that is using it.\n\n',
'SIMCHECK conectado em %s':'SIMCHECK connected on %s','Sem sinal há %d s (em algumas etapas do teste isso é normal)':'No signal for %d s (normal in some test phases)','Porta aberta, mas nada do SIMCHECK. O módulo serial precisa estar encaixado antes de ligar o aparelho.':'Port open, but nothing from SIMCHECK. The serial module must be attached before the unit is switched on.',
'A porta caiu: ':'The port went away: ','Não deu certo: ':'It did not work: ','DEFEITO':'FAULT','INTERROMPIDO':'STOPPED','Conjunto':'Set','Idioma: ':'Language: ','automático (%s)':'automatic (%s)',
'Trocar o idioma':'Change the language','Há um teste em andamento. Aperte ESC e troque o idioma depois.':'A test is running. Press ESC, then change the language.'}
# ------------------------------------------------------------------ ligacao serial
PADRAO=bytes([0x61,1,0x61,0,0,0,0x10]+[0]*15)
class Ligacao:
    """Porta serial com os cuidados que o firmware 2.54 exige:
    - ele le 1 byte a cada 200 ms e guarda so 3: uma tecla por vez, com folga;
    - '{' sozinho trava o aparelho: '{' e a letra vao juntos, longe do instante da leitura,
      que e achado pela resposta a um ESC (periodo de 200 ms)."""
    def __init__(s,ser,saida):
        s.ser=ser; s.saida=saida; s.rx=bytearray(); s.cru=False; s.viva=True; s.ult=0; s.t0=time.time(); s.fila=queue.Queue(); s.grav=None
        threading.Thread(target=s._le,daemon=True).start(); threading.Thread(target=s._manda,daemon=True).start()
    def _le(s):
        while s.viva:
            try: b=s.ser.read(s.ser.in_waiting or 1)
            except Exception as e:
                if s.viva: s.viva=False; s.saida(('caiu',str(e)))
                return
            if b:
                s.ult=time.time(); s.rx+=b
                if s.grav is not None: s.grav.append([int((s.ult-s.t0)*1000),b.hex()])
                s.saida(('cru',b)) if s.cru else s.saida(('rx',b))
    def _tx(s,b):
        try: s.ser.write(b); s.ser.flush()
        except Exception as e:
            if s.viva: s.viva=False; s.saida(('caiu',str(e)))
        s.saida(('tx',b))
    def _manda(s):
        while s.viva:
            f=s.fila.get()
            if f is None: return
            try: f()
            except Exception as e: s.saida(('aviso',T('Erro: %s')%e))
    def tecla(s,n):
        if s.fila.qsize()<4: s.fila.put(lambda: (s._tx(b'%d'%n),time.sleep(.45)))
    def fecha(s):
        s.viva=False; s.fila.put(None)
        try: s.ser.close()
        except Exception: pass
    def _byte(s,i,t):
        f=time.time()+t
        while time.time()<f and s.viva:
            if len(s.rx)>i: return s.rx[i]
            time.sleep(.001)
        return None
    def _chave(s,c):
        i=len(s.rx); s._tx(b'0')
        if s._byte(i,2.5) is None: raise IOError(T('o SIMCHECK não respondeu. Ele está ligado e com o cabo serial?'))
        t=time.time(); f=t+8
        while time.time()<f and time.time()-s.ult<.8: time.sleep(.01)
        n=int((time.time()-t)/.2)+2; time.sleep(max(0,t+n*.2+.09-time.time()))
        i=len(s.rx); s.cru=True; s._tx(b'{'+c); return i
    def _le_setup(s):
        i=s._chave(b'R')
        try:
            a=s._byte(i,2)
            if a!=0x2a: raise IOError(T('o aparelho não aceitou (está no meio de um teste?)'))
            if s._byte(i+23,3) is None: raise IOError(T('resposta incompleta'))
            d=bytes(s.rx[i+1:i+22])
            if s.rx[i+22]!=0x43 or s.rx[i+23]!=sum(d)&255: raise IOError(T('a soma de verificação não confere'))
            return d+b'\0'
        finally: time.sleep(.1); s.cru=False
    def _grava_setup(s,d):
        i=s._chave(b'S')
        try:
            if s._byte(i,2)!=0x2a: raise IOError(T('o aparelho não aceitou (está no meio de um teste?)'))
            for n,x in enumerate(d):
                s.ser.write(bytes([x]))
                if s._byte(i+1+n,1)!=(x+1)&255: raise IOError(T('eco errado no byte %d; nada foi gravado na memória do aparelho')%n)
            if s._byte(i+23,3)!=0x2a: raise IOError(T('faltou a confirmação final'))
        finally: time.sleep(.1); s.cru=False
    def le_setup(s,fim):
        def f():
            try: r=('setup',s._le_setup())
            except IOError as e: r=('setup_erro',str(e))
            s.saida(r+(fim,))
        s.fila.put(f)
    def grava_setup(s,d,fim):
        def f():
            try:
                s._grava_setup(d); time.sleep(4); v=s._le_setup()
                r=('setup',v) if v[:21]==d[:21] else ('setup_erro',T('gravei, mas a releitura veio diferente'))
            except IOError as e: r=('setup_erro',str(e))
            s.saida(r+(fim,))
        s.fila.put(f)
class Replay:
    """Toca uma gravacao no lugar do aparelho."""
    def __init__(s,dados,saida,vel=1.0):
        s.d=dados; s.saida=saida; s.vel=vel; s.viva=True; s.ult=time.time(); s.grav=None; threading.Thread(target=s._toca,daemon=True).start()
    def _toca(s):
        t=s.d[0][0] if s.d else 0
        for ms,h in s.d:
            f=time.time()+max(0,ms-t)/1000/s.vel; t=ms
            while s.viva and time.time()<f: time.sleep(min(.02,max(0,f-time.time())))
            if not s.viva: return
            s.ult=time.time(); s.saida(('rx',bytes.fromhex(h)))
        s.saida(('fim_replay',))
    def tecla(s,n): s.saida(('aviso',T('Isto é a demonstração: as teclas só funcionam com o aparelho ligado.')))
    def le_setup(s,fim): s.saida(('setup',PADRAO,fim))
    def grava_setup(s,d,fim): s.saida(('setup_erro',T('sem aparelho na demonstração'),fim))
    def fecha(s): s.viva=False
# ------------------------------------------------------------------ registro dos testes
class Ensaio:
    """Junta os eventos do decodificador em uma ficha por teste."""
    def __init__(s,dec,pronto): s.d=dec; s.pronto=pronto; s.r=None
    def evento(s,n,*a):
        d=s.d
        if n=='fase':
            f=a[0]
            if f in(0x10,0x1f): s.fecha(); s.r=dict(inicio=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),basic='',ext='',erro='',cod='',falhas=[],fases=[],chips={},tipo='',tam='',vel='',tempo='',rr='',rs='',loops='',soft=0); s.passos=0
            elif s.r is not None:
                if f==0: s.fecha()
                elif f==0x30: s.r['fases'].append('SINGLE BIT')
                elif f==0x40: s.r['fases'].append('AUTO-LOOP')
            return
        r=s.r
        if r is None: return
        if d.fase in(0x10,0x1f,0x20,0x21,0x28) and d.tam: r['tam']=d.tam
        if d.fase in(0x10,0x1f) and d.vel: r['vel']=d.vel
        if d.tempo: r['tempo']=d.tempo
        if n=='fim_fase' and a[0] in FASES and 0x20<a[0]<0x30 and not r['cod']: r['fases'].append(FASES[a[0]])
        elif n=='tipo': r['tipo']=a[0]
        elif n=='refresh': r['rr']=a[0]
        elif n=='spikes': r['rs']=a[0]
        elif n=='soft': r['soft']=max(r['soft'],a[0])
        elif n=='contador' and d.fase==0x40: r['loops']=a[0]
        elif n=='texto':
            t=' '.join(a[0].split())
            if t.startswith('BASIC TEST OK'): r['basic']='OK'
            elif 'COMPLETED - OK' in t or 'TEST END - OK' in t: r['ext']='OK'
            elif t.startswith('ERROR') or 'FAULT' in t or 'FAILURE' in t: r['erro']=(r['erro']+' / '+t).strip(' /') if t not in r['erro'] else r['erro']
        elif n=='bits':
            s.falhas()
            if d.fase==0x30:
                for i,v in d.chipvel.items(): r['chips'][str(i+1)]=[v,{'ok':'OK','F':'F'}.get(d.bits.get(i),'')or r['chips'].get(str(i+1),['',''])[1]]
        elif n=='erro': r['cod']=a[0]; s.falhas()
    def falhas(s):
        for i,v in s.d.bits.items():
            if v=='F' and i+1 not in s.r['falhas']: s.r['falhas'].append(i+1)
    def fecha(s):
        r=s.r; s.r=None
        if r is None: return
        r['resultado']=resultado(r); s.pronto(r)
def resultado(r):
    if r.get('falhas') or r.get('cod') or r.get('erro'): return 'DEFEITO'
    return 'OK' if r.get('basic')=='OK' else 'INTERROMPIDO'
def defeito(r):
    p=[]
    if r.get('falhas'): p.append((T('bit/chip ') if len(r['falhas'])==1 else T('bits/chips '))+', '.join(map(str,sorted(r['falhas']))))
    if r.get('cod'): p.append(T(ERROS.get(r['cod'],''))or T('código ')+r['cod'])
    if r.get('erro'): p.append(r['erro'])
    if r.get('erro') and not r.get('cod') and not r.get('falhas'): p.append(T('chip não informado: o teste foi interrompido antes de o aparelho dizer qual'))
    return ' · '.join(p)
def parou(r): return r['resultado']=='OK' and r.get('ext')!='OK' and any(f in r.get('fases',[]) for c,f in FASES.items() if 0x20<c<0x30)
# gravacao de um teste real: [milissegundo, bytes em hexa]
DEMO='[[0,"0d"],[1,"6c00000d"],[2,"766f6f0d"],[136,"6330300d"],[136,"61c046313d424153494320544553540d"],[138,"618050555420312d392043484950530d"],[2201,"0d"],[2202,"6c10100d"],[2203,"7632320d"],[2301,"7430300d"],[2344,"6231310d"],[2389,"6d35350d"],[2389,"7430300d"],[2391,"7633330d"],[2391,"7a36344b78380d"],[2392,"74303a30302e300d"],[2392,"7632320d"],[2421,"742e320d"],[2421,"7633330d"],[2421,"733130356e53200d"],[2422,"6435380d"],[2422,"6435380d"],[2596,"742e340d"],[2617,"6434380d"],[2796,"742e360d"],[2814,"6433380d"],[2996,"742e380d"],[3011,"6432380d"],[3201,"74303a30312e300d"],[3212,"6431380d"],[3397,"742e320d"],[3408,"6430380d"],[3597,"742e340d"],[3614,"7810100d"],[3614,"766f6f0d"],[3614,"6437380d"],[6194,"7742415349432054455354204f4b2020200d"],[8214,"774553433d45584954202020202020202046313d455854454e53495645202020200d"],[10215,"7746323d4155544f2d4c4f4f502020202046333d53494e474c45204249542020200d"],[12215,"774553433d45584954202020202020202046313d455854454e53495645202020200d"],[14216,"7746323d4155544f2d4c4f4f502020202046333d53494e474c45204249542020200d"],[16188,"0d"],[16188,"6c20200d"],[16190,"7632320d"],[16358,"7720455854454e534956452054455354202020202020204d4f44452020202020200d"],[17432,"0d"],[17433,"6c21210d"],[17434,"7430300d"],[17435,"7720564f4c544147452d4359434c494e47202020202020202020202020202020200d"],[17437,"7a36344b78380d"],[19000,"733130356e53200d"],[19000,"7633330d"],[19002,"6435380d"],[19099,"7632320d"],[19184,"742e380d"],[19204,"7633330d"],[19204,"6434380d"],[19303,"7631310d"],[19388,"74303a30322e300d"],[19412,"7632320d"],[19412,"6433380d"],[19511,"7631310d"],[19584,"742e320d"],[19616,"7633330d"],[19616,"6432380d"],[19715,"7632320d"],[19784,"742e340d"],[19820,"7631310d"],[19820,"6431380d"],[19918,"7633330d"],[19984,"742e360d"],[20024,"7632320d"],[20024,"6430380d"],[20122,"7633330d"],[20184,"742e380d"],[20269,"7821210d"],[20270,"6600000d"],[20271,"6331310d"],[20273,"0d"],[20274,"6c22220d"],[20274,"77464153542050414745204d4f444520204645415455524520544553540d"],[20388,"74303a30332e300d"],[20584,"742e320d"],[20784,"742e340d"],[20984,"742e360d"],[21184,"742e380d"],[21389,"74303a30342e300d"],[21585,"742e320d"],[21785,"742e340d"],[21985,"742e360d"],[22185,"742e380d"],[22389,"74303a30352e300d"],[22585,"742e320d"],[22785,"742e340d"],[22985,"742e360d"],[23185,"742e380d"],[23389,"74303a30362e300d"],[23585,"742e320d"],[23820,"742e340d"],[23821,"77544553543a2020202020202020202020464153542050414745204d4f44450d"],[23985,"742e360d"],[24186,"742e380d"],[24390,"74303a30372e300d"],[24586,"742e320d"],[24786,"742e340d"],[24826,"61874f4b0d"],[24986,"742e360d"],[25186,"742e380d"],[25390,"74303a30382e300d"],[25586,"742e320d"],[25787,"742e340d"],[25986,"742e360d"],[26186,"742e380d"],[26391,"74303a30392e300d"],[26586,"742e320d"],[26786,"742e340d"],[26987,"742e360d"],[27187,"742e380d"],[27391,"74303a31302e300d"],[27587,"742e320d"],[27787,"742e340d"],[27987,"742e360d"],[28187,"742e380d"],[28391,"74303a31312e300d"],[28587,"742e320d"],[28854,"742e340d"],[28855,"6600000d"],[28856,"6331310d"],[28858,"7822220d"],[28859,"0d"],[28859,"6c23230d"],[28860,"772020202020564f4c542d424f554e4345202020202020202020202020202020200d"],[28861,"733130356e53200d"],[28861,"7631310d"],[28987,"742e360d"],[29089,"7633330d"],[29187,"742e380d"],[29392,"74303a31322e300d"],[29541,"7631310d"],[29588,"742e320d"],[29756,"7631310d"],[29788,"742e340d"],[29994,"742e360d"],[29994,"7633330d"],[30188,"742e380d"],[30392,"74303a31332e300d"],[30446,"7631310d"],[30588,"742e320d"],[30661,"7631310d"],[30788,"742e340d"],[30896,"7633330d"],[30988,"742e360d"],[31188,"742e380d"],[31344,"7631310d"],[31392,"74303a31342e300d"],[31563,"7631310d"],[31588,"742e320d"],[31788,"742e340d"],[31801,"7633330d"],[31988,"742e360d"],[32188,"742e380d"],[32248,"7631310d"],[32393,"74303a31352e300d"],[32515,"7823230d"],[32515,"6600000d"],[32517,"0d"],[32518,"6c24240d"],[32519,"7824240d"],[32520,"0d"],[32521,"6c25250d"],[32524,"733130356e53200d"],[32526,"7752656c2e2052656672657368202020200d"],[32588,"742e320d"],[32789,"742e340d"],[32989,"742e360d"],[33189,"742e380d"],[33393,"74303a31362e300d"],[33589,"742e320d"],[33789,"742e340d"],[33989,"742e360d"],[34189,"742e380d"],[34393,"74303a31372e300d"],[34589,"742e320d"],[34789,"742e340d"],[34989,"742e360d"],[35189,"742e380d"],[35394,"74303a31382e300d"],[35589,"742e320d"],[35790,"742e340d"],[35990,"742e360d"],[36190,"742e380d"],[36394,"74303a31392e300d"],[36590,"742e320d"],[36790,"742e340d"],[36990,"742e360d"],[37190,"742e380d"],[37394,"74303a32302e300d"],[37590,"742e320d"],[37790,"742e340d"],[37990,"742e360d"],[38190,"742e380d"],[38395,"74303a32312e300d"],[38590,"742e320d"],[38791,"742e340d"],[38991,"742e360d"],[39191,"742e380d"],[39395,"74303a32322e300d"],[39591,"742e320d"],[39791,"742e340d"],[39991,"742e360d"],[40191,"742e380d"],[40395,"74303a32332e300d"],[40591,"742e320d"],[40791,"742e340d"],[40991,"742e360d"],[41191,"742e380d"],[41396,"74303a32342e300d"],[41591,"742e320d"],[41792,"742e340d"],[41992,"742e360d"],[42192,"742e380d"],[42396,"74303a32352e300d"],[42592,"742e320d"],[42792,"742e340d"],[42928,"7236360d"],[42928,"618d360d"],[42992,"742e360d"],[43192,"742e380d"],[43396,"74303a32362e300d"],[43592,"742e320d"],[43792,"742e340d"],[43992,"742e360d"],[44192,"742e380d"],[44397,"74303a32372e300d"],[44593,"742e320d"],[44860,"742e340d"],[44860,"7825250d"],[44862,"0d"],[44864,"6c27270d"],[44865,"733130356e53200d"],[44866,"77434849502d48454154204d4f44452020202020202020202020202020202020200d"],[44866,"7631310d"],[44868,"733130356e53200d"],[44993,"742e360d"],[45193,"742e380d"],[45397,"74303a32382e300d"],[45593,"742e320d"],[45793,"742e340d"],[45993,"742e360d"],[46193,"742e380d"],[46397,"74303a32392e300d"],[46593,"742e320d"],[46793,"742e340d"],[46993,"742e360d"],[47194,"742e380d"],[47398,"74303a33302e300d"],[47594,"742e320d"],[47794,"742e340d"],[47994,"742e360d"],[48194,"742e380d"],[48398,"74303a33312e300d"],[48594,"742e320d"],[48795,"742e340d"],[48994,"742e360d"],[49194,"742e380d"],[49398,"74303a33322e300d"],[49594,"742e320d"],[49794,"742e340d"],[49994,"742e360d"],[50195,"742e380d"],[50399,"74303a33332e300d"],[50595,"742e320d"],[50795,"742e340d"],[50995,"742e360d"],[51195,"742e380d"],[51399,"74303a33342e300d"],[51595,"742e320d"],[51795,"742e340d"],[51995,"742e360d"],[52195,"742e380d"],[52400,"74303a33352e300d"],[52595,"742e320d"],[52795,"742e340d"],[52995,"742e360d"],[53195,"742e380d"],[53400,"74303a33362e300d"],[53596,"742e320d"],[53796,"742e340d"],[53996,"742e360d"],[54196,"742e380d"],[54400,"74303a33372e300d"],[54596,"742e320d"],[54796,"742e340d"],[54996,"742e360d"],[55196,"742e380d"],[55400,"74303a33382e300d"],[55596,"742e320d"],[55796,"742e340d"],[55997,"742e360d"],[56197,"742e380d"],[56401,"74303a33392e300d"],[56597,"742e320d"],[56797,"742e340d"],[56997,"742e360d"],[57197,"742e380d"],[57401,"74303a34302e300d"],[57597,"742e320d"],[57797,"742e340d"],[57997,"742e360d"],[58197,"742e380d"],[58402,"74303a34312e300d"],[58597,"742e320d"],[58797,"742e340d"],[58997,"742e360d"],[59198,"742e380d"],[59402,"74303a34322e300d"],[59598,"742e320d"],[59798,"742e340d"],[59998,"742e360d"],[60198,"742e380d"],[60402,"74303a34332e300d"],[60598,"742e320d"],[60798,"742e340d"],[60998,"742e360d"],[61198,"742e380d"],[61402,"74303a34342e300d"],[61598,"742e320d"],[61799,"742e340d"],[61998,"742e360d"],[62199,"742e380d"],[62403,"74303a34352e300d"],[63203,"0d"],[63203,"6c00000d"],[63204,"766f6f0d"],[63339,"6330300d"],[63339,"61c046313d424153494320544553540d"],[63339,"618050555420312d392043484950530d"],[65404,"0d"],[65405,"6c10100d"],[65405,"7632320d"],[65504,"7430300d"],[65547,"6231310d"],[65592,"6d35350d"],[65592,"7430300d"],[65593,"7633330d"],[65593,"7a36344b78380d"],[65593,"74303a30302e300d"],[65593,"7632320d"],[65623,"742e320d"],[65624,"7633330d"],[65624,"733130356e53200d"],[65624,"6435380d"],[65624,"6435380d"],[65799,"742e340d"],[65820,"6434380d"],[65999,"742e360d"],[66017,"6433380d"],[66199,"742e380d"],[66213,"6432380d"],[66403,"74303a30312e300d"],[66414,"6431380d"],[66599,"742e320d"],[66611,"6430380d"],[66799,"742e340d"],[66816,"7810100d"],[66816,"766f6f0d"],[66817,"6437380d"],[69397,"7742415349432054455354204f4b2020200d"],[71417,"774553433d45584954202020202020202046313d455854454e53495645202020200d"],[73417,"7746323d4155544f2d4c4f4f502020202046333d53494e474c45204249542020200d"],[73621,"0d"],[73622,"6c30300d"],[73622,"7753494e474c45204249542054455354202020202020204d4f44452020202020200d"],[75991,"7430300d"],[75991,"7633330d"],[76044,"6330300d"],[76045,"6180426974310d"],[76048,"79310d"],[76049,"71303f0d"],[76061,"733130306e53200d"],[76184,"742e320d"],[76384,"742e340d"],[76584,"742e360d"],[76785,"742e380d"],[76990,"7430303a30312e300d"],[77084,"7130070d"],[77084,"6330300d"],[77085,"6180426974320d"],[77085,"79320d"],[77085,"71313f0d"],[77102,"733131306e53200d"],[77185,"742e320d"],[77385,"742e340d"],[77585,"742e360d"],[77785,"742e380d"],[77990,"7430303a30322e300d"],[78177,"7131070d"],[78177,"6330300d"],[78178,"6180426974330d"],[78178,"79330d"],[78178,"71323f0d"],[78185,"742e320d"],[78197,"733130306e53200d"],[78385,"742e340d"],[78585,"742e360d"],[78785,"742e380d"],[78991,"7430303a30332e300d"],[79185,"742e320d"],[79220,"7132070d"],[79220,"6330300d"],[79221,"6180426974340d"],[79224,"79340d"],[79225,"71333f0d"],[79237,"733130306e53200d"],[79386,"742e340d"],[79586,"742e360d"],[79786,"742e380d"],[79991,"7430303a30342e300d"],[80186,"742e320d"],[80259,"7133070d"],[80260,"6330300d"],[80260,"6180426974350d"],[80260,"79350d"],[80260,"71343f0d"],[80276,"733130306e53200d"],[80386,"742e340d"],[80586,"742e360d"],[80786,"742e380d"],[80810,"733130306e53200d"],[80991,"7430303a30352e300d"],[81186,"742e320d"],[81386,"742e340d"],[81586,"742e360d"],[81786,"742e380d"],[81832,"7134070d"],[81833,"6330300d"],[81833,"6180426974360d"],[81833,"79360d"],[81833,"71353f0d"],[81850,"733130306e53200d"],[81992,"7430303a30362e300d"],[82186,"742e320d"],[82387,"742e340d"],[82587,"742e360d"],[82787,"742e380d"],[82872,"7135070d"],[82872,"6330300d"],[82873,"6180426974370d"],[82873,"79370d"],[82873,"71363f0d"],[82889,"733130306e53200d"],[82992,"7430303a30372e300d"],[83187,"742e320d"],[83387,"742e340d"],[83587,"742e360d"],[83787,"742e380d"],[83912,"7136070d"],[83912,"6330300d"],[83912,"6180426974380d"],[83913,"79380d"],[83913,"71373f0d"],[83929,"733130306e53200d"],[83992,"7430303a30382e300d"],[84187,"742e320d"],[84387,"742e340d"],[84587,"742e360d"],[84787,"742e380d"],[84937,"7137070d"],[84937,"7631310d"],[84993,"7430303a30392e300d"],[85187,"742e320d"],[85388,"7a36344b78380d"],[85388,"733130356e53200d"],[85388,"742e340d"],[85588,"742e360d"],[85788,"742e380d"],[85993,"7430303a31302e300d"],[86188,"742e320d"],[86388,"742e340d"],[86588,"742e360d"],[86788,"742e380d"],[86993,"7430303a31312e300d"],[87188,"742e320d"],[87388,"742e340d"],[87588,"742e360d"],[87788,"742e380d"],[87994,"7430303a31322e300d"],[88188,"742e320d"],[88389,"742e340d"],[88597,"742e360d"],[88597,"6335350d"],[88598,"7633330d"],[88650,"6330300d"],[88651,"6180426974310d"],[88651,"79310d"],[88651,"71303f0d"],[88668,"733130306e53200d"],[88789,"742e380d"],[88994,"7430303a31332e300d"],[89189,"742e320d"],[89989,"0d"],[89989,"6c10100d"],[89989,"7632320d"],[90089,"7430300d"],[90132,"6231310d"],[90176,"6d35350d"],[90177,"7430300d"],[90177,"7633330d"],[90177,"7a36344b78380d"],[90177,"74303a30302e300d"],[90177,"7632320d"],[90208,"742e320d"],[90208,"7633330d"],[90209,"733130356e53200d"],[90209,"6435380d"],[90209,"6435380d"],[90384,"742e340d"],[90405,"6434380d"],[90584,"742e360d"],[90601,"6433380d"],[90784,"742e380d"],[90798,"6432380d"],[90988,"74303a30312e300d"],[90999,"6431380d"],[91184,"742e320d"],[91196,"6430380d"],[91384,"742e340d"],[91401,"7810100d"],[91401,"766f6f0d"],[91401,"6437380d"],[93982,"7742415349432054455354204f4b2020200d"],[96002,"774553433d45584954202020202020202046313d455854454e53495645202020200d"],[98002,"7746323d4155544f2d4c4f4f502020202046333d53494e474c45204249542020200d"],[98173,"0d"],[98174,"6c40400d"],[98174,"7632320d"],[98341,"77204155544f2d4c4f4f502054455354202020202020204d4f44452020202020200d"],[100617,"7a36344b78380d"],[100617,"733130356e53200d"],[100618,"6330300d"],[100618,"61c04c4f4f5023300d"],[100618,"79300d"],[100618,"733130356e53200d"],[100618,"7633330d"],[100619,"6600000d"],[100769,"742e340d"],[100969,"742e360d"],[101169,"742e380d"],[101378,"7430303a30303a31312e300d"],[101569,"742e320d"],[101770,"742e340d"],[101970,"742e360d"],[102170,"742e380d"],[102378,"7430303a30303a31322e300d"],[102570,"742e320d"],[102770,"742e340d"],[102970,"742e360d"],[103170,"742e380d"],[103378,"7430303a30303a31332e300d"],[103570,"742e320d"],[103770,"742e340d"],[103970,"742e360d"],[104170,"742e380d"],[104379,"7430303a30303a31342e300d"],[104571,"742e320d"],[104771,"742e340d"],[104897,"6330300d"],[104898,"61c04c4f4f5023310d"],[104898,"79310d"],[104898,"733130356e53200d"],[104898,"7633330d"],[104971,"742e360d"],[105171,"742e380d"],[105379,"7430303a30303a31352e300d"],[105571,"742e320d"],[105771,"742e340d"],[105971,"742e360d"],[106171,"742e380d"],[106379,"7430303a30303a31362e300d"],[106571,"742e320d"],[106771,"742e340d"],[106971,"742e360d"],[107171,"742e380d"],[107380,"7430303a30303a31372e300d"],[107571,"742e320d"],[107772,"742e340d"],[107972,"742e360d"],[108172,"742e380d"],[108380,"7430303a30303a31382e300d"],[108572,"742e320d"],[108772,"742e340d"],[108972,"742e360d"],[109181,"6330300d"],[109181,"61c04c4f4f5023320d"],[109182,"79320d"],[109182,"733130356e53200d"],[109182,"7633330d"],[109381,"7430303a30303a31392e300d"],[109572,"742e320d"],[109772,"742e340d"],[109972,"742e360d"],[110173,"742e380d"],[110381,"7430303a30303a32302e300d"],[110573,"742e320d"],[110773,"742e340d"],[110973,"742e360d"],[111173,"742e380d"],[111381,"7430303a30303a32312e300d"],[111572,"742e320d"],[111773,"742e340d"],[111973,"742e360d"],[112172,"742e380d"],[112382,"7430303a30303a32322e300d"],[112573,"742e320d"],[112773,"742e340d"],[112973,"742e360d"],[113173,"742e380d"],[113382,"7430303a30303a32332e300d"],[113480,"6330300d"],[113480,"61c04c4f4f5023330d"],[113481,"79330d"],[113481,"733130356e53200d"],[113481,"7633330d"],[113574,"742e320d"],[113774,"742e340d"],[113974,"742e360d"],[114174,"742e380d"],[114382,"7430303a30303a32342e300d"],[114574,"742e320d"],[114774,"742e340d"],[114974,"742e360d"],[115174,"742e380d"],[115383,"7430303a30303a32352e300d"],[115574,"742e320d"],[115774,"742e340d"],[115974,"742e360d"],[116174,"742e380d"],[116383,"7430303a30303a32362e300d"],[116575,"742e320d"],[116775,"742e340d"],[116975,"742e360d"],[117175,"742e380d"],[117383,"7430303a30303a32372e300d"],[117575,"742e320d"],[117768,"6330300d"],[117768,"61c04c4f4f5023340d"],[117769,"79340d"],[117769,"733130356e53200d"],[117769,"7633330d"],[117769,"6600000d"],[117775,"742e340d"],[117975,"742e360d"],[118175,"742e380d"],[118384,"7430303a30303a32382e300d"],[118575,"742e320d"],[118775,"742e340d"],[118975,"742e360d"],[119175,"742e380d"],[119384,"7430303a30303a32392e300d"],[119576,"742e320d"],[119776,"742e340d"],[119976,"742e360d"],[120176,"742e380d"],[120384,"7430303a30303a33302e300d"],[120576,"742e320d"],[120776,"742e340d"],[120976,"742e360d"],[121176,"742e380d"],[121385,"7430303a30303a33312e300d"],[121576,"742e320d"],[121776,"742e340d"],[121976,"742e360d"],[122052,"6330300d"],[122052,"61c04c4f4f5023350d"],[122052,"79350d"],[122052,"733130356e53200d"],[122052,"7633330d"],[122177,"742e380d"],[122385,"7430303a30303a33322e300d"],[122577,"742e320d"],[122777,"742e340d"],[122977,"742e360d"],[123177,"742e380d"],[123385,"7430303a30303a33332e300d"],[123590,"742e320d"],[123590,"7840400d"],[123590,"766f6f0d"],[123590,"6600000d"],[123616,"733130356e53200d"],[123616,"733130356e53200d"],[123616,"6334340d"],[128614,"77534f4654204552524f5220434f554e54574153202020202020202020202020200d"],[128615,"61c4300d"],[133626,"7752656c2e2052656672657368202020200d"],[133626,"618d3f0d"],[133626,"61c052656c2e205370696b657320202020200d"],[133627,"61cd3f0d"],[138587,"0d"],[138588,"6c00000d"],[138588,"766f6f0d"],[138723,"6330300d"],[138723,"61c046313d424153494320544553540d"],[138724,"6180494e53455254204d4f44554c450d"],[141184,"6330300d"],[141184,"61c046313d424153494320544553540d"],[141185,"618050555420312d392043484950530d"],[143646,"6330300d"],[143646,"61c046313d424153494320544553540d"],[143646,"618050555420312d392043484950530d"],[146107,"6330300d"],[146107,"61c046313d424153494320544553540d"],[146108,"618050555420312d392043484950530d"]]'
# ------------------------------------------------------------------ fonte do LCD (colunas, bit 0 em cima)
_F='''0000000000 00005f0000 0007000700 147f147f14 242a7f2a12 2313086462 3649562050 0008070300 001c224100 0041221c00 2a1c7f1c2a 08083e0808 0080703000 0808080808 0000606000 2010080402
3e5149453e 00427f4000 7249494946 2141494d33 1814127f10 2745454539 3c4a494931 4121110907 3649494936 464949291e 0000140000 0040340000 0008142241 1414141414 0041221408 0201590906
3e415d594e 7c1211127c 7f49494936 3e41414122 7f4141413e 7f49494941 7f09090901 3e41415173 7f0808087f 00417f4100 2040413f01 7f08142241 7f40404040 7f021c027f 7f0408107f 3e4141413e
7f09090906 3e4151215e 7f09192946 2649494932 03017f0103 3f4040403f 1f2040201f 3f4038403f 6314081463 0304780403 6159494d43 007f414141 0204081020 004141417f 0402010204 4040404040
0003070800 2054547840 7f28444438 3844444428 384444287f 3854545418 00087e0902 18a4a49c78 7f08040478 00447d4000 2040403d00 7f10284400 00417f4000 7c04780478 7c08040478 3844444438
fc18242418 18242418fc 7c08040408 4854545424 04043f4424 3c4040207c 1c2040201c 3c4030403c 4428102844 4c9090907c 4464544c44 0008364100 0000770000 0041360800 08082a1c08 081c2a0808'''.split()
FONTE={32+i:bytes.fromhex(x) for i,x in enumerate(_F)}
# simbolos proprios no lugar dos graficos do aparelho
def _b(n): return bytes([(0xff<<(7-n))&0xff]*5)
SIMB={1:[_b(i) for i in range(6)]+[bytes.fromhex('04067f0604'),bytes.fromhex('1020100804')],
 2:[bytes.fromhex(x) for x in('00007f0000','0204081020','0808080808','2010080402','00007f0000','1030ff3010','04067f0604','1020100804')]}
COR=dict(fundo='#1d2229',cartao='#272e37',borda='#3a444f',texto='#e8edf2',fraco='#93a1b0',verde='#3fb950',verm='#f0524f',amar='#e3b341',azul='#4c9be8',lcd='#a9c93a',apag='#9cbb33',ponto='#1f2a0c')
ETAPAS=[(0x10,'BASIC'),(0x21,'Voltage Cycling'),(0x22,'Page Mode'),(0x23,'Voltage Bounce'),(0x24,'March'),(0x25,'Rel. Refresh'),(0x26,'Rel. Spikes'),(0x27,'Chip-Heat'),(0x28,'Final Test'),(0x30,'SINGLE BIT'),(0x40,'AUTO-LOOP')]
PULAR=[(0x0b,'BASIC'),(0x0c,'Voltage Cycling'),(0x0d,'Page Mode'),(0x0e,'Voltage Bounce'),(0x0f,'March Up/Down'),(0x10,'Relative Refresh'),(0x11,'Relative Spikes'),(0x12,'Chip-Heat'),(0x13,'Final Test')]
def app(argv=()):
    global IDIOMA
    import tkinter as tk
    from tkinter import ttk,messagebox,filedialog
    try:
        import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception: pass
    DADOS=os.path.join(PASTA,'dados')
    try: os.makedirs(DADOS,exist_ok=True); open(os.path.join(DADOS,'.t'),'w').close(); os.remove(os.path.join(DADOS,'.t'))
    except OSError: DADOS=os.path.join(os.path.expanduser('~'),'SIMCHECK Link'); os.makedirs(DADOS,exist_ok=True)
    ARQ=os.path.join(DADOS,'registro_simcheck.json'); CFG=os.path.join(DADOS,'config.json')
    def le(f,p):
        try: return json.load(open(f,encoding='utf-8'))
        except Exception: return p
    def grava(f,o):
        t=f+'.tmp'
        with open(t,'w',encoding='utf-8') as h: json.dump(o,h,ensure_ascii=False,indent=1)
        os.replace(t,f)
    cfg=dict(porta='',nome='',etiqueta='',idioma='auto'); cfg.update(le(CFG,{})); reg=le(ARQ,[])
    IDIOMA=cfg['idioma'] if cfg['idioma'] in('pt','en') else idioma_sistema(); DATA='%d/%m/%Y %H:%M' if IDIOMA=='pt' else '%Y-%m-%d %H:%M'
    R=tk.Tk(); R.novo=None; R.title('SIMCHECK Link %s - Tabajara Labs'%VERSAO); R.configure(bg=COR['fundo']); R.minsize(1120,680)
    esc=max(1.0,R.winfo_fpixels('1i')/96.0); fam='Segoe UI' if sys.platform=='win32' else 'DejaVu Sans'; mono='Consolas' if sys.platform=='win32' else 'DejaVu Sans Mono'
    F=lambda n,*e:(fam,n)+e
    st=ttk.Style(); st.theme_use('clam')
    st.configure('.',background=COR['fundo'],foreground=COR['texto'],font=F(10),bordercolor=COR['borda'],lightcolor=COR['borda'],darkcolor=COR['borda'],fieldbackground='#171b20',troughcolor=COR['fundo'],arrowcolor=COR['texto'],insertcolor=COR['texto'])
    st.configure('TNotebook',background=COR['fundo'],borderwidth=0); st.configure('TNotebook.Tab',padding=(16,7),background=COR['fundo'],foreground=COR['fraco'])
    st.map('TNotebook.Tab',expand=[('selected',(0,0,0,0))],padding=[('selected',(16,7))],background=[('selected',COR['cartao'])],foreground=[('selected',COR['texto'])])
    st.configure('C.TFrame',background=COR['cartao']); st.configure('C.TLabel',background=COR['cartao']); st.configure('CF.TLabel',background=COR['cartao'],foreground=COR['fraco'],font=F(9)); st.configure('CV.TLabel',background=COR['cartao'],font=F(12,'bold')); st.configure('F.TLabel',foreground=COR['fraco'])
    st.configure('TButton',background='#33404d',foreground=COR['texto'],padding=(12,6)); st.map('TButton',background=[('disabled','#232a32'),('active','#42525f')],foreground=[('disabled','#5f6b77')])
    st.configure('TCheckbutton',background=COR['cartao']); st.map('TCheckbutton',background=[('active',COR['cartao'])],indicatorbackground=[('selected',COR['verde']),('!selected','#171b20')],indicatorforeground=[('selected','#ffffff'),('!selected','#171b20')])
    st.configure('TScrollbar',background='#33404d',troughcolor='#171b20',bordercolor=COR['fundo'],arrowcolor=COR['fraco']); st.map('TScrollbar',background=[('disabled','#232a32'),('active','#42525f')])
    st.map('TCombobox',fieldbackground=[('readonly','#171b20')],foreground=[('readonly',COR['texto'])]); R.option_add('*TCombobox*Listbox.background','#171b20'); R.option_add('*TCombobox*Listbox.foreground',COR['texto'])
    st.configure('Treeview',background='#171b20',fieldbackground='#171b20',foreground=COR['texto'],rowheight=int(25*esc)); st.configure('Treeview.Heading',background=COR['cartao'],foreground=COR['fraco'],font=F(9,'bold')); st.map('Treeview',background=[('selected','#34506b')])
    fila=queue.Queue(); E=dict(lig=None,ativo=False,gravando=False)
    dec=Decodificador(); pend=set()
    # ---------------------------------------------------------------- barra de cima
    top=ttk.Frame(R,padding=(14,10,14,6)); top.pack(fill='x')
    ttk.Label(top,text='SIMCHECK Link',font=F(16,'bold')).pack(side='left'); ttk.Label(top,text='  Tabajara Labs',style='F.TLabel').pack(side='left',pady=(6,0))
    bdemo=ttk.Button(top,text=T('Demonstração')); bdemo.pack(side='right')
    bcon=ttk.Button(top,text=T('Conectar')); bcon.pack(side='right',padx=6)
    vporta=tk.StringVar(value=cfg['porta']); cb=ttk.Combobox(top,textvariable=vporta,width=26,state='readonly'); cb.pack(side='right'); ttk.Label(top,text=T('Porta: '),style='F.TLabel').pack(side='right')
    rod=ttk.Frame(R,padding=(14,4,14,8)); rod.pack(side='bottom',fill='x')
    bola=tk.Canvas(rod,width=14,height=14,bg=COR['fundo'],highlightthickness=0); bola.pack(side='left'); luz=bola.create_oval(2,2,12,12,fill='#55606b',outline='')
    vst=tk.StringVar(value=T('Desconectado')); ttk.Label(rod,textvariable=vst).pack(side='left',padx=8)
    LIN=(('auto',T('automático (%s)')%{'pt':'português','en':'English'}[idioma_sistema()]),('pt','Português'),('en','English'))
    cl2=ttk.Combobox(rod,values=[x[1] for x in LIN],state='readonly',width=22); cl2.set(dict(LIN).get(cfg['idioma'],LIN[0][1])); cl2.pack(side='right'); ttk.Label(rod,text=T('Idioma: '),style='F.TLabel').pack(side='right',padx=(12,0))
    def lingua(*_):
        n=LIN[cl2.current()][0]
        if n==cfg['idioma']: return
        if E['lig'] and not E.get('demo') and dec.fase: aviso(T('Há um teste em andamento. Aperte ESC e troque o idioma depois.')); cl2.set(dict(LIN)[cfg['idioma']]); return
        cfg['idioma']=n; R.novo=['--conecta'] if E['lig'] and not E.get('demo') else []; R.novo+=['--geo',R.geometry()]; sai()
    cl2.bind('<<ComboboxSelected>>',lingua)
    vav=tk.StringVar(); ttk.Label(rod,textvariable=vav,foreground=COR['amar']).pack(side='right')
    def aviso(t,ms=7000):
        vav.set(t); x=t; R.after(ms,lambda: vav.get()==x and vav.set(''))
    nb=ttk.Notebook(R); nb.pack(fill='both',expand=True,padx=12)
    def cartao(pai,titulo=None,**k):
        f=ttk.Frame(pai,style='C.TFrame',padding=12)
        if titulo: ttk.Label(f,text=titulo,style='CF.TLabel').pack(anchor='w',pady=(0,6))
        return f
    # ---------------------------------------------------------------- PAINEL
    P=ttk.Frame(nb,padding=(0,10)); nb.add(P,text=T('Painel')); P.columnconfigure(0,weight=3); P.columnconfigure(1,weight=2); P.rowconfigure(0,weight=1)
    esq=ttk.Frame(P); esq.grid(row=0,column=0,sticky='nsew',padx=(0,10)); dr=ttk.Frame(P); dr.grid(row=0,column=1,sticky='nsew')
    px=max(4,int(round(6*esc))); LW=16*6*px+px*5; LH=px*24
    cl=cartao(esq); cl.pack(fill='x')
    lc=tk.Canvas(cl,width=LW,height=LH,bg=COR['lcd'],highlightthickness=max(4,px),highlightbackground='#0d1013'); lc.pack()
    dots=[]; atual=[None]*32
    for i in range(32):
        x0=px*3+(i%16)*6*px; y0=px*3+(i//16)*10*px; dots.append([[lc.create_rectangle(x0+c*px,y0+l*px,x0+c*px+px-1,y0+l*px+px-1,fill=COR['apag'],outline='') for l in range(8)] for c in range(5)])
    def pinta():
        for i in range(32):
            c=dec.lcd[i]; k=(c,dec.cgram if c<8 else 0)
            if atual[i]==k: continue
            v=atual[i]; atual[i]=k; g=lambda q: bytes(5) if q is None else (SIMB[q[1]][q[0]] if q[0]<8 else FONTE.get(q[0],bytes([0x7f]*5)))
            a,b=g(v),g(k)
            for col in range(5):
                d=a[col]^b[col]
                for l in range(8):
                    if d>>l&1: lc.itemconfig(dots[i][col][l],fill=COR['ponto'] if b[col]>>l&1 else COR['apag'])
    bts=ttk.Frame(cl,style='C.TFrame'); bts.pack(fill='x',pady=(12,0)); rot={}
    def tecla(n):
        if E['lig']: E['lig'].tecla(n)
        else: aviso(T('Conecte primeiro, ou veja a demonstração.'))
    for j,(n,t) in enumerate(((0,'ESC'),(1,'F1'),(2,'F2'),(3,'F3'))):
        bts.columnconfigure(j,weight=1,uniform='b'); f=tk.Frame(bts,bg='#33404d',cursor='hand2',highlightthickness=1,highlightbackground=COR['borda']); f.grid(row=0,column=j,sticky='nsew',padx=4)
        a=tk.Label(f,text=t,bg='#33404d',fg=COR['texto'],font=F(14,'bold')); a.pack(pady=(8,0)); b=tk.Label(f,text=' ',bg='#33404d',fg=COR['amar'],font=F(9)); b.pack(pady=(0,8)); rot[n]=b
        for w in(f,a,b):
            w.bind('<Button-1>',lambda e,n=n,f=f,a=a,b=b:([x.configure(bg='#4b6072') for x in(f,a,b)],tecla(n))); w.bind('<ButtonRelease-1>',lambda e,f=f,a=a,b=b:[x.configure(bg='#33404d') for x in(f,a,b)])
    def rotulos():
        t=''.join(dec.tela()); L={0:T('volta ao início')}; l1,l2=dec.tela()
        for lin in(l1,l2):
            for m in re.finditer(r'(ESC|F[123])=(.*?)(?=\s+(?:ESC|F[123])=|\s*$)',lin): L[{'E':0}.get(m[1][0],int(m[1][1]) if m[1][0]=='F' else 0)]=m[2].strip()
        if dec.fase==0 and 'F1=BASIC' in t: L.setdefault(2,'setup'); L.setdefault(3,'demo')
        for n in rot: rot[n].configure(text=L.get(n,' ') or ' ')
    cm=cartao(esq,T('CHIPS / BITS')); cm.pack(fill='both',expand=True,pady=(10,0))
    mp=tk.Canvas(cm,bg=COR['cartao'],highlightthickness=0,height=int(120*esc)); mp.pack(fill='both',expand=True)
    def mapa(*_):
        mp.delete('all'); W=max(mp.winfo_width(),300); H=max(mp.winfo_height(),90); n=max(9,max(dec.bits,default=0)+1); w=W/n; pisca=int(time.time()*3)%2
        for i in range(n):
            v=dec.bits.get(i); c={'ok':COR['verde'],'F':COR['verm'],'?':COR['amar'] if pisca else '#8a6d24','.':'#4f6f8c'}.get(v,'#39434e'); x=i*w+5; X=(i+1)*w-5; h=min(H-34,190*esc)
            mp.create_rectangle(x,8,X,8+h,fill='#171b20',outline=c,width=2); mp.create_arc((x+X)/2-8,0,(x+X)/2+8,16,start=180,extent=180,fill=COR['cartao'],outline=c,width=2)
            mp.create_text((x+X)/2,8+h*.36,text={'ok':'✓','F':'F','?':'?','.':'•'}.get(v,''),fill=c,font=F(18,'bold')); mp.create_text((x+X)/2,8+h*.72,text=dec.chipvel.get(i,''),fill=COR['texto'],font=F(8))
            mp.create_text((x+X)/2,8+h+14,text=str(i+1) if i<8 else '9 (P)',fill=COR['fraco'],font=F(9))
    mp.bind('<Configure>',mapa)
    res=tk.Label(dr,text=T('Aguardando'),bg='#39434e',fg='white',font=F(17,'bold'),pady=12); res.pack(fill='x'); det=tk.Label(dr,text='',bg=COR['fundo'],fg=COR['fraco'],font=F(9),wraplength=int(360*esc),justify='left'); det.pack(anchor='w',pady=(4,6))
    def mostra(r=None,parcial=False):
        if r is None: res.configure(text=T('Aguardando'),bg='#39434e'); det.configure(text=''); return
        x=resultado(r); cor={'OK':COR['verde'],'DEFEITO':COR['verm']}.get(x,'#39434e')
        t={'OK':T('PASSOU'),'DEFEITO':T('DEFEITO')}.get(x,T('TESTANDO...') if parcial else T('INTERROMPIDO'))
        if x=='OK' and parcial: t=T('BASIC OK, continua...') if r['ext']!='OK' else T('PASSOU')
        if x=='DEFEITO' and r['falhas']: t=T('DEFEITO: ')+(T('chip ') if len(r['falhas'])==1 else T('chips '))+', '.join(map(str,sorted(r['falhas'])))
        res.configure(text=t,bg=cor if not(parcial and x=='INTERROMPIDO') else COR['azul']); det.configure(text=defeito(r))
    cd=cartao(dr); cd.pack(fill='x'); val={}
    for i,(k,t) in enumerate((('fase',T('Fase')),('tipo',T('Módulo')),('tam',T('Tamanho')),('vel',T('Velocidade')),('volts',T('Tensão de teste')),('tempo',T('Tempo')),('rr','Rel. Refresh'),('rs','Rel. Spikes'),('loop',T('Voltas do loop')),('soft',T('Soft errors')))):
        cd.columnconfigure(i%2,weight=1,uniform='v'); f=ttk.Frame(cd,style='C.TFrame'); f.grid(row=i//2,column=i%2,sticky='w',pady=3); ttk.Label(f,text=t,style='CF.TLabel').pack(anchor='w'); val[k]=tk.StringVar(value='-'); ttk.Label(f,textvariable=val[k],style='CV.TLabel').pack(anchor='w')
    ce=cartao(dr,T('ETAPAS')); ce.pack(fill='both',expand=True,pady=(10,0)); etl={}; gr=ttk.Frame(ce,style='C.TFrame'); gr.pack(fill='both',expand=True)
    for i,(c,t) in enumerate(ETAPAS): gr.columnconfigure(i%2,weight=1,uniform='e'); l=ttk.Label(gr,text='○  '+t,style='C.TLabel',foreground=COR['fraco']); l.grid(row=i//2,column=i%2,sticky='w',pady=2); etl[c]=(l,t)
    feitas=set()
    def etapas():
        for c,(l,t) in etl.items():
            f=0x10 if dec.fase==0x1f else dec.fase
            if c in feitas: l.configure(text='✓  '+t,foreground=COR['verde'])
            elif c==f: l.configure(text='▶  '+t,foreground=COR['amar'])
            else: l.configure(text='○  '+t,foreground=COR['fraco'])
    def numeros():
        u=lambda k,v: val[k].get()!=v and val[k].set(v)
        u('fase',T(FASES.get(dec.fase,'-' if dec.fase is None else hex(dec.fase)))); u('tipo',T(TIPOS.get(dec.tipo,'-')) if dec.fase else val['tipo'].get()); u('tam',dec.tam or '-'); u('vel',dec.vel or '-'); u('volts',('%.1f V'%dec.volts).replace('.',',' if IDIOMA=='pt' else '.') if dec.volts else T('desligada')); u('tempo',dec.tempo or '-'); u('rr',dec.rr or '-'); u('rs',dec.rs or '-'); u('loop',dec.loop if dec.fase==0x40 else (dec.loop and val['loop'].get()) or '-'); u('soft',str(dec.soft))
    # ---------------------------------------------------------------- REGISTRO
    G=ttk.Frame(nb,padding=(0,10)); nb.add(G,text=T('Registro')); b=ttk.Frame(G); b.pack(fill='x',pady=(0,8))
    ttk.Label(b,text=T('Etiqueta do próximo teste:')).pack(side='left'); vet=tk.StringVar(value=cfg['etiqueta']); ttk.Entry(b,textvariable=vet,width=16).pack(side='left',padx=6); ttk.Label(b,text=T('(se terminar em número, ele avança sozinho)'),style='F.TLabel').pack(side='left')
    vnome=tk.StringVar(value=cfg['nome']); ttk.Entry(b,textvariable=vnome,width=24).pack(side='right'); ttk.Label(b,text=T('Nome no relatório: ')).pack(side='right')
    cols=(('n',T('Nº'),45),('inicio',T('Início'),165),('etiqueta',T('Etiqueta'),110),('tam',T('Tamanho'),80),('vel',T('Veloc.'),70),('resultado',T('Resultado'),110),('defeito',T('Detalhe'),260),('tempo',T('Tempo'),80),('obs',T('Comentário'),200))
    bx=ttk.Frame(G); bx.pack(side='bottom',fill='x',pady=(8,0)); q=ttk.Frame(G); q.pack(fill='both',expand=True); tv=ttk.Treeview(q,columns=[c[0] for c in cols],show='headings'); sb=ttk.Scrollbar(q,command=tv.yview); tv.configure(yscrollcommand=sb.set); sb.pack(side='right',fill='y'); tv.pack(fill='both',expand=True)
    for c,t,w in cols: tv.heading(c,text=t,anchor='w'); tv.column(c,width=int(w*esc),anchor='w',stretch=c in('defeito','obs'))
    tv.tag_configure('DEFEITO',foreground='#ff8a87'); tv.tag_configure('OK',foreground='#7ee08a'); tv.tag_configure('INTERROMPIDO',foreground=COR['fraco'])
    def resumo(r):
        x=defeito(r)
        if x: return x
        p=[]
        if r.get('ext')=='OK': p.append('EXTENSIVE OK')
        elif parou(r): p.append(T('BASIC OK, EXTENSIVE interrompido'))
        if r.get('rr') or r.get('rs'): p.append('Refresh %s / Spikes %s'%(r.get('rr') or '-',r.get('rs') or '-'))
        if r.get('chips'): p.append('chips: '+' '.join('%s=%s'%(k,v[0].replace('nS','')) for k,v in sorted(r['chips'].items(),key=lambda z:int(z[0]))))
        if r.get('loops'): p.append(T('%s voltas')%r['loops'])
        return ' · '.join(p)
    def lista():
        tv.delete(*tv.get_children())
        for i,r in enumerate(reg): tv.insert('',0,iid=str(i),values=(i+1,r['inicio'],r.get('etiqueta',''),r.get('tam',''),r.get('vel',''),T(r['resultado']),resumo(r),r.get('tempo',''),r.get('obs','')),tags=(r['resultado'],))
    def salva():
        try: grava(ARQ,reg)
        except OSError as e: aviso(T('Não consegui gravar o registro: %s')%e,15000)
    def pronto(r):
        r['etiqueta']=vet.get().strip(); r['obs']=''; m=re.search(r'(\d+)$',r['etiqueta'])
        if m: vet.set(r['etiqueta'][:m.start()]+str(int(m[1])+1).zfill(len(m[1])))
        if E.get('demo'): r['obs']=T('demonstração'); mostra(r); return
        reg.append(r); salva(); lista(); mostra(r)
    ens=Ensaio(dec,pronto)
    def edita(*_):
        s=tv.selection()
        if not s: return
        r=reg[int(s[0])]; d=tk.Toplevel(R,bg=COR['fundo'],padx=16,pady=14); d.title(T('Teste nº %d')%(int(s[0])+1)); d.transient(R); va=tk.StringVar(value=r.get('etiqueta','')); vb=tk.StringVar(value=r.get('obs',''))
        for i,(t,v) in enumerate(((T('Etiqueta'),va),(T('Comentário'),vb))): ttk.Label(d,text=t).grid(row=i,column=0,sticky='w',pady=4); e=ttk.Entry(d,textvariable=v,width=46); e.grid(row=i,column=1,padx=8); i or e.focus_set()
        def ok(*_): r['etiqueta']=va.get().strip(); r['obs']=vb.get().strip(); salva(); lista(); d.destroy()
        ttk.Button(d,text=T('Salvar'),command=ok).grid(row=2,column=1,sticky='e',pady=(10,0)); d.bind('<Return>',ok); d.bind('<Escape>',lambda e:d.destroy())
    tv.bind('<Double-1>',edita)
    def escolhidos(): s=sorted(map(int,tv.selection())); return [(i,reg[i]) for i in(s or range(len(reg)))]
    def expcsv():
        f=filedialog.asksaveasfilename(defaultextension='.csv',initialfile='registro_simcheck.csv' if IDIOMA=='pt' else 'simcheck_log.csv',filetypes=[(T('Planilha CSV'),'*.csv')])
        if not f: return
        with open(f,'w',newline='',encoding='utf-8-sig') as h:
            w=csv.writer(h,delimiter=';' if IDIOMA=='pt' else ','); w.writerow([T('Nº'),T('Início'),T('Etiqueta'),T('Módulo'),T('Tamanho'),T('Velocidade'),T('Resultado'),T('Defeito'),T('Etapas'),'Rel. Refresh','Rel. Spikes',T('Voltas'),T('Soft errors'),T('Tempo')]+['Chip %d'%i for i in range(1,10)]+[T('Comentário')])
            for i,r in escolhidos(): w.writerow([i+1,r['inicio'],r.get('etiqueta',''),T(r.get('tipo','')),r.get('tam',''),r.get('vel',''),T(r['resultado']),defeito(r),', '.join(r.get('fases',[])),r.get('rr',''),r.get('rs',''),r.get('loops',''),r.get('soft',''),r.get('tempo','')]+[' '.join(r.get('chips',{}).get(str(k),['',''])).strip() for k in range(1,10)]+[r.get('obs','')])
        aviso(T('Planilha gravada.'))
    def relatorio():
        L=escolhidos()
        if not L: aviso(T('Não há testes no registro.')); return
        h=html.escape; o=['<!doctype html><meta charset="utf-8"><title>'+T('Relatório SIMCHECK')+'</title><style>body{font:14px Segoe UI,Arial,sans-serif;margin:28px;color:#1b1f24}h1{font-size:22px;margin:0}p{color:#57606a}article{border:1px solid #d0d7de;border-left:8px solid #8c959f;border-radius:6px;padding:12px 16px;margin:14px 0;break-inside:avoid}.OK{border-left-color:#1a7f37}.DEFEITO{border-left-color:#cf222e}h2{font-size:16px;margin:0 0 6px}td{padding:2px 14px 2px 0}td:first-child{color:#57606a}.c td,.c th{border:1px solid #d0d7de;padding:3px 9px;color:#1b1f24;text-align:center}table.c{border-collapse:collapse;margin-top:8px}</style>','<h1>%s</h1><p>%s%s · SIMCHECK Link %s, Tabajara Labs</p>'%(T('Relatório de teste de memória'),h(vnome.get()+' · ') if vnome.get().strip() else '',datetime.datetime.now().strftime(DATA),VERSAO)]
        for i,r in L:
            o.append('<article class="%s"><h2>%s %d %s: %s</h2><table>'%(r['resultado'],T('Nº'),i+1,h(r.get('etiqueta','')),{'OK':T('PASSOU')}.get(r['resultado'],T(r['resultado']))))
            for t,v in((T('Início'),r['inicio']),(T('Módulo'),T(r.get('tipo',''))),(T('Tamanho'),r.get('tam','')),(T('Velocidade'),r.get('vel','')),(T('Defeito'),defeito(r)),(T('Atenção'),T('o EXTENSIVE foi interrompido antes do fim') if parou(r) else ''),(T('Etapas concluídas'),', '.join((['BASIC'] if r.get('basic')=='OK' else [])+r.get('fases',[]))),('Relative Refresh / Spikes','%s / %s'%(r.get('rr') or '-',r.get('rs') or '-')),(T('Voltas do AUTO-LOOP'),r.get('loops','')),(T('Tempo de teste'),r.get('tempo','')),(T('Comentário'),r.get('obs',''))):
                if v: o.append('<tr><td>%s</td><td>%s</td></tr>'%(t,h(str(v))))
            o.append('</table>'); c=r.get('chips') or {}
            if c: k=sorted(c,key=int); o.append('<table class="c"><tr><th>Chip</th>%s</tr><tr><th>%s</th>%s</tr><tr><th>%s</th>%s</tr></table>'%(''.join('<th>%s</th>'%x for x in k),T('Veloc.'),''.join('<td>%s</td>'%h(c[x][0]) for x in k),T('Resultado'),''.join('<td>%s</td>'%h(c[x][1]) for x in k)))
            o.append('</article>')
        f=os.path.join(DADOS,'relatorio.html'); open(f,'w',encoding='utf-8').write('\n'.join(o)); webbrowser.open('file:///'+f.replace('\\','/')); aviso(T('Relatório aberto no navegador: Ctrl+P imprime ou salva em PDF.'),10000)
    def apaga():
        s=sorted(map(int,tv.selection()),reverse=True)
        if s and messagebox.askyesno(T('Apagar'),T('Apagar %d teste(s) do registro? Não dá para desfazer.')%len(s)):
            for i in s: del reg[i]
            salva(); lista()
    for t,c in((T('Editar...'),edita),(T('Relatório para imprimir'),relatorio),(T('Exportar planilha (CSV)...'),expcsv),(T('Apagar'),apaga)): ttk.Button(bx,text=t,command=c).pack(side='left',padx=(0,6))
    ttk.Label(bx,text=T('Sem nada selecionado, relatório e planilha levam tudo.'),style='F.TLabel').pack(side='left',padx=8)
    # ---------------------------------------------------------------- SETUP
    S=ttk.Frame(nb,padding=(0,10)); nb.add(S,text=T('Setup')); su=dict(d=None); c1=cartao(S,T('ETAPAS PULADAS NO TESTE')); c1.pack(side='left',fill='y',padx=(0,10)); vp={}
    for i,t in PULAR: vp[i]=tk.IntVar(); ttk.Checkbutton(c1,text=T('Pular ')+t,variable=vp[i]).pack(anchor='w',pady=2)
    vcurto=tk.IntVar(); ttk.Checkbutton(c1,text=T('BASIC curto (teste parcial)'),variable=vcurto).pack(anchor='w',pady=(10,2))
    c2=cartao(S,T('SETUP DO APARELHO')); c2.pack(side='left',fill='both',expand=True); vinfo=tk.StringVar(value=T('Ainda não lido. Com o SIMCHECK em espera (standby), clique em "Ler do aparelho".')); ttk.Label(c2,textvariable=vinfo,style='C.TLabel',justify='left',wraplength=int(520*esc)).pack(anchor='w'); vhex=tk.StringVar(); tk.Label(c2,textvariable=vhex,bg=COR['cartao'],fg=COR['fraco'],font=(mono,10),justify='left').pack(anchor='w',pady=10)
    def mset(d,orig):
        su['d']=bytearray(d); 
        for i in vp: vp[i].set(1 if d[i] else 0)
        vcurto.set(1 if d[0x0a] else 0); a=[orig,'']
        a.append(T('Tamanho: ')+(T('automático') if d[0]==0x61 else T('forçado (código %02Xh, %d bits)')%(d[0],d[1]))); a.append(T('Velocidade: ')+(T('automática') if d[2]==0x61 else T('%s (índice %02Xh)')%(T('limite') if d[8] else T('forçada'),d[2])))
        x=[t for i,t in((3,'x9/PS2'),(4,'PS/2'),(7,'AST'),(0x14,'40-BIT PORT')) if d[i]]; a.append(T('Opções de módulo ligadas: ')+(', '.join(x) or T('nenhuma'))); vinfo.set('\n'.join(a)); vhex.set('700h: '+bytes(d[:11]).hex(' ')+'\n70Bh: '+bytes(d[11:22]).hex(' '))
    def pega():
        d=bytearray(su['d'])
        for i in vp: d[i]=1 if vp[i].get() else 0
        d[0x0a]=1 if vcurto.get() else 0; return bytes(d)
    def precisa():
        if not E['lig']: aviso(T('Conecte primeiro.')); return True
        if dec.fase: aviso(T('O SIMCHECK está no meio de um teste. Aperte ESC antes.')); return True
    def ler():
        if precisa(): return
        vinfo.set(T('Lendo...')); E['lig'].le_setup(T('Lido do aparelho em ')+time.strftime(DATA))
    def gravar():
        if su['d'] is None: aviso(T('Leia o setup ou abra um arquivo primeiro.')); return
        if precisa(): return
        if messagebox.askyesno(T('Gravar no aparelho'),T('Gravar este setup na memória permanente do SIMCHECK?\n\nO setup atual será trocado. Se ainda não tem cópia dele, cancele, leia e salve em arquivo primeiro.')): vinfo.set(T('Gravando e conferindo...')); E['lig'].grava_setup(pega(),T('Gravado e conferido em ')+time.strftime(DATA))
    def ssalva():
        if su['d'] is None: aviso(T('Leia o setup primeiro.')); return
        f=filedialog.asksaveasfilename(defaultextension='.scs',initialfile='setup_simcheck_%s.scs'%time.strftime('%Y%m%d'),filetypes=[(T('Setup do SIMCHECK'),'*.scs')])
        if f: json.dump(dict(tipo='setup SIMCHECK 2.54',data=time.strftime('%Y-%m-%d %H:%M'),dados=pega().hex()),open(f,'w')); aviso(T('Setup salvo.'))
    def sabre():
        f=filedialog.askopenfilename(filetypes=[(T('Setup do SIMCHECK'),'*.scs *.bin')])
        if not f: return
        try:
            d=open(f,'rb').read(); d=bytes.fromhex(json.loads(d)['dados']) if d[:1]==b'{' else d
            if len(d) not in(21,22): raise ValueError
        except Exception: messagebox.showerror(T('Setup'),T('Este arquivo não é um setup do SIMCHECK.')); return
        mset(d.ljust(22,b'\0'),T('Aberto de ')+os.path.basename(f)+T(' (ainda não gravado no aparelho)'))
    bs=ttk.Frame(c2,style='C.TFrame'); bs.pack(anchor='w',pady=8)
    for i,(t,c) in enumerate(((T('Ler do aparelho'),ler),(T('Gravar no aparelho...'),gravar),(T('Salvar em arquivo...'),ssalva),(T('Abrir arquivo...'),sabre),(T('Carregar o padrão'),lambda: mset(PADRAO,T('Padrão: tudo automático, nenhuma etapa pulada (ainda não gravado no aparelho)'))))): ttk.Button(bs,text=t,command=c).grid(row=i//3,column=i%3,sticky='ew',padx=(0,6),pady=3)
    ttk.Label(c2,text=T('Os limites de soft errors, refresh e spikes não passam pela serial: eles só se ajustam no aparelho (F2, TEST SETUP, LIMITS).'),style='CF.TLabel',wraplength=int(520*esc),justify='left').pack(anchor='w',pady=(12,0))
    # ---------------------------------------------------------------- SERIAL
    D=ttk.Frame(nb,padding=(0,10)); nb.add(D,text=T('Serial')); bd=ttk.Frame(D); bd.pack(fill='x',pady=(0,8)); vt=tk.IntVar(value=1); ttk.Checkbutton(bd,text=T('Esconder o relógio'),variable=vt).pack(side='left')
    tx=tk.Text(D,bg='#171b20',fg=COR['texto'],font=(mono,10),wrap='none',relief='flat',state='disabled'); s2=ttk.Scrollbar(D,command=tx.yview); tx.configure(yscrollcommand=s2.set); s2.pack(side='right',fill='y'); tx.pack(fill='both',expand=True); tx.tag_configure('tx',foreground=COR['amar']); mbuf=bytearray()
    def loga(s,b,tag=''):
        tx.configure(state='normal'); tx.insert('end','%s %s %-40s %s\n'%(time.strftime('%H:%M:%S'),s,''.join(chr(c) if 32<=c<127 else '·' for c in b),b.hex(' ')),tag)
        if int(tx.index('end-1c').split('.')[0])>3000: tx.delete('1.0','500.0')
        tx.see('end'); tx.configure(state='disabled')
    def logrx(b):
        mbuf.extend(b)
        while 13 in mbuf:
            i=mbuf.index(13); m=bytes(mbuf[:i]); del mbuf[:i+1]
            if m and not(vt.get() and m[:1]==b't'): loga('<',m)
    def gravacao():
        L=E['lig']
        if not L: aviso(T('Conecte primeiro.')); return
        if L.grav is None: L.grav=[]; bg.configure(text=T('Parar e salvar gravação...')); return
        g=L.grav; L.grav=None; bg.configure(text=T('Gravar sessão'))
        f=filedialog.asksaveasfilename(defaultextension='.scg',filetypes=[(T('Gravação do SIMCHECK'),'*.scg')])
        if f: json.dump(g,open(f,'w'),separators=(',',':'))
    bg=ttk.Button(bd,text=T('Gravar sessão'),command=gravacao); bg.pack(side='right')
    def abre_grav():
        f=filedialog.askopenfilename(filetypes=[(T('Gravação do SIMCHECK'),'*.scg')])
        if f:
            try: demo(json.load(open(f)))
            except Exception as e: messagebox.showerror(T('Gravação'),str(e))
    ttk.Button(bd,text=T('Tocar gravação...'),command=abre_grav).pack(side='right',padx=6)
    # ---------------------------------------------------------------- ligacao
    def evento(n,*a):
        if n=='fase':
            if a[0] in(0x10,0x1f): feitas.clear(); val['tipo'].set('-'); mostra(None)
            elif a[0]==0 and a[1] is None: pass
            pend.add('etapas')
        elif n=='fim_fase': feitas.add(0x10 if a[0]==0x1f else a[0]); pend.add('etapas')
        elif n=='refresh': feitas.add(0x25)
        ens.evento(n,*a)
        if n in('fase','erro','texto') and ens.r is not None: mostra(ens.r,True)
        pend.add(n)
    dec.ev=evento
    def portas(*_):
        try: import serial.tools.list_ports as lp; L=['%s - %s'%(p.device,re.sub(r'\s*\(COM\d+\)','',p.description or '')) for p in sorted(lp.comports(),key=lambda p:(len(p.device),p.device))]
        except ImportError: L=[]; aviso(T('Falta o pyserial: rode  py -3 -m pip install pyserial'),60000)
        for x in argv:
            if x.startswith('/dev'): L.append(x)
        cb['values']=L; d=vporta.get().split(' - ')[0]; ach=[x for x in L if x.split(' - ')[0]==d]; vporta.set(ach[0] if ach else (L[0] if len(L)==1 else ''))
    cb.configure(postcommand=portas)
    def desliga(t=T('Desconectado')):
        if E['lig']: E['lig'].fecha()
        E['lig']=None; E['demo']=False; bcon.configure(text=T('Conectar')); bdemo.configure(text=T('Demonstração')); cb.configure(state='readonly'); vst.set(t); bola.itemconfig(luz,fill='#55606b'); bg.configure(text=T('Gravar sessão'))
    def conecta():
        if E['lig']: desliga(); return
        p=vporta.get().split(' - ')[0]
        if not p: aviso(T('Escolha a porta serial.')); return
        try: import serial; s=serial.Serial(p,9600,timeout=.02,write_timeout=2)
        except ImportError: messagebox.showerror(T('Falta o pyserial'),T('Abra o Prompt de Comando e rode:\n\npy -3 -m pip install pyserial')); return
        except Exception as e: messagebox.showerror(T('Porta ')+p,T('Não consegui abrir a porta.\nFeche a ponte ou outro programa que a esteja usando.\n\n')+str(e)); return
        limpa(); E['lig']=Ligacao(s,fila.put); E['demo']=False; cfg['porta']=p; bcon.configure(text=T('Desconectar')); cb.configure(state='disabled'); vst.set(T('%s aberta, esperando o SIMCHECK...')%p)
    def limpa():
        while not fila.empty(): fila.get()
        dec.zera(); dec.buf.clear(); mbuf.clear(); ens.r=None; feitas.clear(); mostra(None); pend.update(('tela','etapas','bits'))
    def demo(d=None):
        if E['lig'] and E.get('demo'): desliga(); return
        if E['lig']: desliga()
        limpa(); E['demo']=True; E['lig']=Replay(d or json.loads(DEMO),fila.put,float(os.environ.get('SIMLINK_VEL','1'))); bdemo.configure(text=T('Parar')); vst.set(T('Demonstração: gravação de um teste real com 8 chips 4164'))
    bcon.configure(command=conecta); bdemo.configure(command=demo)
    def ciclo():
        n=0
        while n<400:
            try: m=fila.get_nowait()
            except queue.Empty: break
            n+=1; k=m[0]
            if k=='rx': logrx(m[1]); dec.alimenta(m[1])
            elif k=='cru': loga('<',m[1])
            elif k=='tx': loga('>',m[1],'tx')
            elif k=='aviso': aviso(m[1])
            elif k=='caiu': desliga(T('A porta caiu: ')+m[1])
            elif k=='fim_replay': desliga(T('Fim da demonstração'))
            elif k=='setup': mset(m[1],m[2])
            elif k=='setup_erro': vinfo.set(T('Não deu certo: ')+m[1])
        if pend:
            if pend&{'etapas'}: etapas()
            if pend&{'bits','velocidade','fase','erro'}: mapa()
            numeros(); pinta(); rotulos(); pend.clear()
        elif '?' in dec.bits.values() and E['lig']: mapa()
        L=E['lig']
        if L and not E.get('demo'):
            s=time.time()-L.ult if L.ult else 99
            if L.ult and s<4: bola.itemconfig(luz,fill=COR['verde']); vst.set(T('SIMCHECK conectado em %s')%cfg['porta'])
            elif L.ult: bola.itemconfig(luz,fill=COR['amar']); vst.set(T('Sem sinal há %d s (em algumas etapas do teste isso é normal)')%s)
            elif time.time()-L.t0>6: bola.itemconfig(luz,fill=COR['verm']); vst.set(T('Porta aberta, mas nada do SIMCHECK. O módulo serial precisa estar encaixado antes de ligar o aparelho.'))
        elif L: bola.itemconfig(luz,fill=COR['azul'])
        E['aft']=R.after(40,ciclo)
    def teclado(e):
        if isinstance(e.widget,(tk.Entry,ttk.Entry)) or e.widget.winfo_toplevel() is not R: return
        n={'Escape':0,'F1':1,'F2':2,'F3':3}.get(e.keysym)
        if n is not None and nb.index('current')==0: tecla(n); return 'break'
    for k in('<Escape>','<F1>','<F2>','<F3>'): R.bind(k,teclado)
    def sai():
        ens.fecha(); cfg.update(nome=vnome.get(),etiqueta=vet.get())
        try: grava(CFG,cfg)
        except OSError: pass
        desliga(); R.after_cancel(E['aft']); R.destroy()
    R.protocol('WM_DELETE_WINDOW',sai); portas(); lista(); etapas(); pinta(); E['aft']=R.after(40,ciclo)
    if '--geo' in argv: R.geometry(argv[list(argv).index('--geo')+1])
    if '--demo' in argv: R.after(300,demo)
    if '--conecta' in argv: R.after(300,conecta)
    R._t=dict(E=E,dec=dec,nb=nb,reg=reg,tecla=tecla,ler=ler,su=su,mset=mset,vinfo=vinfo,res=res,det=det,pega=pega,sai=sai,pronto=pronto,lista=lista,relatorio=relatorio,cfg=cfg,cl2=cl2,lingua=lingua,expcsv=expcsv)
    return R
if __name__=='__main__':
    a=sys.argv[1:]
    while a is not None: j=app(a); j.mainloop(); a=j.novo
