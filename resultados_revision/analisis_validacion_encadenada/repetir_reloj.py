#!/usr/bin/env python3
"""Espera el flujo actual, repite rho_alto_s3 y compara sin mezclar períodos."""
from datetime import datetime
import fcntl
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

from analizar import ROOT, OUT, VALIDACION, leer, guardar

REPETICION = ROOT/'resultados_revision/campana_07_repeticion_reloj'


def estado(fase, **extra):
    dato = dict(fase=fase, pid=os.getpid(),
                actualizado=datetime.now(ZoneInfo('America/Argentina/Salta')).isoformat())
    dato.update(extra)
    guardar(OUT/'repeticion_estado.json', dato)


def main():
    with (OUT/'repeticion.lock').open('a') as propio:
        fcntl.flock(propio, fcntl.LOCK_EX | fcntl.LOCK_NB)
        estado('esperando_validacion_actual')
        print('Esperando la campaña actual; la repetición se ejecutará en serie.', flush=True)
        # El proceso original retiene este bloqueo hasta terminar su comparación.
        with (OUT/'flujo.lock').open('a') as actual:
            fcntl.flock(actual, fcntl.LOCK_EX)
            try:
                if leer(VALIDACION/'estado.json')['estado'] != 'completada':
                    raise RuntimeError('La campaña original se interrumpió; reanudarla antes de repetir.')
                estado('repitiendo_rho_alto_s3')
                cmd = [sys.executable, '-u', str(REPETICION/'fuentes/calibrar_encadenamiento.py'),
                    '--datos-real1', str(ROOT/'tests_json/reservas_buceo_real1.json'),
                    '--datos-real2', str(ROOT/'tests_json/reservas_buceo_real2.json'),
                    '--carpeta', str(REPETICION), '--seleccionar', 'rho_alto',
                    '--semillas', '3', '--tiempo-total', '1800', '--hilos', '4']
                subprocess.run(cmd, check=True, cwd=ROOT)
                estado('comparando_repeticion')
                subprocess.run([sys.executable, '-u', str(OUT/'analizar.py'),
                                '--repeticiones', str(REPETICION)], check=True, cwd=ROOT)
                resultado = leer(OUT/'analisis_repeticiones.json')
                estado('completada', pid=None, apta_para_elegir_pesos=resultado['apta_para_elegir_pesos'])
                print('Repetición y auditoría completadas. Los resultados originales se conservaron.', flush=True)
            except (Exception, KeyboardInterrupt) as exc:
                estado('interrumpida' if isinstance(exc, KeyboardInterrupt) else 'error', pid=None, detalle=str(exc))
                raise


if __name__ == '__main__':
    main()
