"""UNA comprobacion ACOTADA-R2-20261207. Sin reintentos. Corre en el bastion (gadmin)."""
from pathlib import Path
import sys,time,json,subprocess,base64,hashlib,datetime
base=Path('/home/ROL/cyberflow-v2/revisiones/ACOTADA-R2-20261207');op=base/'operacion'
sys.path.insert(0,str(op))
from crear_plan_acotada import crear
from comprobacion_acotada import guardar
COMMIT='0d8649e8249e5c55b85b761b552e7f5cc377e5e3'
def log(**x):
    x['epoch']=time.time()
    with (base/'lanzador.jsonl').open('a') as f:f.write(json.dumps(x)+'\n')
assert not (base/'plan.json').exists() and not (base/'intento.lock').exists()
t0=int(time.time())+120
plan=crear(base,t0)
utc=lambda e:datetime.datetime.fromtimestamp(e,datetime.timezone.utc).isoformat()
cal={k:utc(t0+v) for k,v in dict(t0=0,captura_desde=8,captura_hasta=200,ntp_1=48,ntp_8=160,dns_1=48,dns_32=172,fin_tanda=168,cierre=210,maximo=240).items()}
guardar(base/'aceptacion-previa.json',dict(commit=COMMIT,id=base.name,registrado_epoch=time.time(),t0=t0,calendario_utc=cal,maximo_s=240,
  plan_sha256=hashlib.sha256((base/'plan.json').read_bytes()).hexdigest(),
  fuentes=plan['fuentes'],interfaces_captura=plan['interfaces_captura'],filtro_captura='udp port 53 and host 10.10.20.20 and host 10.10.10.20',
  auxiliar_sensor=plan['auxiliar_sensor'],
  fuentes_diagnosticas=dict(pfsense_ntp_pasivo='tcpdump -n -l en pfSense A vmx3.60 (udp 123, host 10.10.60.46) y vmx3.10 (udp 123, host 10.10.10.46), de t0+20 a t0+190; solo lectura',
                            clientes_dropin_sha256='56536b66aa289f23fd07bd9461e36f1895eb694d087e883615e8a547e4435db5',
                            relojes='timedatectl/chronyc al inicio (preflight) y fin (cierre)'),
  criterios=['todas las precondiciones verificadas','8 consultas NTP integras por equipo, origen explicito, slots absolutos','32 anclas DNS completas, sin descartes ni ambiguos',
             'C10 original sobre captura completa, ambas medianas <=5ms y cobertura primer/ultimo cuarto','vigilantes, supervisor, controlador y vigia conformes','cierre <=210s y parada efectiva <=240s',
             'pfSense observa las consultas NTP con origen 10.10.60.46 y 10.10.10.46 (diagnostico, no criterio C10)'],
  reintentos=0,perfiles=False,continuar_hora=False))
log(evento='plan_fijado',t0=t0,calendario=cal)
blob=base64.b64encode((base/'plan.json').read_bytes()).decode()
for host,home in [('sensor1','/home/ROL'),('dcadmin@10.10.10.20','/home/ROL'),('clientes','/home/ROL')]:
    path=home+'/cyberflow-v2/revisiones/ACOTADA-R2-20261207/plan.json'
    script='from pathlib import Path;import base64;p=Path('+repr(path)+');f=p.open("xb");f.write(base64.b64decode('+repr(blob)+'));f.close()'
    r=subprocess.run(['ssh','-o','BatchMode=yes',host,'python3 -'],input=script,text=True,capture_output=True,timeout=8)
    if r.returncode:
        guardar(base/'no-iniciada.json',dict(motivo='distribucion_plan_fallida',host=host,stderr=r.stderr,epoch=time.time(),intento_consumido=False));raise SystemExit(3)
with (base/'preflight.stdout').open('x') as f,(base/'preflight.stderr').open('x') as e:
    try:rc=subprocess.run(['python3',str(op/'preflight_acotada.py'),str(base)],stdout=f,stderr=e,timeout=max(.01,t0-10-time.time())).returncode
    except subprocess.TimeoutExpired:rc=124
log(evento='preflight_terminado',rc=rc,resultado=(base/'preflight.stdout').read_text())
if rc!=0 or time.time()>t0-5:
    guardar(base/'no-iniciada.json',dict(motivo='preflight_no_conforme_o_tarde',rc=rc,epoch=time.time(),intento_consumido=False));raise SystemExit(3)
# Diagnostico pasivo en pfSense (solo lectura), arranca en t0+20 y termina solo en t0+190.
pf=[]
for nombre,ifz,ip in [('sensor','vmx3.60','10.10.60.46'),('dc1','vmx3.10','10.10.10.46')]:
    cmd=f"sleep {max(0,t0+20-int(time.time()))}; timeout 170 tcpdump -n -l -tt -i {ifz} -c 64 'udp port 123 and host {ip}'"
    out=(base/f'pfsense-ntp-{nombre}.txt').open('x');pf.append((subprocess.Popen(['ssh','-n','-o','BatchMode=yes','admin@10.10.10.2',cmd],stdout=out,stderr=subprocess.STDOUT),out))
log(evento='condiciones_aprobadas_esperando_t0')
from comprobacion_acotada import ejecutar
try:r=ejecutar(base)
except Exception as exc:
    guardar(base/'error-orquestador.json',dict(error=repr(exc),epoch=time.time()));raise
finally:
    for p,out in pf:
        try:p.wait(timeout=max(1,t0+200-time.time()))
        except subprocess.TimeoutExpired:p.kill()
        out.close()
log(evento='resultado',aprobada=r.get('aprobada'),error=r.get('error'))
raise SystemExit(0 if r['aprobada'] else 3)
