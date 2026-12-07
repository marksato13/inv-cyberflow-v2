"""Supervisor, adquisiciÃƒÆ’Ã‚Â³n, auditor, control y vigÃƒÆ’Ã‚Â­a reales; IO/procesos dobles."""
import json
import tempfile
import unittest
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'operacion'))
import diagnostico_ntp as d
import sondar_ntp_kernel as s
import ejecutar_supervision_c10 as sup
import ejecutar_tres_tandas_ntp as tres
import control_temporal_c10 as ct
import observacion_intervalos as o
import vigia_v2 as vg
from test_ntp_dos_vip import corte
from test_observacion_intervalos import fila


def consulta(t, i, ip, defecto=None, regla=d.MODO):
    ns=int(t*10**9)
    class Socket:
        def sendto(self,p,addr):self.p=p;return len(p)
        def settimeout(self,*a):pass
        def setblocking(self,*a):pass
        def recvmsg(self,*args):
            if len(args)>2:
                if getattr(self,'tx_leido',False):raise BlockingIOError()
                self.tx_leido=True
                return (b'x'*48 if defecto=='tx_no_asociado' else bytes(self.p)),ns+110000,0,(ip,123)
            if defecto=='timeout':raise TimeoutError('timed out')
            q=bytearray(48);q[0]=0x24;q[1]=2;q[12:16]=b'\1\2\3\4'
            q[24:32]=self.p[40:48]
            q[32:40]=s.ntp_sello(ns+210000);q[40:48]=s.ntp_sello(ns+220000)
            if defecto=='protocolo':q[24:32]=bytes(8)
            if defecto=='rate':q[0]=0xe4;q[1]=0;q[12:16]=b'RATE'
            return bytes(q),None if defecto=='marca' else ns+320000,0,(ip,123)
    a=[ns,ns,ns+102315];b=[ns+500000,ns+500000,ns+500143]
    if defecto=='exceso':b[1]+=200000
    it=iter([a,b])
    with patch.object(s,'kernel_sello',side_effect=lambda x:x),patch.object(s.socket,'MSG_ERRQUEUE',8192,create=True),patch.object(s.socket,'MSG_DONTWAIT',64,create=True):
        try:return s.una(Socket(),ip,i,lambda:next(it),regla)
        except s.Rechazo as e:return {**e.evidencia,'error':str(e)}


class Integracion(unittest.TestCase):
    def ejecutar(self, defecto=None):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        base=Path(tmp.name)/'control';clock=[1000.0];last=[999];procesos=[];maquinas={n:o.Maquina() for n in ('sensor','dc1')};closed=[False]
        def avanzar(dt):
            clock[0]+=dt
            if not base.exists():return
            buffers={n:[] for n in ('sensor','dc1','vips')}
            for t in range(last[0]+1,int(clock[0])+1):
                for n in maquinas:
                    x=fila(t-1000,equipo=n);x['observacion']=maquinas[n].observar(x)
                    buffers[n].append(json.dumps(x)+'\n')
                buffers['vips'].append(json.dumps(corte(t))+'\n')
            for n,lines in buffers.items():
                if lines:
                    with (base/f'vigilante-{n}.jsonl').open('a') as f:f.writelines(lines)
            last[0]=int(clock[0])
        class Proceso:
            def __init__(self,sonda=False):self.pid=100+len(procesos);self.returncode=0 if sonda else None;procesos.append(self)
            def poll(self):return self.returncode
            def terminate(self):self.returncode=-15
            def kill(self):self.returncode=-9
            def wait(self,timeout=None):
                if self.returncode is None and not closed[0]:
                    avanzar(5436-clock[0])
                    for n in maquinas:
                        x=dict(tipo='cierre_observacion',protocolo=o.MODO,desde_epoch=1200,hasta_epoch=5436,resumen=maquinas[n].resumen(1200,5436,True))
                        with (base/f'vigilante-{n}.jsonl').open('a') as f:f.write(json.dumps(x)+'\n')
                    closed[0]=True
                self.returncode=0;return 0
        def pop(cmd,**kw):
            if any('sondar_ntp_kernel.py' in str(x) for x in cmd):
                t=float(cmd[cmd.index('--inicio-epoch')+1]);ip='10.10.60.1' if 'sensor1' in cmd else '10.10.10.1'
                self.assertEqual(cmd[-2:],['--regla',d.MODO])
                ms=[consulta(t+4*i,i,ip,defecto if t==1800 and i==6 else None) for i in range(8)]
                if defecto=='perdida' and t==1800:del ms[6]['respuesta_hex']
                json.dump(dict(referencia=ip,muestras=ms),kw['stdout']);kw['stdout'].flush()
                avanzar(max(0,t+29-clock[0]));return Proceso(True)
            return Proceso()
        with ExitStack() as st:
            st.enter_context(patch.dict(sup.os.environ,{'CF_ADQUIRENTE_RELOJ':'nativo'}))
            st.enter_context(patch.object(sup.time,'time',side_effect=lambda:clock[0]))
            st.enter_context(patch.object(sup.time,'monotonic',side_effect=lambda:clock[0]))
            st.enter_context(patch.object(sup.time,'sleep',side_effect=avanzar))
            st.enter_context(patch.object(sup.subprocess,'Popen',side_effect=pop))
            for obj,n in [(sup,'capturar_instantaneas'),(sup,'verificar_scripts'),(tres,'preflight_dos_vip'),(tres,'fuentes_vigentes'),(tres,'capturar_marcadores'),(tres,'leer_eventos')]:
                st.enter_context(patch.object(obj,n,return_value={}))
            st.enter_context(patch.object(tres,'verificar_eventos',return_value={'a':{'eventos':[]},'b':{'eventos':[]}}))
            rc=sup.ejecutar(base,1800,5400,1200,'10.10.60.1','vip_mismo_reloj',d.MODO)
        return base,rc,clock[0],procesos

    def test_hora_virtual_completa_adquisicion_incierta(self):
        b,rc,now,ps=self.ejecutar();self.assertEqual(rc,0,(b/'fallo.json').read_text() if (b/'fallo.json').exists() else '')
        self.assertEqual(len(list(b.glob('tanda-*-sensor.json'))),64)
        r=ct.comprobar(b,now,lambda p:True);self.assertTrue(r['ok'],r)
        a=json.loads((b/'tanda-1800-auditoria.json').read_text());self.assertEqual(a['estado'],d.APTO)
        self.assertIsNone(a['intervalo_fisico_ns']);self.assertEqual(len(a['consultas']['sensor1']),8)
        self.assertTrue(all(m['adquisicion_incierta'] for m in a['consultas']['sensor1']))
        self.assertTrue((b/'fin.json').exists());self.assertFalse((b/'fallo.json').exists())
        import preparar_anclas_atribucion_c10 as anclas
        with self.assertRaises(ValueError):anclas.ancla(a,json.loads((b/'tanda-1800-dc1.json').read_text()),b/'tanda-1800-auditoria.json',b/'tanda-1800-dc1.json')
        (b/'tanda-1800-sensor.json').unlink()
        self.assertFalse(ct.comprobar(b,now,lambda p:True)['ok'])

    def test_invalidos_detienen_supervisor_control_y_vigia(self):
        for defecto in ('protocolo','marca','exceso','perdida','timeout','rate','tx_no_asociado'):
            with self.subTest(defecto=defecto):
                b,rc,now,ps=self.ejecutar(defecto);self.assertEqual(rc,3)
                self.assertFalse((b/'fin.json').exists());self.assertEqual(len(json.loads((b/'tanda-1800-sensor.json').read_text())['muestras']),8)
                self.assertFalse(ct.comprobar(b,now,lambda p:True)['ok'])
                ordenes=[]
                a=SimpleNamespace(control_tiempo_dir=str(b),registro=str(b/'vigia.jsonl'),ejecucion='SOLO-OFFLINE',v2ctl_remoto='/no-ejecutar',invalidaciones=str(b/'invalidaciones.jsonl'))
                v=vg.Vigia(a,ejecutor=lambda cmd:ordenes.append(cmd),reloj=lambda:now)
                self.assertFalse(v.control_temporal());self.assertTrue(v.detenido);self.assertEqual(len(ordenes),1)
                self.assertIn('parar',ordenes[0][-1])
                import estado_global
                cierre=estado_global.evaluar('SOLO-OFFLINE',b,b,b/'captura-ausente')
                self.assertNotEqual(cierre['global'],'aprobada')

    def test_modo_historico_no_se_reinterpreta(self):
        self.assertIn('error',consulta(1200,0,'10.10.60.1',regla='historica'))
        self.assertNotIn('error',consulta(1200,0,'10.10.60.1'))
        m=consulta(1200,0,'10.10.60.1','exceso');self.assertIn('error',m)
        self.assertIn('exceso_operativo_demostrado_50us',m['motivos'])

    def test_todos_los_defectos_de_protocolo_y_denominador(self):
        m=consulta(1200,0,'10.10.60.1')
        import copy
        for pos,value in [(0,0xe4),(0,0x23),(0,0x1c),(1,0),(1,16),(24,0),(32,0)]:
            x=copy.deepcopy(m);q=bytearray.fromhex(x['respuesta_hex']);q[pos]=value
            if pos in (24,32):q[pos:pos+8]=bytes(8)
            x['respuesta_hex']=q.hex();self.assertEqual(d.validar(x,'10.10.60.1')['estado_adquisicion'],'rechazada')
        for n in (7,9):
            datos={'referencia':'10.10.60.1','muestras':[consulta(1200+4*i,i,'10.10.60.1') for i in range(n)]}
            self.assertNotEqual(d.auditar(datos,datos,{'estado':'valido'},'vip_mismo_reloj')['estado'],d.APTO)

if __name__=='__main__':unittest.main()
