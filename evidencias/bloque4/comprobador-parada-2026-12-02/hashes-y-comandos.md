# Código, despliegue y originales

Consulta final a las **2026-12-02 00:43:49 UTC**. Originales completos en custodia privada local `TESIS/_resguardos_privados/CyberFlow/B4-CLIENTES-DC1-2026-12-01/` con prefijo `revision-pgrep-final-`. Se conservaron también la ejecución previa de seis pruebas y el código intermedio.

```sh
# En bastión, antes del despliegue:
sha256sum /home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh
# d4b7a328d8ef6ab702e59eca8d5065a38f96af20e12a72642d804e1afe11bafc

bash -n /tmp/cf-stop-test/operacion/comprobar_parado.sh
python3 /tmp/cf-stop-test/tests/test_comprobar_parado.py

# Copia desplegada:
sha256sum /home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh
# 8abd58dec9a3c54c2ea24049c8986a37b3ed7e0114a46de30d93c48562ee4db5
bash /home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh

# En bastión hacia HV-DATA:
ssh -n -o BatchMode=yes -o ConnectTimeout=5 esxi-hv-datos vim-cmd vmsvc/getallvms

# DC1, solo lectura:
ssh -n dcadmin@10.10.10.20 sha256sum /etc/chrony/chrony.conf
# 113fe862fa38aa7f3c7ed3eb9e3ed6302e590eb0b4702562788e9ebd0d90c520
```

Respaldos privados del comprobador en bastión:

- `comprobar_parado.sh.antes-pgrep`: SHA-256 `d4b7a328d8ef6ab702e59eca8d5065a38f96af20e12a72642d804e1afe11bafc`.
- `comprobar_parado.sh.antes-ajuste-rc3`: SHA-256 `af63273c358a269ae447b1a49ec0089fa7baad9ecfa94f4d97dc1816686e2efd`.

Ambos están en `/home/gadmin/respaldos-cyberflow/b4-dc1-20261201/` con permisos privados. El respaldo íntegro previo de DC1 permanece en ese directorio y en custodia local; no se ha restaurado ni modificado el archivo operativo.
