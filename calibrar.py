#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experimentos de ablación y sensibilidad sobre una entrada fija.

No modifica la formulación. Para cada configuración crea un bloque
'parametros', ejecuta el modelo en un proceso independiente, guarda el reporte
y resume indicadores comparables. Las corridas pueden reanudarse.

Uso (no requiere CPLEX):
    python calibrar.py --accion preparar
    python calibrar.py --accion resumen

Uso (requiere docplex y cplex):
    python calibrar.py --accion ejecutar --fase ablacion
    python calibrar.py --accion ejecutar --fase sensibilidad
"""
from __future__ import annotations
import argparse
import csv
import importlib.util
import json
import math
import os
import subprocess
import sys
import time
import traceback
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATOS = ROOT / 'reservas_65.json'
REFERENCIA = ROOT / 'reporte_referencia.json'
MODELO = ROOT / 'modelo_buceo_cplex.py'
CARPETA_RESULTADOS = ROOT / 'resultados'

sys.path.insert(0, str(ROOT))
import modelo_buceo_cplex as modelo


def guardar(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def cargar(path: Path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def csv_guardar(path: Path, rows: list[dict]):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def parametros_base():
    return dict(
        # Control histórico: 0,40 ya es el contraste alto de este diseño.
        rho=0.20,
        gamma=deepcopy(modelo.GAMMA),
        alpha=modelo.ALPHA,
        beta=modelo.BETA_FRAGMENTACION,
        eta=modelo.ETA,
        kappa=modelo.KAPPA_JORNADAS,
        lambda_dias=modelo.LAMBDA_DIAS,
        lambda_ingresos=modelo.LAMBDA_INGRESOS,
        mu=modelo.MU_MENTORIA,
        meta_mentoria=modelo.META_MENTORIA,
    )


def configuraciones():
    """22 configuraciones: 1 control, 9 ablaciones y 12 sensibilidades."""
    base=parametros_base()
    all_cfg=[]

    def incluir(nombre, fase, cambios=None, descripcion=''):
        par=deepcopy(base)
        par.update(deepcopy(cambios or {}))
        all_cfg.append(dict(id=nombre, fase=fase, descripcion=descripcion, parametros=par))

    incluir('C00_base', 'control', descripcion='Referencia: coeficientes por defecto del modelo')
    quitar = ('rho','alpha','beta','kappa','lambda_dias','lambda_ingresos','eta')
    for nom in quitar:
        incluir(f'A_{nom}_0', 'ablacion', {nom:0.0}, f'Eliminar efecto {nom}')
    incluir('A_gamma_0', 'ablacion', {'gamma':{c:0.0 for c in modelo.CATEGORIAS}},
            'Sin recompensa por participar')
    incluir('A_jerarquia_0', 'ablacion', {'lambda_dias':0.0,'lambda_ingresos':0.0},
            'Sin prioridades SS frente a Initial')
    niveles = {
        'rho': (0.10,0.40),
        'alpha': (200.0,800.0),
        'beta': (600.0,2400.0),
        'kappa': (300.0,900.0),
        'lambda_dias': (600.0,2400.0),
        'lambda_ingresos': (0.50,2.00),
    }
    for nom, (bajo,alto) in niveles.items():
        incluir(f'S_{nom}_bajo','sensibilidad',{nom:bajo},f'Sensibilidad: {nom} bajo')
        incluir(f'S_{nom}_alto','sensibilidad',{nom:alto},f'Sensibilidad: {nom} alto')
    assert len(all_cfg)==22, len(all_cfg)
    return all_cfg


def asig_referencia(ref):
    return {i:[(r['grupo'],r['alumnos']) for r in info['asignaciones']]
            for i,info in ref['instructores'].items()}


def metricas(ev):
    """Indicadores independientes del valor total de Q (que cambia de escala)."""
    return dict(
        cobertura=ev['N'], alumnos=ev['alumnos_atendidos'],
        ingreso_minimo=round(ev['R_min_global'],4),
        dispersion=round(ev['V'],4),
        jornadas=ev['T'],
        desventaja_dias=ev['s_D'], desventaja_ingresos=round(ev['s_R'],4),
        mentoria=ev['M'], fragmentacion=round(ev['F'],6),
        deficit_ingreso=round(ev['Def'],4),
        participantes=sum(ev['phi'].values()),
        ingreso_min_SS=round(ev['R_min'].get('SemiSenior',0),4),
        ingreso_max_I=round(ev['R_max'].get('Initial',0),4),
    )


def verificar_entrada():
    datos = cargar(DATOS)
    p = modelo.preparar(datos)
    assert len(p['I'])==14 and len(p['G'])==65 and len(p['H'])==37
    assert sum(p['n'].values())==161 and p['Pi']==276100.0
    assert p["par"]["piso_tipo"] == "general" and p["par"]["L"] == 15000
    ref = cargar(REFERENCIA)
    ev = modelo.evaluar_plan(p, asig_referencia(ref))
    if ev['errores']:
        raise ValueError('La planificación de referencia no pasa la verificación: '+repr(ev['errores']))
    assert ev['N']==65 and ev['T']==130 and ev['s_D']==0 and ev['s_R']==0
    assert ev['Def']==0 and ev['R_min_global']==15960
    return datos,ref,ev


def preparar():
    datos,ref,ev=verificar_entrada()
    config=configuraciones()
    guardar(ROOT/'configuraciones.json', config)
    fijo=[]
    assignments=asig_referencia(ref)
    for c in config:
        p=modelo.preparar(datos, c['parametros'])
        e=modelo.evaluar_plan(p, assignments)
        if e['errores']:
            raise ValueError(f"Plan de referencia inválido para {c['id']}: {e['errores']}")
        fijo.append(dict(
            id=c['id'],fase=c['fase'],descripcion=c['descripcion'],
            **metricas(e),
            Q_solo_plan_fijo=round(e['Q'],4),
            comentario='NO es resultado optimizado; solo reevaluación de la MISMA asignación',
        ))
    csv_guardar(ROOT/'referencia_fija_22_configuraciones.csv',fijo)
    guardar(ROOT/'referencia_con_piso_15000.json',{
        'nota':'Verificación matemática de un plan existente, no corrida nueva del solver',
        'piso_input_nuevo':15000,
        'piso_reporte_anterior':ref.get('parametros',{}).get('L'),
        'metricas':metricas(ev),
        'Q_con_coeficientes_base':ev['Q'],
        'verificacion_errores':ev['errores'],
        'brecha_cplex_reporte_previo':ref['resolucion']['etapas'][-1].get('brecha_relativa'),
    })
    print('Entrada validada: 14 instructores, 65 reservas, 161 alumnos, 37 sesiones.')
    print('Piso de ingresos Initial: 15.000; el reporte previo usaba:',ref['parametros']['L'])
    print('Referencia factible: 65 cubiertas; Rmin:',ev['R_min_global'],
          'T:',ev['T'],'s_D:',ev['s_D'],'s_R:',ev['s_R'])
    print('Listas preparadas:',len(config),'configuraciones (control 1, ablación 9, sensibilidad 12)')
    print('Archivos: configuraciones.json, referencia_fija_22_configuraciones.csv')
    return config


def lista_fase(fase):
    todas=configuraciones()
    if fase=='todas':
        return todas
    return [c for c in todas if c['fase'] in ('control',fase)]


def procesar_reporte(rep):
    ver=rep.get('verificacion',{})
    ok=ver.get('ok',False)
    r=rep.get('resolucion',{})
    etapas=r.get('etapas',[])
    segunda=next((x for x in etapas if x.get('etapa')=='2_calidad'),{})
    met=rep.get('indicadores',{})
    j=rep.get('jerarquia_semisenior_initial',{})
    c=rep.get('por_categoria',{})
    return {
        'plan_valido':int(bool(ok)),
        'optimo_reportado':int(bool(rep.get('optimo',False))),
        'cobertura_probada':int(bool(rep.get('cobertura_probada',False))),
        'brecha_real_etapa2':segunda.get('brecha_relativa'),
        'tiempo_etapa2_s':segunda.get('tiempo_s'),  # Tiempo informado por CPLEX.
        'tiempo_monotono_etapa2_s':segunda.get('tiempo_monotono_s'),
        'tiempo_cplex_etapa2_s':segunda.get('tiempo_cplex_s',segunda.get('tiempo_s')),
        'revision_tiempo_etapa2':segunda.get('revision_tiempo_recomendada'),
        'tolerancia_calidad_alcanzada':segunda.get('tolerancia_alcanzada',segunda.get('optimo')),
        'optimo_exacto_calidad_segun_solver':segunda.get('optimo_exacto_segun_solver'),
        'estado_etapa2':segunda.get('estado',''),
        'huella_plan':r.get('huella_plan',''),
        'cobertura':met.get('N'),
        'alumnos':rep.get('alumnos_atendidos'),
        'ingreso_minimo':met.get('R_min_global'),
        'criterio_equidad':rep.get('criterio_equidad','ingresos_nuevos'),
        'ingreso_minimo_nuevo':rep.get('ingreso_minimo_nuevas_reservas',met.get('R_min_global')),
        'mejora_minimo_acumulado':rep.get('equidad_acumulada',{}).get('mejora_minimo'),
        'dispersion':met.get('V'),
        'jornadas':met.get('T'),
        'desventaja_dias':met.get('s_D'),
        'desventaja_ingresos':met.get('s_R'),
        'mentoria':met.get('M'),
        'deficit_mentoria':met.get('U'),
        'initial_cumplen_meta':sum(v.get('cumple_meta',False) for v in rep.get('mentoria_individual',{}).values()),
        **{f'mentoria_{i}_{k}':valor
           for i,v in rep.get('mentoria_individual',{}).items()
           for k,valor in [('dias',len(v['dias_mentoria_nueva_quincena'])),
                           ('deficit',v.get('deficit_dias')),('proporcion',v.get('proporcion_mentoria_nueva'))]},
        'fragmentacion':met.get('F'),
        'deficit_ingreso':met.get('Def'),
        'participantes':rep.get('instructores_con_reservas_nuevas'),
        'ingreso_min_SS':c.get('SemiSenior',{}).get('minimo'),
        'ingreso_max_I':c.get('Initial',{}).get('maximo'),
        'Q_solo_para_auditoria':met.get('Q'),
        'promedio_S':c.get('Senior',{}).get('promedio'),
        'promedio_SS':c.get('SemiSenior',{}).get('promedio'),
        'promedio_I':c.get('Initial',{}).get('promedio'),
        'max_dias_I_14':j.get('max_dias_initial_quincena'),
        'min_dias_SS_14':j.get('min_dias_semisenior_quincena'),
    }


def resumen(perfil='exploratorio'):
    carpeta_perfil=CARPETA_RESULTADOS/perfil
    rows=[]
    for c in configuraciones():
        d=carpeta_perfil/c['id']
        repfile=d/'reporte.json'
        ejecfile=d/'ejecucion.json'
        if not repfile.exists():
            continue
        try:
            rep=cargar(repfile)
            ejec=cargar(ejecfile) if ejecfile.exists() else {}
            out=dict(id=c['id'],fase=c['fase'],descripcion=c['descripcion'],
                     **{'peso_'+k: v for k,v in c['parametros'].items() if k != 'gamma'},
                     **{'peso_gamma_'+k: v for k,v in c['parametros']['gamma'].items()},
                     retorno_proceso=ejec.get('retorno_proceso'),
                     duracion_total_s=ejec.get('duracion_total_s'),
                     **procesar_reporte(rep))
            rows.append(out)
        except Exception as e:
            print('AVISO: no se pudo resumir',repfile, str(e),file=sys.stderr)
    if rows:
        base=next((r for r in rows if r['id']=='C00_base' and r['plan_valido']),None)
        if base:
            for r in rows:
                for k in ('ingreso_minimo','dispersion','jornadas','desventaja_dias',
                          'desventaja_ingresos','mentoria','fragmentacion','deficit_ingreso'):
                    r['delta_'+k]=round(float(r[k])-float(base[k]),4) if r.get(k) is not None else None
    csv_guardar(ROOT/f'resultados_comparativos_{perfil}.csv',rows)
    if not rows:
        print('No hay nuevas soluciones CPLEX. Ejecutá --accion ejecutar cuando tengas CPLEX instalado.')
        return
    ok=[r for r in rows if r['plan_valido']]
    print(f'Resultados obtenidos: {len(rows)}; soluciones verificadas: {len(ok)}')
    print('Tabla generada:',ROOT/f'resultados_comparativos_{perfil}.csv')
    print('IMPORTANTE: NO ordenar escenarios por Q; cada uno tiene otros pesos.')
    print('La brecha declarada no asegura calidad relativa de cada indicador.')


def ejecutar(args):
    preparar()
    if not importlib.util.find_spec('cplex') or not importlib.util.find_spec('docplex'):
        raise RuntimeError('Este entorno no tiene docplex y cplex. Instalá ambos antes de ejecutar el MILP.')
    escogidos=lista_fase(args.fase)
    if args.hasta is not None:
        escogidos=escogidos[:args.hasta]
    print(f'{len(escogidos)} corridas; cada una tendrá {args.tiempo_limite:g} s máximo por etapa',flush=True)
    carpeta_perfil=CARPETA_RESULTADOS/args.perfil
    carpeta_perfil.mkdir(parents=True,exist_ok=True)
    for idx,c in enumerate(escogidos,1):
        carpeta=carpeta_perfil/c['id']
        carpeta.mkdir(parents=True, exist_ok=True)
        reporte=carpeta/'reporte.json'
        ejecucion=carpeta/'ejecucion.json'
        previo=None
        if reporte.exists():
            try:
                previo=cargar(reporte)
            except Exception:
                pass
        if previo is not None and previo.get('verificacion',{}).get('ok') and not args.forzar:
            print(f'[{idx}/{len(escogidos)}] OMITIDA {c["id"]}: solución verificada previa; usar --forzar para repetir',flush=True)
            continue
        guardar(carpeta/'parametros.json',c['parametros'])
        cmd=[sys.executable,'-u',str(MODELO),
             '--datos',str(DATOS),
             '--parametros',str(carpeta/'parametros.json'),
             '--salida-reporte',str(reporte),
             '--salida-siguiente',str(carpeta/'siguiente.json'),
             '--modo','etapas','--sin-desempate',
             '--tiempo-limite',str(args.tiempo_limite),
             '--brecha',str(args.brecha),
             '--brecha-abs',str(args.brecha_abs),
             '--hilos',str(args.hilos),
             '--semilla',str(args.semilla)]
        if args.log_cplex:
            cmd.append('--log')
        print(f'[{idx}/{len(escogidos)}] Resolviendo: {c["id"]}',flush=True)
        start=time.monotonic()
        with (carpeta/'consola.log').open('w',encoding='utf8') as salida:
            salida.write(' '.join(cmd)+'\n\n')
            salida.flush()
            # Las corridas se ejecutan de a una para no compartir la CPU entre instancias de CPLEX.
            process=subprocess.run(cmd,cwd=str(ROOT),stdout=salida,stderr=subprocess.STDOUT)
        elapsed=time.monotonic()-start
        guardar(ejecucion,{'id':c['id'],'retorno_proceso':process.returncode,
                            'duracion_total_s':round(elapsed,2),
                            'comando':cmd,
                            'nota':'Retorno 2 puede significar solucion verificada pero no demostrada optima'})
        if reporte.exists():
            rep=cargar(reporte)
            ok=bool(rep.get('verificacion',{}).get('ok'))
            n=rep.get('indicadores',{}).get('N')
            brecha=next((x.get('brecha_relativa') for x in rep.get('resolucion',{}).get('etapas',[])
                         if x.get('etapa')=='2_calidad'),None)
            print(f'    -> verificada={ok}, cubiertas={n}, brecha={brecha}, tiempo={elapsed:.1f}s',flush=True)
        else:
            ok=False
            print(f'    -> sin reporte, retorno={process.returncode}; revisar consola.log',flush=True)
        if process.returncode not in (0,2) or not ok:
            ruta_log=carpeta/'consola.log'
            if ruta_log.exists():
                # Limitar el contenido mostrado; el log completo queda en su carpeta.
                ultimas=ruta_log.read_text(encoding='utf-8',errors='replace').splitlines()[-22:]
                print(f'    -> ERROR en {c["id"]}; últimas líneas de {ruta_log}:', flush=True)
                print('\n'.join('       '+linea for linea in ultimas),flush=True)
            print(f'    -> No se modifica ninguna corrida anterior. ',flush=True)
        resumen(args.perfil)
    resumen(args.perfil)


def diagnostico(perfil='exploratorio'):
    """Valida entradas y muestra qué experimentos faltan SIN iniciar CPLEX."""
    print('--- Diagnóstico de calibración ---',flush=True)
    print('Python:',sys.executable,flush=True)
    print('Carpeta del ejecutor:',ROOT,flush=True)
    preparar()
    print('CPLEX disponible:', bool(importlib.util.find_spec('cplex')),
          'DOcplex disponible:', bool(importlib.util.find_spec('docplex')),flush=True)
    pendientes=[]
    correctos=[]
    for c in configuraciones():
        ruta=CARPETA_RESULTADOS/perfil/c['id']
        reporte=ruta/'reporte.json'
        try:
            if reporte.exists() and cargar(reporte).get('verificacion',{}).get('ok'):
                correctos.append(c['id'])
                continue
        except (OSError,ValueError,json.JSONDecodeError) as exc:
            print(f'AVISO: reporte ilegible {reporte}: {exc}',flush=True)
        pendientes.append(c['id'])
    print(f'Verificadas: {len(correctos)} / 22',flush=True)
    print(f'Pendientes ({len(pendientes)}): '+', '.join(pendientes),flush=True)
    for id_exp in pendientes:
        log=CARPETA_RESULTADOS/perfil/id_exp/'consola.log'
        if log.exists():
            lineas=log.read_text(encoding='utf-8',errors='replace').splitlines()
            print(f'--- Últimas 15 líneas de {id_exp}/consola.log ---',flush=True)
            print('\n'.join(lineas[-15:]),flush=True)
    return pendientes


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--accion', choices=['preparar','ejecutar','resumen','diagnostico'], default='preparar')
    parser.add_argument('--perfil',default='exploratorio',
                        help='Carpeta independiente de resultados (p.ej., exploratorio o final)')
    parser.add_argument('--fase', choices=['ablacion','sensibilidad','todas'],default='ablacion')
    parser.add_argument('--tiempo-limite',type=float,default=180.0,
                        help='Segundos POR ETAPA. Por ejemplo 180 (la etapa 1 suele ser corta).')
    parser.add_argument('--brecha',type=float,default=0.02)
    parser.add_argument('--brecha-abs',type=float,default=200.0)
    parser.add_argument('--hilos',type=int,default=4)
    parser.add_argument('--semilla',type=int,default=1)
    parser.add_argument('--hasta',type=int,default=None,
                        help='Limitar corridas, útil para una prueba inicial: --hasta 2')
    parser.add_argument('--forzar',action='store_true',help='Repetir experimentos existentes')
    parser.add_argument('--log-cplex',action='store_true',help='Incluir logs detallados de CPLEX')
    args=parser.parse_args(argv)
    if args.hilos<1 or args.tiempo_limite<=0 or args.brecha<0 or args.brecha_abs<0:
        parser.error('hilos>=1, tiempo-limite>0, brechas>=0')
    if not args.perfil.replace('_','').replace('-','').isalnum():
        parser.error('--perfil solo admite letras, dígitos, guiones y guiones bajos')
    if args.hasta is not None and args.hasta < 1:
        parser.error('--hasta debe ser >=1')
    try:
        if args.accion=='preparar':
            preparar()
        elif args.accion=='ejecutar':
            ejecutar(args)
        elif args.accion=='diagnostico':
            diagnostico(args.perfil)
        else:
            resumen(args.perfil)
    except Exception as e:
        print(f'ERROR: {type(e).__name__}: {e}',file=sys.stderr)
        print('Rastreo completo del error (última línea identifica el origen):',file=sys.stderr)
        traceback.print_exc()
        return 1
    return 0


if __name__=='__main__':
    sys.exit(main())
