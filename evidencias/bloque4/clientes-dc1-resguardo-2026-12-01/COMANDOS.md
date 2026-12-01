# Procedencia de la lectura de Clientes y del respaldo DC1

Ventana de consulta: **2026-12-01 23:17–23:33 UTC**. Los originales con salida completa están en la custodia privada local `TESIS/_resguardos_privados/CyberFlow/B4-CLIENTES-DC1-2026-12-01/`. No se publican el tar ni `chrony.keys`.

## Inventario y red

Desde la estación se consultó el inventario exportado `producto-main/laboratorio/configuracion/esxi-hv-datos/` (`vms-cyberflow.txt`, `vmx/LAB-CLIENTES.vmx`) y el comentario de `/home/gadmin/ansible/inventory/hosts.ini` en bastión. Estas son fuentes de procedencia, **no** una lectura actual de energía.

```sh
ssh gadmin@10.10.10.30 'ssh -n -o BatchMode=yes -o ConnectTimeout=5 esxi-hv-datos vim-cmd vmsvc/getallvms'
ssh gadmin@10.10.10.30 'ping -c 2 -W 1 172.17.25.3; curl -kIs --connect-timeout 3 https://172.17.25.3/'
ssh gadmin@10.10.10.30 'ssh -n -o BatchMode=yes sw-core-stack show interfaces status'
ssh gadmin@10.10.10.30 'ssh -n -o BatchMode=yes sw-core-stack show interfaces trunk'
ssh gadmin@10.10.10.30 'ssh -n -o BatchMode=yes sw-core-stack show mac address-table dynamic vlan 20'
ssh gadmin@10.10.10.30 'ssh -n -o BatchMode=yes -o ConnectTimeout=8 clientes true'
```

La primera orden dio `Connection refused` del host ESXi, la última `No route to host` del invitado. El `curl` se usó solo como prueba de disponibilidad HTTP con el certificado propio del laboratorio; no se autenticó ni se cambió configuración. La ausencia de MAC en una tabla dinámica no certifica energía apagada.

## Parada global

```sh
scp operacion/comprobar_parado.sh gadmin@10.10.10.30:/tmp/cf-comprobar-parado-nuevo.sh
ssh gadmin@10.10.10.30 'bash -n /tmp/cf-comprobar-parado-nuevo.sh'
ssh gadmin@10.10.10.30 'python3 /tmp/cf-stop-test/tests/test_comprobar_parado.py'
ssh gadmin@10.10.10.30 'bash /home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh'
```

Se respaldó la versión anterior en bastión antes de copiar la nueva. Los SHA-256 fueron `d926040842e8804f8c15b3aea739fcef46b13a390f22efb85ec52c0aa8c2127e` y `d4b7a328d8ef6ab702e59eca8d5065a38f96af20e12a72642d804e1afe11bafc`. El retorno real fue **1 por insuficiencia**, no por proceso V2 demostrado.

## Respaldo y reversión de DC1

Se comprobó `sudo -n true` en DC1 y se transfirió **en binario** por SSH un tar de solo lectura con:

```sh
sudo -n tar -C / -cf - etc/chrony etc/default/chrony var/lib/chrony etc/samba/smb.conf usr/lib/systemd/system/chrony.service
```

El tar íntegro se guardó privado en estación y bastión. `tar -tf` dio 12 entradas; `tar -xOf dc1-pre-cambio-completo.tar etc/chrony/chrony.conf | sha256sum` dio `113fe862fa38aa7f3c7ed3eb9e3ed6302e590eb0b4702562788e9ebd0d90c520`, igual al hash activo medido antes y después. `chronyc -n sources`, `/usr/sbin/chronyd -p -f /etc/chrony/chrony.conf` y `systemctl is-active chrony samba-ad-dc` fueron lecturas. El respaldo tiene SHA-256 `029008ba7c116e0f715c2a7492e1149adbc17f4a655886fc93dc0a147f8ffad7` y permisos privados en bastión.

La reversión del [informe](../../../docs/BLOQUE4-CLIENTES-RESPALDO-DC1-2026-12-01.md) es un procedimiento **futuro**, no ejecutado. Antes de cualquier aplicación hay que reconfirmar que los hashes siguen vigentes.
