#!/usr/bin/env python3
"""Evalúa real1 → real2 → real3 → real4 con pesos fijos y continuidad auditada.

Preparar: python ejecutar_evaluacion_final.py --preparar
Ejecutar o reanudar: caffeinate -i python -u ejecutar_evaluacion_final.py
"""
import argparse
import copy
import fcntl
import math
import os
from pathlib import Path
import subprocess
import sys

import ejecutar_encadenamiento as cadena
import modelo_buceo_cplex as modelo

ROOT = Path(__file__).resolve().parent
ARCHIVOS = ('modelo_buceo_cplex.py', 'ejecutar_encadenamiento.py',
            'ejecutar_evaluacion_final.py')


def continuar_con_fuentes_archivadas(args):
    """Reanuda una campaña existente con SU código, sin alterar su protocolo."""
    carpeta = args.carpeta.resolve()
    f = carpeta/'protocolo.json'
    if not f.exists():
        return None
    protocolo = cadena.leer(f)
    fuentes = protocolo['archivos_sha256']
    if all(cadena.sha(ROOT/n) == h for n, h in fuentes.items()):
        return None
    separado = args.instructores is not None
    archivos = args.reservas if separado else args.datos
    coinciden = (
        protocolo.get('formato_entrada', 'integrado') == ('separado' if separado else 'integrado')
        and protocolo['datos_sha256'] == {f'real{n}': cadena.sha(f) for n, f in enumerate(archivos, 1)}
        and protocolo['perfil_sha256'] == cadena.sha(args.parametros)
        and protocolo['semilla'] == args.semilla and protocolo['hilos'] == args.hilos
        and protocolo['tiempo_total_por_periodo_s'] == args.tiempo_total)
    if separado:
        coinciden = coinciden and protocolo.get('instructores_sha256') == cadena.sha(args.instructores)
    if not coinciden:
        raise RuntimeError('Cambiaron código, datos, perfil u opciones: usar una carpeta nueva.')
    for n, h in fuentes.items():
        if cadena.sha(carpeta/'fuentes'/n) != h:
            raise RuntimeError(f'La copia archivada de {n} no coincide con el protocolo.')
    cmd = [sys.executable, '-u', str(carpeta/'fuentes/ejecutar_evaluacion_final.py'),
           '--carpeta', str(carpeta), '--parametros', str(args.parametros.resolve()),
           '--hilos', str(args.hilos), '--semilla', str(args.semilla)]
    # El valor por defecto histórico se serializa como entero; no convertirlo
    # a 1800.0 al reenviar y cambiar así la huella de un protocolo idéntico.
    presupuesto = protocolo['tiempo_total_por_periodo_s']
    if not (type(presupuesto) is int and presupuesto == 1800):
        cmd += ['--tiempo-total', str(presupuesto)]
    if separado:
        cmd += ['--instructores', str(args.instructores.resolve()), '--reservas']
    else:
        cmd += ['--datos']
    cmd += [str(f.resolve()) for f in archivos]
    if args.preparar:
        cmd.append('--preparar')
    print('La campaña conserva sus fuentes archivadas; se continúa con ese código.', flush=True)
    return subprocess.run(cmd).returncode


def conservar_bytes(destino, contenido):
    if destino.exists():
        if destino.read_bytes() != contenido:
            raise RuntimeError(f'Cambió un archivo de la evaluación: {destino}. Usar otra carpeta.')
    else:
        destino.write_bytes(contenido)


def verificar_periodo(reporte, parametros, args, anterior=None):
    for k, v in parametros.items():
        if reporte['parametros'][k] != v:
            raise RuntimeError(f'El período no conserva el parámetro {k}.')
    solver = reporte['resolucion']['solver']
    for k, v in [('semilla', args.semilla), ('hilos', args.hilos),
                 ('tiempo_total_s', args.tiempo_total)]:
        if solver[k] != v:
            raise RuntimeError(f'El período no conserva la opción {k}.')
    for i, v in reporte['instructores'].items():
        esperado = anterior['instructores'][i]['ingreso_acumulado'] if anterior else 0
        if v['ingreso_acumulado_anterior'] != esperado:
            raise RuntimeError(f'El saldo no se trasladó correctamente: {i}.')


def resumir(reportes, parametros):
    periodos = []
    for n, r in enumerate(reportes, 1):
        periodos.append(dict(
            periodo=n, indicadores=r['indicadores'],
            minimo_nuevo=r['ingreso_minimo_nuevas_reservas'],
            equidad=r['equidad_acumulada'], mentoria=r['mentoria_individual'],
            jerarquia=r['jerarquia_semisenior_initial'],
            cobertura_probada=r['cobertura_probada'], alumnos=r['alumnos_atendidos'],
            pendientes=r['reservas_pendientes'], resolucion=r['resolucion'],
            por_categoria_nuevos=r['por_categoria'],
            por_categoria_acumulado=r['por_categoria_acumulado'],
            participacion=sum(v['ingresos_nuevos'] > 0 for v in r['instructores'].values())))
    instructores = {}
    for i, v in reportes[-1]['instructores'].items():
        ingresos = [r['instructores'][i]['ingresos_nuevos'] for r in reportes]
        if not math.isclose(sum(ingresos), v['ingreso_acumulado'], rel_tol=0, abs_tol=.001):
            raise RuntimeError(f'Acumulación incorrecta o ingreso reconocido dos veces: {i}.')
        instructores[i] = dict(categoria=v['categoria'],
            **{f'ingreso_periodo_{n}': valor for n, valor in enumerate(ingresos, 1)},
            acumulado=v['ingreso_acumulado'])
    etapas_calidad = [e for r in reportes for e in r['resolucion']['etapas']
                      if e['etapa'] == '2_calidad']
    incidencias = [dict(periodo=n, etapa=e['etapa'], diferencia_s=e['diferencia_tiempos_s'])
                  for n, r in enumerate(reportes, 1) for e in r['resolucion']['etapas']
                  if e.get('revision_tiempo_recomendada')]
    total = dict(
        reservas_cubiertas=sum(r['indicadores']['N'] for r in reportes),
        alumnos_atendidos=sum(r['alumnos_atendidos'] for r in reportes),
        cobertura_probada_todos=all(r['cobertura_probada'] for r in reportes),
        minimo_acumulado_final=reportes[-1]['indicadores']['E'],
        dispersion_acumulada_final=reportes[-1]['indicadores']['V'],
        calidad_en_tolerancia=sum(bool(e['tolerancia_alcanzada']) for e in etapas_calidad))
    for k in ('T', 'M', 'F', 'U', 'Def', 's_R'):
        total[k + '_total'] = sum(r['indicadores'][k] for r in reportes)
    return dict(version=modelo.VERSION_MODELO, completa=len(reportes) == 4,
        periodos_completados=len(reportes), parametros=parametros, periodos=periodos,
        instructores=instructores, trayectoria=total, incidencias_reloj=incidencias,
        comparacion_sin_incidencias_de_reloj=not incidencias,
        nota='Pesos fijos: real1 y real2 fueron datos de desarrollo; real3 y real4 aportan demandas adicionales. '
             'La cobertura máxima por quincena es condicional al estado recibido, no óptima conjunta. '
             'T y M incluyen extensiones de reservas nuevas; M cuenta días-sesión, no días individuales sumados. '
             'No reconstruye operación real observada ni demuestra generalización con cuatro períodos.')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--datos', nargs=4, type=Path, metavar=('REAL1', 'REAL2', 'REAL3', 'REAL4'),
                   help='Cuatro JSON con instructores y reservas en un mismo archivo')
    p.add_argument('--instructores', type=Path, help='Estado inicial del plantel, en un archivo separado')
    p.add_argument('--reservas', nargs=4, type=Path, metavar=('REAL1', 'REAL2', 'REAL3', 'REAL4'),
                   help='Cuatro archivos de reservas, sin bloque de instructores')
    p.add_argument('--parametros', type=Path, default=ROOT/'parametros_evaluacion_final.json')
    p.add_argument('--carpeta', type=Path)
    p.add_argument('--tiempo-total', type=float, default=1800)
    p.add_argument('--hilos', type=int, default=4)
    p.add_argument('--semilla', type=int, default=1)
    p.add_argument('--preparar', action='store_true')
    args = p.parse_args(argv)
    if (not math.isfinite(args.tiempo_total) or not 0 < args.tiempo_total <= 1800
            or args.hilos < 1 or args.semilla < 0):
        p.error('Usar 0 < tiempo-total <= 1800, hilos >= 1 y semilla >= 0.')
    separado = args.instructores is not None or args.reservas is not None
    if separado and (args.datos or args.instructores is None or args.reservas is None):
        p.error('Usá --datos, o bien --instructores y --reservas juntos.')
    if not separado and args.datos is None:
        args.datos = [ROOT/f'tests_json/reservas_buceo_real{n}.json' for n in range(1, 5)]
    if args.carpeta is None:
        nombre = 'evaluacion_archivos_separados' if separado else 'campana_08_evaluacion_final'
        args.carpeta = ROOT/'resultados_revision'/nombre
    retorno_archivado = continuar_con_fuentes_archivadas(args)
    if retorno_archivado is not None:
        return retorno_archivado

    archivos_demanda = args.reservas if separado else args.datos
    demandas = [cadena.leer(f) for f in archivos_demanda]
    estado_inicial = cadena.leer(args.instructores) if separado else None
    datos = ([modelo.combinar_estado_y_reservas(estado_inicial, d) for d in demandas]
             if separado else demandas)
    perfil = cadena.leer(args.parametros)
    plantel = None
    for n, d in enumerate(datos, 1):
        modelo.preparar(d, parametros=perfil)
        actual = {str(i['id']): i['categoria'] for i in d['instructores']}
        if plantel is not None and actual != plantel:
            raise ValueError(f'real{n}: el experimento requiere los mismos instructores y categorías.')
        plantel = actual
    inicio = copy.deepcopy(datos[0])
    for i in inicio['instructores']:
        i['ingreso_acumulado'] = 0
    preparado = modelo.preparar(inicio, parametros=perfil)
    parametros = {k: copy.deepcopy(preparado['par'][k]) for k in sorted(modelo.CLAVES_PARAMETROS)}
    inicio['parametros'] = parametros
    carpeta = args.carpeta.resolve()
    carpeta.mkdir(parents=True, exist_ok=True)

    with (carpeta/'ejecucion.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Esta evaluación ya está ejecutándose.')
        protocolo = dict(version=modelo.VERSION_MODELO, python=sys.version,
            formato_entrada='separado' if separado else 'integrado',
            archivos_sha256={n: cadena.sha(ROOT/n) for n in ARCHIVOS},
            datos_sha256={f'real{n}': cadena.sha(f) for n, f in enumerate(archivos_demanda, 1)},
            perfil_sha256=cadena.sha(args.parametros), parametros=parametros,
            semilla=args.semilla, hilos=args.hilos, tiempo_total_por_periodo_s=args.tiempo_total,
            presupuesto_nominal_total_s=4*args.tiempo_total, brecha=.005, brecha_abs=1,
            modo='etapas', desempate=False,
            reglas=['Saldo inicial real1=0; reconocimiento completo al aceptar cada reserva, una sola vez.',
                    ('Cada período aporta reservas y piso; el estado completo del plantel procede de la salida anterior.'
                     if separado else 'Cada período siguiente aporta demanda, piso e indisponibilidades.'),
                    'Historial, trabajo, descansos y saldos se heredan del resultado anterior de esta secuencia.',
                    'Mismo plantel, categorías, pesos, semilla y presupuesto en las cuatro quincenas.',
                    'Real3 y real4 no intervienen en la elección de pesos.',
                    'Una incidencia de reloj se informa; no se afirma comparabilidad temporal si existe.'])
        if separado:
            protocolo['instructores_sha256'] = cadena.sha(args.instructores)
        archivo_protocolo = carpeta/'protocolo.json'
        if archivo_protocolo.exists() and cadena.leer(archivo_protocolo) != protocolo:
            raise RuntimeError('Cambiaron código, datos, perfil u opciones: usar una carpeta nueva.')
        cadena.guardar(archivo_protocolo, protocolo)
        fuentes = carpeta/'fuentes'
        fuentes.mkdir(exist_ok=True)
        for nombre in ARCHIVOS:
            conservar_bytes(fuentes/nombre, (ROOT/nombre).read_bytes())
        conservar_bytes(carpeta/'modelo_utilizado.py', (ROOT/'modelo_buceo_cplex.py').read_bytes())
        conservar_bytes(carpeta/'parametros_utilizados.json', args.parametros.read_bytes())
        if separado:
            conservar_bytes(carpeta/'instructores_original.json', args.instructores.read_bytes())
        for n, f in enumerate(archivos_demanda, 1):
            conservar_bytes(carpeta/f'real{n}_original.json', f.read_bytes())
        primero = carpeta/'periodo_1'
        primero.mkdir(exist_ok=True)
        if (primero/'entrada.json').exists() and cadena.leer(primero/'entrada.json') != inicio:
            raise RuntimeError('Cambió la entrada inicial de la evaluación.')
        cadena.guardar(primero/'entrada.json', inicio)
        print('Evaluación de cuatro quincenas:', carpeta, flush=True)
        print(f'Pesos fijos; rho={parametros["rho"]}; {args.tiempo_total:g} s por período; '
              f'{args.hilos} hilos; semilla {args.semilla}.', flush=True)
        if args.preparar:
            if not (carpeta/'estado.json').exists():
                cadena.guardar(carpeta/'estado.json', dict(estado='preparada', pid=None,
                    periodos_totales=4, periodos_completados=0, fecha=cadena.ahora()))
            print('Preparada. No se ejecutó CPLEX. Las entradas 2–4 se construirán con la salida anterior.', flush=True)
            return 0

        comienzo = cadena.ahora()
        reportes = []
        siguiente = None
        try:
            for n, demanda in enumerate(demandas, 1):
                entrada = inicio
                if n > 1:
                    if separado:
                        entrada = modelo.combinar_estado_y_reservas(siguiente, demanda)
                        entrada['parametros'] = copy.deepcopy(parametros)
                        cambios = {'plantel': 'Se toma íntegro de la salida anterior.'}
                    else:
                        entrada, cambios = cadena.construir_segunda_entrada(
                            siguiente, demanda, nombre_demanda=f'real{n}')
                    cadena.guardar(carpeta/f'construccion_real{n}.json', dict(cambios=cambios,
                        origen_saldos=f'periodo_{n-1}/siguiente.json',
                        origen_demanda=f'real{n}_original.json',
                        siguiente_anterior_sha256=cadena.sha(carpeta/f'periodo_{n-1}/siguiente.json')))
                cadena.guardar(carpeta/'estado.json', dict(estado='en_curso', pid=os.getpid(),
                    inicio=comienzo, actualizado=cadena.ahora(), periodo=n,
                    periodos_completados=len(reportes), periodos_totales=4))
                if separado:
                    directorio = carpeta/f'periodo_{n}'
                    directorio.mkdir(exist_ok=True)
                    estado, reservas = modelo.separar_datos(entrada)
                    cadena.guardar(directorio/'instructores_entrada.json', estado)
                    cadena.guardar(directorio/'reservas.json', reservas)
                r, siguiente = cadena.ejecutar_periodo(carpeta, f'periodo_{n}', entrada, args)
                verificar_periodo(r, parametros, args, reportes[-1] if reportes else None)
                if separado:
                    cadena.guardar(carpeta/f'periodo_{n}/instructores_siguiente.json',
                                   {'instructores': siguiente['instructores']})
                reportes.append(r)
                cadena.guardar(carpeta/'resultados_parciales.json', resumir(reportes, parametros))
            resumen = resumir(reportes, parametros)
            resumen['fuentes_sha256'] = {
                str(f.relative_to(carpeta)): cadena.sha(f)
                for n in range(1, 5) for f in (carpeta/f'periodo_{n}').glob('*.json')}
            cadena.guardar(carpeta/'resultados_auditados.json', resumen)
            cadena.guardar(carpeta/'estado.json', dict(estado='completada', pid=None,
                inicio=comienzo, fin=cadena.ahora(), periodos_totales=4, periodos_completados=4,
                auditoria='satisfactoria',
                requiere_revision_reloj=bool(resumen['incidencias_reloj'])))
        except (Exception, KeyboardInterrupt) as exc:
            cadena.guardar(carpeta/'estado.json', dict(
                estado='error' if isinstance(exc, Exception) else 'interrumpida', pid=None,
                inicio=comienzo, actualizado=cadena.ahora(), periodos_completados=len(reportes),
                periodos_totales=4, detalle=str(exc)))
            raise
        print('Cuatro períodos completados y auditados:', carpeta/'resultados_auditados.json', flush=True)
        if resumen['incidencias_reloj']:
            print('ATENCIÓN: revisar las incidencias de reloj antes de interpretar los tiempos.', flush=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        sys.exit(1)
