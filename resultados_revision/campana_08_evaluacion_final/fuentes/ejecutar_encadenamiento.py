#!/usr/bin/env python3
"""Prueba secuencial: real1 con saldo cero y demanda real2 con su continuidad."""
import argparse
import copy
from datetime import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

import modelo_buceo_cplex_v7 as modelo

ROOT=Path(__file__).resolve().parent


def ahora(): return datetime.now(ZoneInfo('America/Argentina/Salta')).isoformat()
def leer(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def guardar(path,datos):
    temporal=path.with_suffix(path.suffix+'.tmp')
    temporal.write_text(json.dumps(datos,ensure_ascii=False,indent=2)+'\n')
    temporal.replace(path)


def construir_segunda_entrada(siguiente, demanda, nombre_demanda='real2'):
    """Sustituye el estado heredado de una demanda por la continuidad efectiva.

    Se conserva su demanda, piso y otras indisponibilidades declaradas. No se
    mezclan dos planes heredados. No modifica ninguno de los dos argumentos.
    """
    prev={str(i['id']):i for i in siguiente['instructores']}
    nuevos={str(i['id']):i for i in demanda['instructores']}
    if len(prev)!=len(siguiente['instructores']) or len(nuevos)!=len(demanda['instructores']):
        raise ValueError('Hay identificadores duplicados.')
    if set(prev)!=set(nuevos):
        raise ValueError('El experimento requiere el mismo plantel en ambos períodos.')
    salida=copy.deepcopy(demanda);cambios={}
    campos=('historial_trabajo','trabajo_previo','descanso_obligatorio','ingreso_acumulado')
    for i in salida['instructores']:
        id=str(i['id']);heredado=prev[id]
        if i['categoria']!=heredado['categoria']:
            raise ValueError(f'{id}: cambio de categoría fuera del alcance del experimento.')
        cambios[id]={}
        for campo in campos:
            if campo not in heredado:
                raise ValueError(f'{id}: falta {campo} en la continuidad del período anterior.')
            if i.get(campo)!=heredado[campo]:
                cambios[id][campo]={f'original_{nombre_demanda}':i.get(campo),'usado':heredado[campo]}
            i[campo]=copy.deepcopy(heredado[campo])
        i['no_disponible']=sorted(set(i.get('no_disponible',[])) | set(heredado.get('no_disponible',[])))
    salida.pop('parametros',None)
    if 'parametros' in siguiente:salida['parametros']=copy.deepcopy(siguiente['parametros'])
    modelo.preparar(salida)
    return salida,cambios


def auditar(d):
    entrada=leer(d/'entrada.json');r=leer(d/'reporte.json')
    p=modelo.preparar(entrada)
    asign={i:[(a['grupo'],a['alumnos']) for a in v['asignaciones']] for i,v in r['instructores'].items()}
    ev=modelo.evaluar_plan(p,asign)
    if ev['errores'] or not r['verificacion']['ok']:
        raise RuntimeError(f'Verificación fallida: {d}')
    for k in ('N','E','V','P','M','F','Def','T','s_R','U','Q','Z'):
        if abs(ev[k]-r['indicadores'][k])>=.001:
            raise RuntimeError(f'Indicador {k} inconsistente: {d}')
    for i,v in r['instructores'].items():
        if v['ingreso_acumulado_anterior']!=p['ingreso_acumulado'][i] or v['ingreso_acumulado']!=ev['A'][i]:
            raise RuntimeError(f'Saldo inconsistente: {d}, {i}')
    siguiente=leer(d/'siguiente.json')
    if modelo.generar_entrada_siguiente(p,asign)!=siguiente:
        raise RuntimeError(f'Continuidad inconsistente: {d}')
    modelo.preparar(siguiente)
    return r,siguiente


def ejecutar_periodo(carpeta,nombre,entrada,opciones):
    d=carpeta/nombre;d.mkdir(exist_ok=True)
    f=d/'entrada.json'
    if f.exists() and leer(f)!=entrada:
        raise RuntimeError(f'Cambió la entrada derivada de {nombre}; usar otra carpeta.')
    guardar(f,entrada)
    if (d/'ejecucion.json').exists() and leer(d/'ejecucion.json').get('estado')=='completada':
        print('Ya completado:',nombre,flush=True)
        return auditar(d)
    if any((d/n).exists() for n in ('ejecucion.json','reporte.json','siguiente.json','consola.log')):
        archivo=d/f'intento_{time.time_ns()}';archivo.mkdir()
        for n in ('ejecucion.json','reporte.json','siguiente.json','consola.log'):
            if (d/n).exists():(d/n).rename(archivo/n)
    cmd=[sys.executable,'-u',str(carpeta/'modelo_utilizado.py'),'--datos',str(f),
         '--salida-reporte',str(d/'reporte.json'),'--salida-siguiente',str(d/'siguiente.json'),
         '--modo','etapas','--tiempo-total',str(opciones.tiempo_total),
         '--hilos',str(opciones.hilos),'--semilla',str(opciones.semilla),
         '--brecha','0.005','--brecha-abs','1','--log']
    inicio=ahora();t=time.monotonic()
    guardar(d/'ejecucion.json',dict(estado='en_curso',inicio=inicio,comando=cmd))
    print('Resolviendo:',nombre,flush=True)
    with (d/'consola.log').open('w') as log:
        resultado=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
    if resultado.returncode not in (0,2) or not (d/'reporte.json').exists():
        guardar(d/'ejecucion.json',dict(estado='error',inicio=inicio,retorno=resultado.returncode))
        raise RuntimeError(f'Falló {nombre}. Revisar {d / "consola.log"}.')
    r,s=auditar(d)
    guardar(d/'ejecucion.json',dict(estado='completada',inicio=inicio,fin=ahora(),
            duracion_s=time.monotonic()-t,retorno=resultado.returncode,comando=cmd))
    print(f"{nombre}: verificado; cobertura {r['indicadores']['N']}; "
          f"mínimo acumulado {r['ingreso_minimo_global']}; mínimo nuevo {r['ingreso_minimo_nuevas_reservas']}.",flush=True)
    return r,s


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--datos-real1',type=Path,default=ROOT/'tests_json/reservas_buceo_real1.json')
    p.add_argument('--datos-real2',type=Path,default=ROOT/'tests_json/reservas_buceo_real2.json')
    p.add_argument('--carpeta',type=Path,default=ROOT/'resultados_revision/campana_05_encadenada_v77')
    p.add_argument('--tiempo-total',type=float,default=1800)
    p.add_argument('--hilos',type=int,default=4)
    p.add_argument('--semilla',type=int,default=1)
    p.add_argument('--preparar',action='store_true')
    args=p.parse_args(argv)
    if not math.isfinite(args.tiempo_total) or not 0<args.tiempo_total<=1800 or args.hilos<1 or args.semilla<0:
        p.error('Usar 0 < tiempo-total <= 1800, hilos >= 1 y semilla >= 0.')
    d1=leer(args.datos_real1);d2=leer(args.datos_real2)
    modelo.preparar(d1);modelo.preparar(d2)
    inicio=copy.deepcopy(d1)
    for i in inicio['instructores']:i['ingreso_acumulado']=0
    preparado=modelo.preparar(inicio)
    inicio['parametros']={k:copy.deepcopy(preparado['par'][k]) for k in sorted(modelo.CLAVES_PARAMETROS)}
    # Control de identidad, categorías y compatibilidad básica antes de resolver.
    construir_segunda_entrada(modelo.generar_entrada_siguiente(modelo.preparar(inicio),{}),d2)
    carpeta=args.carpeta.resolve();carpeta.mkdir(parents=True,exist_ok=True)
    with (carpeta/'ejecucion.lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Este encadenamiento ya está ejecutándose.')
        protocolo=dict(version=modelo.VERSION_MODELO,python=sys.version,
            codigo_sha256=sha(ROOT/'modelo_buceo_cplex_v7.py'),ejecutor_sha256=sha(Path(__file__)),
            origen_sha256={'real1':sha(args.datos_real1),'real2':sha(args.datos_real2)},
            parametros=inicio['parametros'],semilla=args.semilla,hilos=args.hilos,
            tiempo_total_por_periodo_s=args.tiempo_total,brecha=.005,brecha_abs=1,
            tipo='Experimento de dos quincenas encadenadas; no reconstruye ejecución real observada.',
            reglas=['Saldo inicial real1=0.','Real2 aporta nuevas reservas, piso e indisponibilidades.',
                    'Historial, trabajo y descansos heredados de real2 se sustituyen por la salida nueva de real1.',
                    'Todos los ingresos de la nueva entrada real2 proceden del acumulado de real1.',
                    'Mismos pesos y semilla en ambos períodos; dos etapas sin desempate.'])
        if (carpeta/'protocolo.json').exists() and leer(carpeta/'protocolo.json')!=protocolo:
            raise RuntimeError('Cambiaron código, datos u opciones: usar una carpeta nueva.')
        guardar(carpeta/'protocolo.json',protocolo)
        guardar(carpeta/'real1_original.json',d1);guardar(carpeta/'real2_original.json',d2)
        (carpeta/'modelo_utilizado.py').write_bytes((ROOT/'modelo_buceo_cplex_v7.py').read_bytes())
        (carpeta/'ejecutor_utilizado.py').write_bytes(Path(__file__).read_bytes())
        (carpeta/'periodo_1').mkdir(exist_ok=True);guardar(carpeta/'periodo_1/entrada.json',inicio)
        if args.preparar:
            if not (carpeta/'estado.json').exists():guardar(carpeta/'estado.json',dict(estado='preparada'))
            print('Preparado. La entrada definitiva de real2 se construye al terminar real1. No se ejecutó CPLEX.')
            return 0
        comienzo=ahora()
        try:
            guardar(carpeta/'estado.json',dict(estado='en_curso',pid=os.getpid(),inicio=comienzo,periodo=1))
            r1,s1=ejecutar_periodo(carpeta,'periodo_1',inicio,args)
            segundo,cambios=construir_segunda_entrada(s1,d2)
            guardar(carpeta/'construccion_real2.json',dict(cambios=cambios,
                    origen_saldos='periodo_1/siguiente.json',origen_demanda='real2_original.json'))
            guardar(carpeta/'estado.json',dict(estado='en_curso',pid=os.getpid(),inicio=comienzo,periodo=2))
            r2,s2=ejecutar_periodo(carpeta,'periodo_2',segundo,args)
            for i,v in r2['instructores'].items():
                if v['ingreso_acumulado_anterior']!=r1['instructores'][i]['ingreso_acumulado']:
                    raise RuntimeError(f'El saldo no se trasladó correctamente: {i}')
            resumen=dict(version=modelo.VERSION_MODELO,parametros=inicio['parametros'],
                periodos=[dict(periodo=n,indicadores=r['indicadores'],
                    minimo_nuevo=r['ingreso_minimo_nuevas_reservas'],equidad=r['equidad_acumulada'],
                    mentoria=r['mentoria_individual'],jerarquia=r['jerarquia_semisenior_initial'],
                    cobertura_probada=r['cobertura_probada'],alumnos=r['alumnos_atendidos'],
                    pendientes=r['reservas_pendientes'],resolucion=r['resolucion'],
                    por_categoria_nuevos=r['por_categoria'],por_categoria_acumulado=r['por_categoria_acumulado'])
                    for n,r in [(1,r1),(2,r2)]],
                instructores={i:dict(categoria=v['categoria'],ingreso_periodo_1=r1['instructores'][i]['ingresos_nuevos'],
                    ingreso_periodo_2=v['ingresos_nuevos'],acumulado=v['ingreso_acumulado']) for i,v in r2['instructores'].items()},
                nota='No es una comparación causal frente al real2 original: el estado heredado es diferente. '
                     'No calibra pesos ni prueba generalización con solo dos períodos.')
            guardar(carpeta/'resultados_auditados.json',resumen)
            guardar(carpeta/'estado.json',dict(estado='completada',pid=None,inicio=comienzo,fin=ahora(),periodos=2,auditoria='satisfactoria'))
        except (Exception,KeyboardInterrupt) as exc:
            guardar(carpeta/'estado.json',dict(estado='error' if isinstance(exc,Exception) else 'interrumpida',
                                             pid=None,inicio=comienzo,detalle=str(exc)))
            raise
        print('Dos períodos completados y auditados:',carpeta/'resultados_auditados.json',flush=True)
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (ValueError,OSError,RuntimeError) as exc:
        print('ERROR:',exc,file=sys.stderr);sys.exit(1)
