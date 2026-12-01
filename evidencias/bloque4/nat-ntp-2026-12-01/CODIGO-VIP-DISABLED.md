# Fragmentos del cÃ³digo instalado de pfSense

Procedencia: PFSENSE-A, pfSense 2.9.0-RELEASE, `/etc/inc/interfaces.inc`, SHA-256 `bc02c97439168a92b7125a3d9e29261bd5133a3bcf8de26029314be2af80461a`. CÃ³digo de Netgate bajo Apache 2.0. La copia Ã­ntegra se conserva privada; estas lÃ­neas no contienen secretos.

`interfaces_vips_configure()` recorre las VIP y llama al configurador CARP segÃºn `mode`, sin una condiciÃ³n sobre `$vip['disabled']`:

```php
3173 	foreach ($vips as $vip) {
3174 		if ($interface <> "" &&
3175 		    get_root_interface($vip['interface']) <> $interface) {
3176 			continue;
3177 		}
3178 		switch ($vip['mode']) {
3179 			case "proxyarp":
3180 				/*
3181 				 * nothing it is handled on
3182 				 * interface_proxyarp_configure()
3183 				 */
3184 				$anyproxyarp = true;
3185 				break;
3186 			case "ipalias":
3187 				interface_ipalias_configure($vip);
3188 				break;
3189 			case "carp":
3190 				if ($carp_configured == false) {
3191 					$carp_configured = true;
3192 				}
3193 				interface_carp_configure($vip);
3194 				break;
3195 		}
```

`interface_carp_configure()` comprueba el modo y la habilitaciÃ³n de la **interfaz**. Es distinta de la etiqueta `disabled` guardada en la entrada VIP:

```php
3248 	if ($vip['mode'] != "carp") {
3249 		return;
3250 	}
3251
3252 	$realif = get_real_interface($vip['interface']);
3253 	if (!does_interface_exist($realif)) {
3254 		file_notice("CARP", sprintf(gettext(
3255 		    "Interface specified for the virtual IP address %s does not exist. Skipping this VIP."),
3256 		    $vip['subnet']), "Firewall: Virtual IP", "");
3257 		return;
3258 	}
3259 	if ($realif != "lo0") {
3260 		if (!config_path_enabled("interfaces/{$vip['interface']}")) {
3261 			return;
3262 		}
3263 	}
```

La conclusiÃ³n se limita a la ruta de cÃ³digo instalada que se inspeccionÃ³. Una regeneraciÃ³n real no fue ejecutada.
