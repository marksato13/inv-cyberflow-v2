"""Ejecutor reproducible; preserva opciones Git vacias en subprocess de Windows."""
import os
import subprocess
import sys


def entorno():
    env = os.environ.copy()
    if os.name == 'nt':
        n = int(env.get('GIT_CONFIG_COUNT', '0'))
        pares = [(env['GIT_CONFIG_KEY_' + str(i)], env.get('GIT_CONFIG_VALUE_' + str(i), ''))
                 for i in range(n)]
        def citar(s):
            return "'" + s.replace("'", "'\\''") + "'"
        parametros = [citar(k) + '=' + citar(v) for k, v in pares]
        env['GIT_CONFIG_PARAMETERS'] = ' '.join(filter(None, [env.get('GIT_CONFIG_PARAMETERS', '')] + parametros))
        env['GIT_CONFIG_COUNT'] = '0'
    return env


if __name__ == '__main__':
    raise SystemExit(subprocess.run([sys.executable, '-m', 'pytest', *sys.argv[1:]], env=entorno()).returncode)
