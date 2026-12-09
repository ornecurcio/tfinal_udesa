#!/usr/bin/env python3
"""Sensibilidad de pesos sobre trayectorias real1 → real2 independientes.

Cada configuración arranca con saldo cero, conserva sus propios compromisos
entre períodos y usa el mismo vector en ambos. No selecciona pesos por Q.
"""
import argparse
import copy
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import modelo_buceo_cplex_v7 as modelo
import ejecutar_encadenamiento as cadena

ROOT = Path(__file__).resolve().parent
ARCHIVOS = ('modelo_buceo_cplex_v7.py', 'ejecutar_encadenamiento.py',
            'calibrar_encadenamiento.py')


def configuraciones():
    """Referencia explícita: ocho familias, tres contrastes por familia."""
    base = dict(rho=.2, gamma=dict(Senior=200., SemiSenior=120., Initial=80.),
                alpha=200., beta=1200., kappa=600., eta=1.,
                lambda_ingresos=1., lambda_dias=0., mu=200., meta_mentoria=3)
    niveles = dict(rho=(.1, .4), gamma=(.5, 2.), alpha=(100., 400.),
                   beta=(600., 2400.), kappa=(300., 900.), eta=(.5, 2.),
                   lambda_ingresos=(.5, 2.), mu=(100., 400.))
    plan = [dict(id='base', familia='base', nivel='base', parametros=copy.deepcopy(base))]
    for familia, (bajo, alto) in niveles.items():
        for nivel, valor in (('bajo', bajo), ('alto', alto), ('cero', 0.)):
            p = copy.deepcopy(base)
            p[familia] = ({c: v * valor for c, v in base['gamma'].items()}
                          if familia == 'gamma' else valor)
            plan.append(dict(id=f'{familia}_{nivel}', familia=familia,
                             nivel=nivel, parametros=p))
    return plan


def resumir_trayectoria(d, cfg, semilla):
    r1, s1 = cadena.auditar(d / 'periodo_1')
    r2, _ = cadena.auditar(d / 'periodo_2')
    esperado, _ = cadena.construir_segunda_entrada(s1, cadena.leer(d / 'real2_original.json'))
    if esperado != cadena.leer(d / 'periodo_2/entrada.json'):
        raise RuntimeError(f'El segundo período no hereda su propio primer plan: {d}')
    inicial = cadena.leer(d / 'periodo_1/entrada.json')
    if any(i['ingreso_acumulado'] != 0 for i in inicial['instructores']):
        raise RuntimeError(f'La trayectoria no empieza con saldo cero: {d}')
    periodos = []
    for n, r in enumerate((r1, r2), 1):
        if any(r['parametros'][k] != v for k, v in cfg['parametros'].items()):
            raise RuntimeError(f'Pesos inconsistentes: {d}, período {n}')
        if r['resolucion']['solver']['semilla'] != semilla:
            raise RuntimeError(f'Semilla inconsistente: {d}, período {n}')
        periodos.append(dict(periodo=n, indicadores=r['indicadores'],
            cobertura_probada=r['cobertura_probada'], alumnos=r['alumnos_atendidos'],
            pendientes=r['reservas_pendientes'], minimo_nuevo=r['ingreso_minimo_nuevas_reservas'],
            minimo_acumulado=r['ingreso_minimo_global'],
            por_categoria_acumulado=r['por_categoria_acumulado'],
            mentoria_individual=r['mentoria_individual'], resolucion=r['resolucion'],
            participacion=sum(v['ingresos_nuevos'] > 0 for v in r['instructores'].values())))
    for i, v in r2['instructores'].items():
        if v['ingreso_acumulado'] != r1['instructores'][i]['ingresos_nuevos'] + v['ingresos_nuevos']:
            raise RuntimeError(f'Ingreso duplicado o perdido en {d}: {i}')
    indicadores = dict(cobertura_total=sum(r['indicadores']['N'] for r in (r1, r2)),
        cobertura_probada_ambos=all(r['cobertura_probada'] for r in (r1, r2)),
        alumnos_total=sum(r['alumnos_atendidos'] for r in (r1, r2)),
        minimo_acumulado_final=r2['indicadores']['E'],
        dispersion_acumulada_final=r2['indicadores']['V'])
    for clave in ('T', 'F', 'Def', 's_R', 'U', 'M'):
        indicadores[clave + '_total'] = sum(r['indicadores'][clave] for r in (r1, r2))
    return dict(id=cfg['id'], semilla=semilla, parametros=cfg['parametros'],
        periodos=periodos, trayectoria=indicadores,
        fuentes_sha256={str(p.relative_to(d)): cadena.sha(p) for p in
            (d/'periodo_1/reporte.json', d/'periodo_2/reporte.json',
             d/'periodo_1/entrada.json', d/'periodo_2/entrada.json',
             d/'periodo_1/siguiente.json', d/'periodo_2/siguiente.json')})


def resumen(carpeta, plan):
    filas = []
    for cfg in plan:
        d = carpeta / cfg['ejecucion_id']
        estado = d / 'estado.json'
        if estado.exists() and cadena.leer(estado).get('estado') == 'completada':
            filas.append(resumir_trayectoria(d, cfg, cfg['semilla']))
    cadena.guardar(carpeta/'comparacion.json', dict(actualizado=cadena.ahora(),
        completadas=len(filas), previstas=len(plan), trayectorias=filas,
        criterio='Comparar indicadores físicos por período y finales; no ordenar por Q con pesos distintos. '
                 'Cada trayectoria recibe su propio estado operativo y salarial. '
                 'Cobertura óptima por quincena no prueba optimalidad conjunta de las dos quincenas. '
                 'Este archivo no selecciona pesos automáticamente.'))
    return len(filas)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--datos-real1', type=Path, default=ROOT/'tests_json/reservas_buceo_real1.json')
    parser.add_argument('--datos-real2', type=Path, default=ROOT/'tests_json/reservas_buceo_real2.json')
    parser.add_argument('--carpeta', type=Path, default=ROOT/'resultados_revision/campana_06_calibracion_encadenada_v77_30min')
    parser.add_argument('--tiempo-total', type=float, default=1800., help='Segundos por quincena, defecto y máximo 1800')
    parser.add_argument('--hilos', type=int, default=4)
    parser.add_argument('--semillas', type=int, nargs='+', default=[1])
    parser.add_argument('--seleccionar', nargs='+', choices=[c['id'] for c in configuraciones()],
                        help='Subconjunto para validar en otra carpeta; omitir para las 25 configuraciones')
    parser.add_argument('--preparar', action='store_true')
    args = parser.parse_args(argv)
    if (not math.isfinite(args.tiempo_total) or not 0 < args.tiempo_total <= 1800
            or args.hilos < 1 or any(s < 0 for s in args.semillas)
            or len(set(args.semillas)) != len(args.semillas)):
        parser.error('Presupuesto entre 0 y 1800 s, hilos positivos y semillas no negativas sin repetir.')
    configs = [c for c in configuraciones() if not args.seleccionar or c['id'] in args.seleccionar]
    plan = [dict(copy.deepcopy(c), semilla=s, ejecucion_id=f"{c['id']}_s{s}")
            for c in configs for s in args.semillas]
    datos1, datos2 = cadena.leer(args.datos_real1), cadena.leer(args.datos_real2)
    modelo.preparar(datos1)
    modelo.preparar(datos2)
    entradas = {}
    for cfg in configs:
        d = copy.deepcopy(datos1)
        for i in d['instructores']:
            i['ingreso_acumulado'] = 0
        d['parametros'] = copy.deepcopy(cfg['parametros'])
        preparado = modelo.preparar(d)
        cadena.construir_segunda_entrada(modelo.generar_entrada_siguiente(preparado, {}), datos2)
        entradas[cfg['id']] = d
    carpeta = args.carpeta.resolve()
    if carpeta.exists() and any(carpeta.iterdir()) and not (carpeta/'protocolo.json').exists():
        raise RuntimeError('La carpeta tiene contenido de otro trabajo; elegir otra.')
    carpeta.mkdir(parents=True, exist_ok=True)
    with (carpeta/'ejecucion.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Esta campaña ya está ejecutándose.') from None
        protocolo = dict(version=modelo.VERSION_MODELO, python=sys.version,
            archivos_sha256={n: cadena.sha(ROOT/n) for n in ARCHIVOS},
            datos_sha256={'real1': cadena.sha(args.datos_real1), 'real2': cadena.sha(args.datos_real2)},
            plan=plan, tiempo_total_por_periodo_s=args.tiempo_total, hilos=args.hilos,
            brecha=.005, brecha_abs=1., segundos_nominales=2*len(plan)*args.tiempo_total,
            reglas=['Cada trayectoria arranca en real1 con saldo cero y la misma demanda.',
                    'Real2 recibe el estado completo de su propia configuración.',
                    'Pesos y semilla constantes entre períodos; no se reutiliza el real1 de otra configuración.',
                    'Gamma varía en bloque conservando proporción 5:3:2; meta=3, lambda_dias=0.',
                    'No se alteran restricciones, pisos declarados ni el coeficiente unitario del mínimo.',
                    'Sensibilidad de una familia a la vez; no cubre todas las interacciones.',
                    'Validación de referencia y candidatas con semillas 1,2,3 a 1800 s; reutilizar semilla 1 si ya se completó con idéntico protocolo.',
                    'No modifica pesos del modelo ni selecciona por Q de funciones distintas.'])
        ruta = carpeta/'protocolo.json'
        if ruta.exists() and cadena.leer(ruta) != protocolo:
            raise RuntimeError('Cambiaron código, datos u opciones: usar otra carpeta.')
        cadena.guardar(ruta, protocolo)
        fuentes = carpeta/'fuentes'; fuentes.mkdir(exist_ok=True)
        for nombre in ARCHIVOS:
            destino = fuentes/nombre
            if destino.exists() and cadena.sha(destino) != protocolo['archivos_sha256'][nombre]:
                raise RuntimeError(f'Copia de código alterada: {destino}')
            if not destino.exists():
                destino.write_bytes((ROOT/nombre).read_bytes())
        for nombre, datos in (('real1_original.json', datos1), ('real2_original.json', datos2)):
            cadena.guardar(carpeta/nombre, datos)
        (carpeta/'entradas').mkdir(exist_ok=True)
        for nombre, datos in entradas.items():
            cadena.guardar(carpeta/'entradas'/f'{nombre}.json', datos)
        print(f'Campaña: {carpeta}\n{len(plan)} trayectorias; {2*len(plan)} resoluciones; '
              f'{protocolo["segundos_nominales"]/3600:.2f} horas nominales de solver.', flush=True)
        if args.preparar:
            if not (carpeta/'estado.json').exists():
                cadena.guardar(carpeta/'estado.json', dict(estado='preparada', pid=None, previstas=len(plan)))
            print('Entradas y configuraciones verificadas. No se ejecutó CPLEX.', flush=True)
            return 0
        inicio = cadena.ahora()
        try:
            for n, cfg in enumerate(plan, 1):
                d = carpeta/cfg['ejecucion_id']; d.mkdir(exist_ok=True)
                cadena.guardar(carpeta/'estado.json', dict(estado='en_curso', pid=os.getpid(),
                    inicio=inicio, actual=cfg['ejecucion_id'], numero=n, previstas=len(plan)))
                cmd = [sys.executable, '-u', str(fuentes/'ejecutar_encadenamiento.py'),
                    '--datos-real1', str(carpeta/'entradas'/f"{cfg['id']}.json"),
                    '--datos-real2', str(carpeta/'real2_original.json'), '--carpeta', str(d),
                    '--tiempo-total', str(args.tiempo_total), '--hilos', str(args.hilos),
                    '--semilla', str(cfg['semilla'])]
                print(f"[{n}/{len(plan)}] {cfg['ejecucion_id']}", flush=True)
                with (d/'consola_cadena.log').open('a') as log:
                    subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
                terminadas = resumen(carpeta, plan)
                print(f'Trayectorias completadas y auditadas: {terminadas}/{len(plan)}', flush=True)
            cadena.guardar(carpeta/'estado.json', dict(estado='completada', pid=None,
                inicio=inicio, fin=cadena.ahora(), trayectorias=len(plan), resoluciones=2*len(plan),
                auditoria='satisfactoria'))
        except (Exception, KeyboardInterrupt) as exc:
            cadena.guardar(carpeta/'estado.json', dict(estado='interrumpida' if isinstance(exc, KeyboardInterrupt)
                else 'error', pid=None, inicio=inicio, detalle=str(exc)))
            raise
    print('Campaña terminada. Comparar resultados antes de elegir pesos.', flush=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        sys.exit(1)
