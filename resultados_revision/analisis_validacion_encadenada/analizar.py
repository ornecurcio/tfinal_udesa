#!/usr/bin/env python3
"""Combina semilla 1 de exploración con semillas 2 y 3 de validación.

Audita con el código archivado y compara indicadores físicos. No modifica
pesos ni selecciona automáticamente entre preferencias en conflicto.
"""
import argparse
from datetime import datetime
import hashlib
import importlib
import json
from pathlib import Path
import statistics
import sys
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
EXPLORACION = ROOT/'resultados_revision/campana_06_calibracion_encadenada_30min'
VALIDACION = ROOT/'resultados_revision/campana_07_validacion_encadenada'
IDS = ('base', 'rho_alto', 'beta_bajo')
METRICAS = ('cobertura_total', 'alumnos_total', 'minimo_acumulado_final',
            'dispersion_acumulada_final', 'T_total', 'M_total', 'F_total',
            'U_total', 'Def_total', 's_R_total')


def leer(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def guardar(p, contenido):
    temp = p.with_suffix(p.suffix+'.tmp')
    temp.write_text(json.dumps(contenido, ensure_ascii=False, indent=2)+'\n')
    temp.replace(p)


def estadisticas(valores):
    return dict(minimo=min(valores), mediana=statistics.median(valores),
                maximo=max(valores), promedio=statistics.mean(valores))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--permitir-parcial', action='store_true')
    parser.add_argument('--repeticiones', type=Path, help='Campaña separada que repite trayectorias con incidencias de reloj')
    args = parser.parse_args(argv)
    p1, p2 = leer(EXPLORACION/'protocolo.json'), leer(VALIDACION/'protocolo.json')
    for clave in ('version', 'python', 'archivos_sha256', 'datos_sha256',
                  'tiempo_total_por_periodo_s', 'hilos', 'brecha', 'brecha_abs'):
        assert p1[clave] == p2[clave], f'Protocolos incompatibles: {clave}'
    assert leer(EXPLORACION/'estado.json')['estado'] == 'completada'
    if not args.permitir_parcial and leer(VALIDACION/'estado.json')['estado'] != 'completada':
        raise RuntimeError('La validación todavía no está completa; no se emite un análisis final.')
    campanas = [(EXPLORACION, p1), (VALIDACION, p2)]
    if args.repeticiones:
        args.repeticiones = args.repeticiones.resolve()
        pr = leer(args.repeticiones/'protocolo.json')
        for clave in ('version', 'python', 'archivos_sha256', 'datos_sha256',
                      'tiempo_total_por_periodo_s', 'hilos', 'brecha', 'brecha_abs'):
            assert pr[clave] == p2[clave], f'Repetición incompatible: {clave}'
        assert {(c['id'],c['semilla']) for c in pr['plan']} <= {(c['id'],c['semilla']) for c in p2['plan']}
        if not args.permitir_parcial:
            assert leer(args.repeticiones/'estado.json')['estado'] == 'completada'
        campanas.append((args.repeticiones, pr))
    fuentes = {}
    for carpeta, protocolo in campanas:
        for nombre, huella in protocolo['archivos_sha256'].items():
            f = carpeta/'fuentes'/nombre
            assert sha(f) == huella, f'Código archivado modificado: {f}'
            fuentes[str(f.relative_to(ROOT))] = huella
        for nombre in ('protocolo.json', 'real1_original.json', 'real2_original.json'):
            f = carpeta/nombre
            fuentes[str(f.relative_to(ROOT))] = sha(f)
    sys.path.insert(0, str(VALIDACION/'fuentes'))
    auditor = importlib.import_module('calibrar_encadenamiento')
    anteriores = {c['id']:c for c in p1['plan'] if c['id'] in IDS}
    assert {(c['id'], c['semilla']) for c in p2['plan']} == {(i,s) for i in IDS for s in (2,3)}
    filas = []
    sustituidas = []
    for carpeta, protocolo in campanas:
        for cfg in protocolo['plan']:
            if cfg['id'] not in IDS:
                continue
            assert cfg['parametros'] == anteriores[cfg['id']]['parametros']
            d = carpeta/cfg['ejecucion_id']
            if not (d/'estado.json').exists() or leer(d/'estado.json')['estado'] != 'completada':
                if args.permitir_parcial:
                    continue
                raise RuntimeError(f'Trayectoria incompleta: {d}')
            fila = auditor.resumir_trayectoria(d, cfg, cfg['semilla'])
            for periodo in (1,2):
                q = d/f'periodo_{periodo}'
                assert leer(q/'ejecucion.json')['estado'] == 'completada'
                op = fila['periodos'][periodo-1]['resolucion']['solver']
                assert op['tiempo_total_s'] == 1800 and op['hilos'] == 4
                assert op['brecha_relativa'] == .005 and op['brecha_absoluta'] == 1
                fuentes[str((q/'ejecucion.json').relative_to(ROOT))] = sha(q/'ejecucion.json')
            for nombre, huella in fila['fuentes_sha256'].items():
                fuentes[str((d/nombre).relative_to(ROOT))] = huella
            fila['origen'] = str(d.relative_to(ROOT))
            anterior = next((r for r in filas if (r['id'],r['semilla']) == (fila['id'],fila['semilla'])), None)
            if anterior is not None:
                assert carpeta == args.repeticiones
                assert any(e['revision_tiempo_recomendada'] for p in anterior['periodos'] for e in p['resolucion']['etapas']), 'Solo se sustituyen trayectorias con incidencias documentadas.'
                filas.remove(anterior)
                sustituidas.append(anterior)
            filas.append(fila)
    por_clave = {(r['id'],r['semilla']):r for r in filas}
    assert len(por_clave) == len(filas)
    completa = (len(filas) == 9 and leer(VALIDACION/'estado.json')['estado'] == 'completada'
                and (not args.repeticiones or leer(args.repeticiones/'estado.json')['estado'] == 'completada'))
    if not args.permitir_parcial:
        assert completa
    resumen = []
    for nombre in IDS:
        fs = [r for r in filas if r['id']==nombre]
        ps = [p for r in fs for p in r['periodos']]
        etapas = [e for p in ps for e in p['resolucion']['etapas']]
        resumen.append(dict(id=nombre, parametros=anteriores[nombre]['parametros'],
            semillas=[r['semilla'] for r in fs],
            indicadores={k:estadisticas([r['trayectoria'][k] for r in fs]) for k in METRICAS},
            trayectorias_cobertura_probada=sum(r['trayectoria']['cobertura_probada_ambos'] for r in fs),
            trayectorias_sin_deficits=sum(all(r['trayectoria'][k]==0 for k in ('U_total','Def_total','s_R_total')) for r in fs),
            calidad_en_tolerancia=sum(e['tolerancia_alcanzada'] for e in etapas if e['etapa']=='2_calidad'),
            calidad_exacta=sum(e['optimo_exacto_segun_solver'] for e in etapas if e['etapa']=='2_calidad'),
            incidencias_reloj=sum(e['revision_tiempo_recomendada'] for e in etapas),
            rangos_finales_por_categoria={cat:estadisticas([r['periodos'][1]['por_categoria_acumulado'][cat]['dispersion'] for r in fs])
                                         for cat in ('Senior','SemiSenior','Initial')},
            ingreso_nuevo_minimo_por_periodo={str(n):estadisticas([r['periodos'][n-1]['minimo_nuevo'] for r in fs]) for n in (1,2)}))
    contrastes = []
    for nombre in IDS[1:]:
        for semilla in (1,2,3):
            if (nombre,semilla) in por_clave and ('base',semilla) in por_clave:
                a,b = por_clave[(nombre,semilla)]['trayectoria'],por_clave[('base',semilla)]['trayectoria']
                contrastes.append(dict(id=nombre, semilla=semilla,
                    diferencia_frente_base={k:round(a[k]-b[k],6) for k in METRICAS}))
    resultado = dict(fecha=datetime.now(ZoneInfo('America/Argentina/Salta')).isoformat(),
        completa=completa, trayectorias_auditadas=len(filas), resoluciones_auditadas=2*len(filas),
        comparacion_sin_incidencias_de_reloj=not any(r['incidencias_reloj'] for r in resumen),
        apta_para_elegir_pesos=completa and not any(r['incidencias_reloj'] for r in resumen),
        trayectorias_originales_sustituidas=sustituidas,
        resumen=resumen, contrastes_por_semilla=contrastes, trayectorias=filas,
        fuentes_sha256=fuentes,
        decision='Pendiente de interpretar estabilidad e intercambios; este análisis no modifica pesos.',
        criterios=['Examinar cobertura y participación por período; déficits de piso, mentoría y jerarquía.',
                   'Comparar mínimo acumulado, rangos de cada categoría, acompañamiento, fragmentación y jornadas.',
                   'Mostrar mediana y extremos, no solo la mejor semilla. Tres semillas no prueban generalización.',
                   'No comparar Q calculadas con distintos pesos ni usar menor brecha como mejor reparto.',
                   'Gamma y eta siguen siendo preferencias declaradas; estos datos no identifican su magnitud.'])
    destino = OUT/('analisis_repeticiones.json' if completa and args.repeticiones else 'analisis.json' if completa else 'avance.json')
    guardar(destino, resultado)
    print(f"Comparación {'completa' if completa else 'parcial'}: {len(filas)} trayectorias auditadas. {destino}", flush=True)


if __name__ == '__main__':
    main()
