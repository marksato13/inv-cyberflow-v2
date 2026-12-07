"""Cadena operativa con relojes, sockets y procesos dobles; ninguna red."""
import json,sys,tempfile,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'operacion'))
import calendario_acotado as cal
import comprobacion_acotada as ar
import control_temporal_c10 as ct
import sonda_absoluta as sa
import sondar_ntp_kernel as kernel
import cierre_acotada as cierre
import observacion_intervalos as obs
from test_diagnostico_integrado import consulta
from test_observacion_intervalos import fila
from test_ntp_dos_vip import corte
import test_contraste_dns as paquete

def plan():
    return dict(tipo=cal.TIPO,regla=cal.REGLA,maximo_s=240,captura_s=[8,200],ntp_s=list(cal.NTP),dns_s=list(cal.DNS),fin_tanda_s=168,cierre_s=210,tardanza_max_s=.05,reintentos=0,perfiles=False,continuar_hora=False,t0=1000,ejecucion='SOLO-OFFLINE',trabajadores={r:{} for r in ('vigilante-sensor','vigilante-dc1','vigilante-vips','ntp_sensor','ntp_dc1','dns')})

def fixture_cierre(base,p,desfase=.001,primera=48):
    from anclas_dns_acotada import utc
    txs=[];sensor=[];dc=[]
    with patch.object(paquete,'CLIENTE','10.10.20.20'):
        for i,offset in enumerate(range(primera,primera+128,4)):
            t=1000+offset
            txs.append(dict(transaccion_id=f'SOLO-OFFLINE-ANCLA-{i:03}',ejecucion_id=p['ejecucion'],perfil='ANCLA_DIAGNOSTICA',clase='ok',accion='dns',protocolo='dns',origen_ip='10.10.20.20',origen_puerto=40000,destino_ip='10.10.10.20',destino_puerto=53,dns_id=44000+i,dns_nombre=paquete.NOMBRE,dns_rcode=0,dns_respuestas=[paquete.IP_A],dns_ttl=60,inicio_utc=utc(t-desfase),fin_utc=utc(t+.003),timeout=False))
            for response,dt in [(False,0),(True,.002)]:
                dc.append((t+dt+.0005,paquete.trama(response,ident=44000+i)))
                sensor.append((t+dt,paquete.trama(response,vlan=10 if response else 20,ident=44000+i)))
                sensor.append((t+dt+.0001,paquete.trama(response,vlan=20 if response else 10,ttl=63,ident=44000+i)))
    paquete.pcap(base/'captura_sensor.pcap',sensor);paquete.pcap(base/'captura_dc1.pcap',dc)
    from integridad_captura import inspeccionar
    for role in ('sensor','dc1'):
        ar.guardar(base/(f'captura_{role}-manifiesto.json'),dict(ok=True,inicio=1008,fin=1200,parcial=False,terminado=True,descartados_kernel=0,pcap_inspeccion=inspeccionar(base/('captura_'+role+'.pcap'))))
    (base/'anclas.jsonl').write_text(''.join(json.dumps(t)+'\n' for t in txs))
    clocks={r:dict(rc=0,stdout='NTPSynchronized=yes\n') for r in ('sensor1','dc1','clientes','srvdmz')}
    ar.guardar(base/'precondiciones.json',dict(relojes_inicio=clocks));ar.guardar(base/'relojes-fin.json',clocks)

class Acotada(unittest.TestCase):
    def tmp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);return Path(t.name)
    def test_contrato_y_cobertura_no_se_amplian(self):
        p=plan();self.assertEqual(cal.validar(p),p)
        for k,v in [('maximo_s',241),('fin_tanda_s',169),('t0',float('nan')),('dns_s',[60]*32)]:
            with self.subTest(k=k),self.assertRaises(ValueError):cal.validar({**p,k:v})
    def test_descartes_captura_no_aceptan_diez_como_cero(self):
        from trabajador_acotada import captura_valida
        self.assertTrue(captura_valida(124,'12 packets captured\n0 packets dropped by kernel\n',True))
        for text in ('10 packets dropped by kernel','100 packets dropped by kernel','sin contador'):
            self.assertFalse(captura_valida(124,text,True))
        self.assertFalse(captura_valida(1,'0 packets dropped by kernel',True))
    def test_calendario_no_acumula_duracion(self):
        t=[1000.];r=cal.Reloj(lambda:t[0],lambda:t[0],lambda dt:t.__setitem__(0,t[0]+dt))
        for offset in cal.NTP:
            r.esperar(1000+offset,1168);self.assertAlmostEqual(t[0],1000+offset);t[0]+=.8
        with self.assertRaises(TimeoutError):r.esperar(1100,1168)
    def test_salto_calendario_rechazado(self):
        w=[0.];m=[0.];r=cal.Reloj(lambda:w[0],lambda:m[0],lambda dt:None)
        w[0]=1
        with self.assertRaises(RuntimeError):r.esperar(2,5)
    def test_falta_condicion_no_abre_intento(self):
        b=self.tmp();ar.guardar(b/'plan.json',plan())
        with self.assertRaises(OSError):ar.ejecutar(b)
        self.assertFalse((b/'intento.lock').exists())
    def test_precondiciones_con_hashes_caducidad_y_cada_requisito(self):
        b=self.tmp();p=plan();ar.guardar(b/'plan.json',p);checks={}
        for name in ar.REQUISITOS:
            f=b/(name+'.json');f.write_text('{}');checks[name]=dict(ok=True,archivo=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        value=dict(epoch=990,plan_sha256=hashlib.sha256((b/'plan.json').read_bytes()).hexdigest(),comprobaciones=checks)
        ar.guardar(b/'precondiciones.json',value);ar.precondiciones(p,b,994)
        for name in ar.REQUISITOS:
            with self.subTest(name=name):
                checks[name]['ok']=False;(b/'precondiciones.json').write_text(json.dumps(value))
                with self.assertRaises(ValueError):ar.precondiciones(p,b,994)
                checks[name]['ok']=True
        value['epoch']=800;(b/'precondiciones.json').write_text(json.dumps(value))
        with self.assertRaises(ValueError):ar.precondiciones(p,b,994)
        value['epoch']=990;(b/'precondiciones.json').write_text(json.dumps(value));(b/(ar.REQUISITOS[0]+'.json')).write_text('alterado')
        with self.assertRaises(ValueError):ar.precondiciones(p,b,994)
    def test_sonda_absoluta_usa_kernel_y_bind_sin_deriva(self):
        from test_sonda_cola_tx import Socket,IP
        class S(Socket):
            def bind(self,a):self.bound=(a[0],34567)
            def getsockname(self):return self.bound
        so=S();t=[1000.];reloj=cal.Reloj(lambda:t[0],lambda:t[0],lambda dt:t.__setitem__(0,t[0]+dt))
        original=kernel.una
        def acquire(s,ip,i,regla):
            s.ns=int(t[0]*1e9);ns=s.ns;vals=iter([[ns,ns,ns+100],[ns+400000,ns+400000,ns+400100]])
            r=original(s,ip,i,lambda:next(vals),regla);t[0]+=.4;return r
        with ExitStack() as stack:
            for p in [patch.object(kernel,'una',side_effect=acquire),patch.object(kernel,'kernel_sello',side_effect=lambda x:x),patch.object(kernel.socket,'MSG_ERRQUEUE',8192,create=True),patch.object(kernel.socket,'MSG_DONTWAIT',64,create=True)]:stack.enter_context(p)
            r=sa.medir(IP,'10.10.10.46',1000,self.tmp()/'registro.jsonl',reloj,lambda *a:so)
        self.assertEqual(r['validas'],8);self.assertEqual(len(so.sent),8)
        self.assertEqual([x['despacho_epoch'] for x in r['muestras']],[1000+x for x in cal.NTP])
        self.assertTrue(all(x['origen_socket'][0]=='10.10.10.46' and x['asociacion_tx']=='unica_por_peticion' for x in r['muestras']))
    def test_sonda_absoluta_error_conserva_ocho_slots(self):
        from test_sonda_cola_tx import Socket,IP
        class S(Socket):
            def bind(self,a):self.bound=(a[0],34567)
            def getsockname(self):return self.bound
        t=[1000.];reloj=cal.Reloj(lambda:t[0],lambda:t[0],lambda dt:t.__setitem__(0,t[0]+dt))
        with patch.object(kernel,'una',side_effect=kernel.Rechazo('RATE',{'respuesta_hex':'00'})):
            r=sa.medir(IP,'10.10.10.46',1000,self.tmp()/'registro.jsonl',reloj,lambda *a:S())
        self.assertEqual(len(r['muestras']),8);self.assertEqual(r['validas'],0)
        self.assertTrue(all(x.get('adquirida') is False for x in r['muestras'][1:]))
    def test_dns_anclas_reales_con_doble_y_fallo_de_protocolo(self):
        import anclas_dns_acotada as anclas
        class S:
            def __enter__(self):return self
            def __exit__(self,*a):pass
            def bind(self,a):self.addr=a
            def settimeout(self,t):pass
            def getsockname(self):return self.addr[0],40000
            def sendto(self,p,addr):self.id=int.from_bytes(p[:2],'big');return len(p)
            def recvfrom(self,n):return paquete.mensaje(self.id+(1 if invalid[0] else 0),True),('10.10.10.20',53)
        for bad in (False,True):
            invalid=[bad];t=[1000.];reloj=cal.Reloj(lambda:t[0],lambda:t[0],lambda dt:t.__setitem__(0,t[0]+dt))
            b=self.tmp();r=anclas.ejecutar(1000,'SOLO-OFFLINE','10.10.20.20',b/'anclas.jsonl',reloj,lambda *a:S())
            rows=[json.loads(l) for l in (b/'anclas.jsonl').read_text().splitlines()]
            self.assertEqual(r['ok'],not bad);self.assertEqual(len(rows),1 if bad else 32)
            if not bad:self.assertEqual([x['dns_id'] for x in rows],list(range(44000,44032)))
    def test_c10_real_aprobado_diferencias_y_captura_completa(self):
        b=self.tmp();p=plan();fixture_cierre(b,p);r=cierre.evaluar(b,p)
        self.assertTrue(r['ok'],r);self.assertEqual(r['intervalo_captura'],[1008,1200])
    def test_c10_no_resta_offset_ni_cambia_ventana(self):
        for desfase,first in [(.016794,48),(.001,60)]:
            b=self.tmp();p=plan();fixture_cierre(b,p,desfase,first);r=cierre.evaluar(b,p)
            self.assertFalse(r['ok']);self.assertEqual(r['intervalo_captura'],[1008,1200])

    def cadena(self,defecto=None,cierre_s=0,parada_s=1):
        b=self.tmp();p=plan();ar.guardar(b/'plan.json',p);t=[994.];last=[999];machines={r:obs.Maquina() for r in ('sensor','dc1')};final=[False];paradas=[]
        class Proc:
            pid=123
            def poll(self):return None
        class PS:
            def __init__(self,*_):self.ps={}
            def iniciar(self,role):
                self.ps[role]=Proc();(b/(role+'.jsonl')).touch()
            def comprobar(self,elapsed):
                if defecto=='proceso' and elapsed>50:raise RuntimeError('proceso_muerto')
            def esperar_cierre(self,limite):
                sleep(max(0,1203-t[0]))
                for role in machines:
                    x=dict(tipo='cierre_observacion',protocolo=obs.MODO,desde_epoch=1008,hasta_epoch=1203,resumen=machines[role].resumen(1008,1203,True))
                    with (b/('vigilante-'+role+'.jsonl')).open('a') as f:f.write(json.dumps(x)+'\n')
            def parar(self,limite):paradas.append(limite);t[0]+=parada_s;return dict(ok=True)
        def sleep(dt):
            t[0]+=max(dt,1)
            if not (b/'control.json').exists():return
            for sec in range(last[0]+1,int(t[0])+1):
                for role in machines:
                    row=fila(sec-1000,equipo=role);row['observacion']=machines[role].observar(row)
                    if defecto=='vigilante' and sec>=1050:row['observacion']['fallos']=['invalido']
                    with (b/('vigilante-'+role+'.jsonl')).open('a') as f:f.write(json.dumps(row)+'\n')
                with (b/'vigilante-vips.jsonl').open('a') as f:f.write(json.dumps(corte(sec))+'\n')
            last[0]=int(t[0])
            if defecto in ('rate','timeout','protocolo','marca') and t[0]>=1048 and not final[0]:
                row=consulta(1048,0,'10.10.10.1',defecto)
                (b/'ntp_dc1.jsonl').write_text(json.dumps(dict(tipo='consulta',fila=row))+'\n');final[0]=True
            elif t[0]>=1161 and not final[0] and defecto!='tanda_ausente':
                for role,ip in [('sensor','10.10.60.1'),('dc1','10.10.10.1')]:
                    rs=[consulta(1000+offset,i,ip) for i,offset in enumerate(cal.NTP)]
                    (b/('ntp_'+role+'.jsonl')).write_text(json.dumps(dict(tipo='final',resultado=dict(referencia=ip,muestras=rs)))+'\n')
                final[0]=True
        def close(base,p,limite):
            fixture_cierre(base,p);r=cierre.evaluar(base,p);t[0]+=cierre_s;return r
        original=ct.comprobar
        with patch.object(ct,'comprobar',side_effect=lambda base,ahora=None:original(base,ahora,lambda pid:True)):
            r=ar.ejecutar(b,PS,cal.Reloj(lambda:t[0],lambda:t[0],sleep),lambda *a:None,close)
        self.assertEqual(len(paradas),1);self.assertFalse(r['continuar_hora']);return b,r
    def test_cadena_desde_vacio_hasta_c10_y_cierre(self):
        b,r=self.cadena();self.assertTrue(r['aprobada'],r)
        self.assertTrue(ct.comprobar(b,1204)['ok'])
        with self.assertRaises(FileExistsError):
            ar.ejecutar(b,preflight=lambda *a:None)
    def test_fallos_paran_sin_reintento(self):
        for defect in ('rate','timeout','protocolo','marca','proceso','tanda_ausente'):
            with self.subTest(defect=defect):
                b,r=self.cadena(defect);self.assertFalse(r['aprobada']);self.assertTrue((b/'fallo.json').exists());self.assertFalse(ct.comprobar(b,1204)['ok'])
    def test_cierre_y_parada_fuera_del_plazo_no_aprueban(self):
        for close,stop in [(9,1),(0,40)]:
            with self.subTest(close=close,stop=stop):
                b,r=self.cadena(cierre_s=close,parada_s=stop);self.assertFalse(r['aprobada'])

if __name__=='__main__':unittest.main()
