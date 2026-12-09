#!/usr/bin/env python3
"""Evalúa preferencias del modelo vigente en una entrada fija, con presupuesto total por corrida."""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime

from calibrar import configuraciones, parametros_base, procesar_reporte, csv_guardar
import modelo_buceo_cplex as modelo

ROOT = Path(__file__).resolve().parent
MODELO = ROOT / 'modelo_buceo_cplex.py'


def guardar(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def experimentos(tiempo_exploracion=600.0, tiempo_total=1800.0,
                 diseno='completo', meta_mentoria=modelo.META_MENTORIA):
    if diseno == 'validacion-mentoria':
        # mu=100 es el menor peso positivo que cumplió en ambas entradas;
        # 400 se conserva como contraste. No se eligen pesos automáticamente.
        base = dict(parametros_base(), meta_mentoria=meta_mentoria)
        filas = [dict(id=f'estabilidad_mu_{mu}_s{s}', fase='estabilidad',
                      parametros=dict(base, mu=float(mu)), semilla=s,
                      tiempo_total_s=tiempo_exploracion)
                 for mu in (100,400) for s in (2,3)]
        cambios = [
            ('alpha_bajo', {'alpha':100}), ('alpha_alto', {'alpha':400}),
            ('beta_bajo', {'beta':600}), ('beta_alto', {'beta':2400}),
            ('kappa_bajo', {'kappa':300}), ('kappa_alto', {'kappa':900}),
            ('alpha_kappa_altos', {'alpha':400,'kappa':900}),
            ('alpha_beta_altos', {'alpha':400,'beta':2400}),
        ]
        filas += [dict(id='sensibilidad_'+nombre, fase='exploracion',
                       parametros=dict(base, mu=100.0, **cambio), semilla=1,
                       tiempo_total_s=tiempo_exploracion) for nombre,cambio in cambios]
        filas += [dict(id=f'validacion_mu_{mu}_s1', fase='validacion',
                       parametros=dict(base,mu=float(mu)), semilla=1,
                       tiempo_total_s=tiempo_total) for mu in (100,400)]
        return filas
    if diseno == 'exploracion-mentoria':
        return [dict(id=f'exploracion_mu_{mu}', fase='exploracion',
                     parametros=dict(parametros_base(), mu=float(mu), meta_mentoria=meta_mentoria),
                     semilla=1, tiempo_total_s=tiempo_exploracion) for mu in (0,100,200,400)]
    if diseno != 'completo':
        raise ValueError('Diseño desconocido: '+diseno)
    # El modelo no tiene jerarquía de jornadas; la ablación conjunta de jerarquías
    # duplicaría lambda_ingresos=0, por lo que se omite.
    configs = [c for c in configuraciones()
               if 'lambda_dias' not in c['id'] and c['id'] != 'A_jerarquia_0']
    for c in configs:
        c['parametros']['lambda_dias'] = 0.0
        c['parametros']['meta_mentoria'] = meta_mentoria
        # La base actual usa alfa=200: no repetirla como sensibilidad baja.
        if c['id'] == 'S_alpha_bajo':
            c['parametros']['alpha'] = modelo.ALPHA / 2
        elif c['id'] == 'S_alpha_alto':
            c['parametros']['alpha'] = modelo.ALPHA * 2
    for id, mu in [('A_mu_0',0),('S_mu_bajo',100),('S_mu_alto',400)]:
        configs.append(dict(id=id, parametros=dict(parametros_base(),mu=float(mu),meta_mentoria=meta_mentoria)))
    filas = [dict(id='exploracion_'+c['id'], fase='exploracion', parametros=c['parametros'],
                  semilla=1, tiempo_total_s=tiempo_exploracion) for c in configs]
    filas += [dict(id=f'estabilidad_s{s}', fase='estabilidad', parametros=dict(parametros_base(),meta_mentoria=meta_mentoria),
                   semilla=s, tiempo_total_s=tiempo_total) for s in (1,2,3)]
    # La base con semilla 1 ya se comprueba en estabilidad; no duplicarla aquí.
    seleccion = ('S_rho_alto','S_alpha_alto','S_kappa_alto','S_lambda_ingresos_alto','S_mu_alto')
    filas += [dict(id='validacion_'+c['id'], fase='validacion', parametros=c['parametros'],
                   semilla=1, tiempo_total_s=tiempo_total) for c in configs if c['id'] in seleccion]
    par = parametros_base()
    par['meta_mentoria'] = meta_mentoria
    par['alpha'] = 300
    filas.append(dict(id='mentoria_alpha_300', fase='mentoria', parametros=par,
                      semilla=1, tiempo_total_s=tiempo_total))
    return filas


def firma(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def resumen(carpeta, plan):
    filas=[]
    for c in plan:
        d=carpeta/c['id']
        rep=json.loads((d/'reporte.json').read_text()) if (d/'reporte.json').exists() else {}
        ejec=json.loads((d/'ejecucion.json').read_text()) if (d/'ejecucion.json').exists() else {}
        filas.append(dict(id=c['id'], fase=c['fase'], semilla=c['semilla'],
                          presupuesto_total_s=c['tiempo_total_s'],
                          **{'peso_'+k: v for k,v in c['parametros'].items() if k != 'gamma'},
                          estado_ejecucion=ejec.get('estado','pendiente'),
                          retorno=ejec.get('retorno'), duracion_s=ejec.get('duracion_s'),
                          **procesar_reporte(rep)))
    csv_guardar(carpeta/'resumen.csv', filas)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--datos',type=Path,default=ROOT/'tests_json'/'reservas_buceo_real1.json')
    p.add_argument('--diseno',choices=['completo','exploracion-mentoria','validacion-mentoria'],default='completo',
                   help='exploracion-mentoria: 4 corridas; validacion-mentoria: 14; completo: 30 por entrada')
    p.add_argument('--meta-mentoria',type=int,default=modelo.META_MENTORIA,
                   help='Meta flexible de días por Initial dentro de los días 1–14 (defecto: 3)')
    p.add_argument('--carpeta',type=Path,help='Nueva carpeta de campaña, o la misma para reanudar')
    p.add_argument('--fase',choices=['todas','exploracion','estabilidad','validacion','mentoria'],default='todas')
    p.add_argument('--asumir-historial-libre',action='store_true')
    p.add_argument('--preparar',action='store_true',help='Validar y preparar sin resolver')
    p.add_argument('--brecha',type=float,default=0.005)
    p.add_argument('--hilos',type=int,default=4)
    p.add_argument('--tiempo-total',type=float,default=1800.0,
                   help='Presupuesto total por corrida de estabilidad, validación y mentoría (1800 s)')
    p.add_argument('--tiempo-exploracion',type=float,default=600.0,
                   help='Presupuesto total por corrida exploratoria (600 s; no mayor que tiempo-total)')
    args=p.parse_args(argv)
    if not 0 <= args.meta_mentoria <= modelo.HORIZONTE:
        p.error('meta-mentoria debe estar entre 0 y 14.')
    if args.diseno == 'exploracion-mentoria' and args.fase not in ('todas','exploracion'):
        p.error('Este diseño solo tiene fase exploracion; usá --fase todas o exploracion.')
    if args.diseno == 'validacion-mentoria' and args.fase == 'mentoria':
        p.error('La validación tiene fases estabilidad, exploracion y validacion.')
    if not math.isfinite(args.brecha) or args.brecha<0 or args.hilos<1:
        p.error('La brecha debe ser finita y no negativa; hilos >= 1.')
    if (not math.isfinite(args.tiempo_total) or not math.isfinite(args.tiempo_exploracion)
            or not 0 < args.tiempo_exploracion <= args.tiempo_total):
        p.error('Los presupuestos deben ser finitos y cumplir 0 < tiempo-exploracion <= tiempo-total.')
    if args.diseno == 'validacion-mentoria' and args.tiempo_total > 1800:
        p.error('La validación de mentoría admite hasta 1800 s por corrida entre ambas etapas.')
    datos=json.loads(args.datos.read_text(encoding='utf-8-sig'))
    modelo.preparar(datos, asumir_historial_libre=args.asumir_historial_libre)
    # Materializar el supuesto solo en la copia de la campaña, nunca en el original.
    supuestos=[]
    for i in datos['instructores']:
        if 'historial_trabajo' not in i:
            i['historial_trabajo']=[]
            supuestos.append(str(i['id']))
    plan=experimentos(args.tiempo_exploracion, args.tiempo_total, args.diseno, args.meta_mentoria)
    # Validar todas las configuraciones antes de crear archivos o iniciar CPLEX.
    for c in plan:
        modelo.preparar(datos, parametros=c['parametros'])
    carpeta=(args.carpeta or ROOT/'resultados_revision'/datetime.now().strftime('%Y%m%d_%H%M%S')).resolve()
    manifiesto=dict(version=modelo.VERSION_MODELO, diseno=args.diseno, datos=datos, plan=plan,
                    codigo_sha256=hashlib.sha256(MODELO.read_bytes()).hexdigest(),
                    ejecutor_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    auxiliares_sha256=hashlib.sha256((ROOT/'calibrar.py').read_bytes()).hexdigest(),
                    python=sys.version, brecha=args.brecha, brecha_abs=1.0, hilos=args.hilos,
                    historial_asumido_libre=supuestos)
    manifiesto['firma']=firma(manifiesto)
    if carpeta.exists():
        archivo=carpeta/'campana.json'
        if not archivo.exists() and any(carpeta.iterdir()):
            raise ValueError('La carpeta no es una campaña de este ejecutor. Elegí una carpeta nueva.')
        if archivo.exists() and json.loads(archivo.read_text())['firma']!=manifiesto['firma']:
            raise ValueError('Cambiaron código, datos, Python o parámetros. Usá una carpeta nueva.')
    carpeta.mkdir(parents=True,exist_ok=True)
    guardar(carpeta/'campana.json',manifiesto)
    guardar(carpeta/'entrada.json',datos)
    # Copia del código exacto asociado a esta campaña.
    (carpeta/'modelo_utilizado.py').write_bytes(MODELO.read_bytes())
    (carpeta/'ejecutor_utilizado.py').write_bytes(Path(__file__).read_bytes())
    (carpeta/'auxiliares_utilizados.py').write_bytes((ROOT/'calibrar.py').read_bytes())
    for c in plan:
        d=carpeta/c['id']; d.mkdir(exist_ok=True)
        guardar(d/'parametros.json',c['parametros'])
    resumen(carpeta,plan)
    print('Campaña:',carpeta,flush=True)
    print(f'Versión: {modelo.VERSION_MODELO} | Diseño: {args.diseno} | '
          f'Meta flexible: {args.meta_mentoria} días por Initial.',flush=True)
    conteos = {fase: sum(c['fase'] == fase for c in plan)
               for fase in ('exploracion','estabilidad','validacion','mentoria')}
    print(f"{len(plan)} corridas: {conteos['exploracion']} exploración + "
          f"{conteos['estabilidad']} semillas + {conteos['validacion']} validaciones + "
          f"{conteos['mentoria']} mentoría. Jerarquía solo de ingresos.", flush=True)
    print(f'Brecha de calidad: {args.brecha:.2%}; sin desempate.',flush=True)
    print(f'Hilos: {args.hilos}. Presupuestos TOTALES por fase: '+ '; '.join(
          f"{fase}: {','.join(f'{t:g}' for t in sorted({c['tiempo_total_s'] for c in plan if c['fase']==fase}))} s"
          for fase,n in conteos.items() if n),flush=True)
    print(f'Presupuesto acumulado del plan completo: '
          f"{sum(c['tiempo_total_s'] for c in plan)/3600:g} h de optimización "
          '(puede terminar antes; preparación e informes adicionales).', flush=True)
    if supuestos:
        print('SUPUESTO: seis días anteriores libres para:',', '.join(supuestos),flush=True)
    if args.preparar:
        print('Preparación completa. No se ejecutó CPLEX.')
        return 0
    if not all(importlib.util.find_spec(n) for n in ('docplex','cplex')):
        raise RuntimeError('Usá el Python que tiene DOcplex y CPLEX instalados y la licencia completa.')
    escogidos=[c for c in plan if args.fase=='todas' or c['fase']==args.fase]
    for c in escogidos:
        d=carpeta/c['id']; reporte=d/'reporte.json'
        if (d/'ejecucion.json').exists():
            ejec=json.loads((d/'ejecucion.json').read_text())
            if ejec.get('estado')=='completada' and reporte.exists():
                print('Ya ejecutada:',c['id'],flush=True)
                continue
        # Preservar un intento interrumpido o fallido antes de repetirlo.
        if any((d/n).exists() for n in ('reporte.json','consola.log','ejecucion.json','siguiente.json')):
            archivo=d/('intento_'+str(time.time_ns())); archivo.mkdir()
            for nombre in ('reporte.json','consola.log','ejecucion.json','siguiente.json'):
                if (d/nombre).exists(): (d/nombre).rename(archivo/nombre)
        cmd=[sys.executable,'-u',str(carpeta/'modelo_utilizado.py'),'--datos',str(carpeta/'entrada.json'),
             '--parametros',str(d/'parametros.json'),'--salida-reporte',str(reporte),
             '--salida-siguiente',str(d/'siguiente.json'),'--modo','etapas',
             '--brecha',str(args.brecha),'--brecha-abs','1','--hilos',str(args.hilos),
             '--semilla',str(c['semilla']),'--tiempo-total',str(c['tiempo_total_s']),'--log']
        print('Resolviendo:',c['id'],flush=True)
        inicio=time.monotonic()
        guardar(d/'ejecucion.json',dict(estado='en_curso',comando=cmd))
        with (d/'consola.log').open('w') as log:
            resultado=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        rep=json.loads(reporte.read_text()) if reporte.exists() else {}
        ok=resultado.returncode in (0,2) and rep.get('verificacion',{}).get('ok',False)
        guardar(d/'ejecucion.json',dict(estado='completada' if ok else 'error',
                comando=cmd,retorno=resultado.returncode,duracion_s=round(time.monotonic()-inicio,2)))
        resumen(carpeta,plan)
        if not ok:
            print('Se detuvo la campaña. Revisá:',d/'consola.log',file=sys.stderr)
            print('\n'.join((d/'consola.log').read_text().splitlines()[-12:]),file=sys.stderr)
            return 1
        print('Plan verificado. Tolerancia alcanzada:',rep.get('confiable',False),flush=True)
    print('Resumen:',carpeta/'resumen.csv')
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError,OSError,RuntimeError) as exc:
        print('ERROR:',exc,file=sys.stderr)
        sys.exit(1)
