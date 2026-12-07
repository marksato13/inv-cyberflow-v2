#!/usr/bin/python3 -I
"""Preparacion root de Sensor1 para ACOTADA-R3 (no inicia captura ni consultas NTP).

1. Instala /usr/local/sbin/cf-captura-acotada-r3 (root:root 0755) y su regla
   /etc/sudoers.d/cf-captura-acotada-r3 (root:root 0440), con respaldo nuevo,
   visudo y prueba efectiva `runuser -u m4rk -- sudo -n ... comprobar`.
   Los auxiliares historico y r2, sus reglas y sus candados consumidos
   (/var/lib/cyberflow-acotada-captura y ...-r2) NO se tocan; se verifica que siguen ahi.
2. Renueva la fuente NTP 10.10.60.46/32: `revertir` sobre el respaldo de
   ACOTADA-R2-20261207 (lo conserva y anade revertido.json) y `aplicar` con
   respaldo nuevo ACOTADA-R3-20261207-sensor (DAD fresco, ruta verificada).

Si algo falla se retira lo creado en el paso 1; el estado de fuentes queda
registrado en resultado.json. Ejecutar como root, verificando antes el sha256.
"""
import hashlib, json, os, socket, subprocess, sys, time
from pathlib import Path

ID = 'ACOTADA-R3-20261207'
REV = Path('/home/m4rk/cyberflow-v2/revisiones') / ID / 'operacion'
AUX_SRC = REV / 'cf_captura_acotada_r3.py'
FUENTES_SRC = REV / 'preparar_fuentes_acotada.py'
AUX_SHA = '779f712a6c72d2d32a22f35d0a54e31d9de5e0e88e620df5652af40ee4737235'
FUENTES_SHA = '0ca5c0c22ae52299b0fef6c3ed3f8910437e437ff96d06108b76b706be349a97'
DST = Path('/usr/local/sbin/cf-captura-acotada-r3')
RULE = Path('/etc/sudoers.d/cf-captura-acotada-r3')
REGLA = 'm4rk ALL=(root) NOPASSWD: /usr/local/sbin/cf-captura-acotada-r3\n'
B = Path('/var/lib/cyberflow-respaldos') / (ID + '-instalacion')
VIEJA = Path('/var/lib/cyberflow-respaldos/ACOTADA-R2-20261207-sensor')
# Identidad r2: auxiliar, regla y candado consumido se conservan intactos.
R2_DST = Path('/usr/local/sbin/cf-captura-acotada-r2')
R2_RULE = Path('/etc/sudoers.d/cf-captura-acotada-r2')
R2_SHA = 'de8da6b8870121cc57d952db32d843b01df198d968ab624d2f27ee93775af04e'
R2_LOCK = Path('/var/lib/cyberflow-acotada-captura-r2/intento.json')
NUEVA = Path('/var/lib/cyberflow-respaldos') / (ID + '-sensor')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    assert os.geteuid() == 0, 'ejecutar como root'
    assert socket.gethostname() == 'cyberflow-sensor', 'equipo distinto'
    raw = AUX_SRC.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == AUX_SHA, 'hash auxiliar distinto'
    assert b'\r' not in raw and raw.startswith(b'#!/usr/bin/python3 -I\n'), 'auxiliar no LF'
    assert sha(FUENTES_SRC) == FUENTES_SHA, 'hash preparar_fuentes distinto'
    assert sha(R2_DST) == R2_SHA and R2_RULE.exists() and R2_LOCK.exists(), 'identidad r2 alterada'
    for p in (DST, RULE, B, NUEVA):
        assert not p.exists() and not p.is_symlink(), 'ya existe, revisar sin repetir: ' + str(p)
    assert (VIEJA / 'aplicado.json').exists() and not (VIEJA / 'revertido.json').exists(), 'respaldo anterior inesperado'
    for d in (DST.parent, RULE.parent):
        st = d.stat()
        assert not d.is_symlink() and st.st_uid == 0 and not st.st_mode & 0o022, 'directorio no protegido'
    B.mkdir(mode=0o700, parents=True)
    os.chmod(B, 0o700)
    (B / 'auxiliar-revisado.py').write_bytes(raw)
    tmp = B / 'sudoers.validar'
    tmp.write_text(REGLA)
    tmp.chmod(0o440)
    subprocess.run(['/usr/sbin/visudo', '-cf', str(tmp)], check=True)
    revertir = ('#!/usr/bin/python3 -I\nimport hashlib,os,subprocess\nfrom pathlib import Path\n'
                'assert os.geteuid()==0\n'
                f'd=Path({str(DST)!r});r=Path({str(RULE)!r})\n'
                f'assert hashlib.sha256(d.read_bytes()).hexdigest()=={AUX_SHA!r}\n'
                f'assert r.read_text()=={REGLA!r}\n'
                "subprocess.run([str(d),'parar'],check=True)\n"
                "r.unlink();d.unlink()\nsubprocess.run(['/usr/sbin/visudo','-c'],check=True)\n"
                "print('REVERSION_OK: estado, candados y evidencias conservados')\n")
    (B / 'revertir.py').write_text(revertir)
    (B / 'revertir.py').chmod(0o700)
    resultado = dict(id=ID, host=socket.gethostname(), inicio_epoch=time.time(), auxiliar_sha256=AUX_SHA,
                     regla=REGLA, captura_iniciada=False, consultas_ntp=False)
    creados = []
    try:
        with DST.open('xb') as f:
            f.write(raw)
        creados.append(DST)
        os.chown(DST, 0, 0)
        DST.chmod(0o755)
        with RULE.open('x') as f:
            f.write(REGLA)
        creados.append(RULE)
        os.chown(RULE, 0, 0)
        RULE.chmod(0o440)
        subprocess.run(['/usr/sbin/visudo', '-c'], check=True)
        subprocess.run(['/usr/sbin/runuser', '-u', 'm4rk', '--', 'sudo', '-n', str(DST), 'comprobar'], check=True)
        resultado['auxiliar'] = 'instalado_verificado'
    except Exception as e:
        for p in reversed(creados):
            p.unlink()
        resultado.update(auxiliar='fallo_retirado', error=repr(e))
        (B / 'resultado.json').write_text(json.dumps(resultado, indent=2))
        raise
    # Fuente NTP: revertir la anterior (conservando su respaldo) y aplicar la nueva.
    fuentes = []
    for accion, respaldo in (('revertir', VIEJA), ('aplicar', NUEVA)):
        r = subprocess.run([sys.executable, '-I', str(FUENTES_SRC), '--rol', 'sensor', '--accion', accion,
                            '--respaldo', str(respaldo)], capture_output=True, text=True, timeout=30)
        fuentes.append(dict(accion=accion, respaldo=str(respaldo), rc=r.returncode, stdout=r.stdout, stderr=r.stderr))
        if r.returncode:
            break
    resultado['fuentes'] = fuentes
    resultado['fuente_aplicada'] = bool(len(fuentes) == 2 and all(x['rc'] == 0 for x in fuentes))
    resultado['fin_epoch'] = time.time()
    resultado['r2_intacto'] = sha(R2_DST) == R2_SHA and R2_RULE.exists() and R2_LOCK.exists()
    (B / 'resultado.json').write_text(json.dumps(resultado, indent=2))
    print(json.dumps(resultado, indent=2))
    if not resultado['fuente_aplicada']:
        raise SystemExit('FUENTE_NO_APLICADA: revisar resultado.json; no se inicia nada')
    print('ACOTADA_R3_SENSOR_PREPARADO')


if __name__ == '__main__':
    main()
