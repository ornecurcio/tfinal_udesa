#!/usr/bin/env python3
"""Resuelve/reanuda la validación y prepara su comparación al finalizar."""
import fcntl
from pathlib import Path
import subprocess
import sys

from analizar import ROOT, OUT, VALIDACION, guardar
from datetime import datetime
from zoneinfo import ZoneInfo


def estado(fase, **extra):
    guardar(OUT/'flujo_estado.json', dict(fase=fase,
        actualizado=datetime.now(ZoneInfo('America/Argentina/Salta')).isoformat(), **extra))


def main():
    with (OUT/'flujo.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        cmd = [sys.executable, '-u', str(VALIDACION/'fuentes/calibrar_encadenamiento.py'),
            '--datos-real1', str(ROOT/'tests_json/reservas_buceo_real1.json'),
            '--datos-real2', str(ROOT/'tests_json/reservas_buceo_real2.json'),
            '--carpeta', str(VALIDACION), '--seleccionar', 'base', 'rho_alto', 'beta_bajo',
            '--semillas', '2', '3', '--tiempo-total', '1800', '--hilos', '4']
        try:
            estado('validacion_en_curso')
            subprocess.run(cmd, check=True, cwd=ROOT)
            estado('comparacion_en_curso')
            subprocess.run([sys.executable, '-u', str(OUT/'analizar.py')], check=True, cwd=ROOT)
            estado('comparacion_completada', decision_pesos='Pendiente de interpretación de resultados')
            print('Validación y comparación completas. No se modificaron los pesos del modelo.', flush=True)
        except (Exception, KeyboardInterrupt) as exc:
            estado('interrumpida' if isinstance(exc, KeyboardInterrupt) else 'error', detalle=str(exc))
            raise


if __name__ == '__main__':
    main()
