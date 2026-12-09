#!/usr/bin/env python3
"""Audita la campaña completa y resume sensibilidad sin ejecutar CPLEX.

Usa el verificador y el ejecutor archivados con el experimento. No reescribe
la campaña ni convierte la comparación exploratoria en pesos definitivos.
"""
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import hashlib
import importlib
import json
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
CAMPANA = ROOT/'resultados_revision/campana_06_calibracion_encadenada_30min'


def leer(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def guardar(p, contenido):
    p.write_text(json.dumps(contenido, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    protocolo = leer(CAMPANA/'protocolo.json')
    estado = leer(CAMPANA/'estado.json')
    comparacion = leer(CAMPANA/'comparacion.json')
    assert estado['estado'] == 'completada'
    assert comparacion['completadas'] == comparacion['previstas'] == len(protocolo['plan']) == 25
    assert protocolo['tiempo_total_por_periodo_s'] == 1800
    assert all(sha(CAMPANA/'fuentes'/n) == h for n, h in protocolo['archivos_sha256'].items())
    sys.path.insert(0, str(CAMPANA/'fuentes'))
    auditor = importlib.import_module('calibrar_encadenamiento')
    almacenadas = {(r['id'], r['semilla']): r for r in comparacion['trayectorias']}
    filas = []
    fuentes = {}
    for n in ('protocolo.json', 'estado.json', 'comparacion.json',
              'real1_original.json', 'real2_original.json'):
        fuentes[n] = sha(CAMPANA/n)
    for n in protocolo['archivos_sha256']:
        fuentes['fuentes/'+n] = sha(CAMPANA/'fuentes'/n)
    for cfg in protocolo['plan']:
        d = CAMPANA/cfg['ejecucion_id']
        assert leer(d/'estado.json')['estado'] == 'completada'
        fila = auditor.resumir_trayectoria(d, cfg, cfg['semilla'])
        assert fila == almacenadas[(cfg['id'], cfg['semilla'])]
        for n in ('protocolo.json', 'real1_original.json', 'real2_original.json'):
            fuentes[str((d/n).relative_to(CAMPANA))] = sha(d/n)
        for periodo in (1, 2):
            q = d/f'periodo_{periodo}'
            assert leer(q/'ejecucion.json')['estado'] == 'completada'
            fuentes[str((q/'ejecucion.json').relative_to(CAMPANA))] = sha(q/'ejecucion.json')
            rep = leer(q/'reporte.json')
            assert rep['resolucion']['solver']['tiempo_total_s'] == 1800
            fila['periodos'][periodo-1]['jerarquia'] = rep['jerarquia_semisenior_initial']
        for n, h in fila['fuentes_sha256'].items():
            fuentes[cfg['ejecucion_id']+'/'+n] = h
        filas.append(fila)
    # La reanudación debe haber conservado los 46 resultados completos.
    preservados = 0
    for registro in (CAMPANA/'reanudaciones').glob('*/completados_antes.json'):
        prev = leer(registro)
        assert all(sha(CAMPANA/n) == h for n, h in prev.items())
        preservados += len(prev)
        fuentes[str(registro.relative_to(CAMPANA))] = sha(registro)
    por_id = {r['id']: r for r in filas}
    periodos = [p for r in filas for p in r['periodos']]
    etapas = [e for p in periodos for e in p['resolucion']['etapas']]
    calidad = [e for e in etapas if e['etapa'] == '2_calidad']
    base = por_id['base']['trayectoria']
    deltas = {r['id']: {k: round(r['trayectoria'][k]-base[k], 6)
                       for k in ('minimo_acumulado_final', 'dispersion_acumulada_final',
                                 'T_total', 'M_total', 'F_total', 'U_total', 's_R_total')}
              for r in filas}
    defectos = []
    for r in filas:
        for p in r['periodos']:
            if p['indicadores']['U'] or p['indicadores']['s_R'] or p['indicadores']['Def']:
                defectos.append(dict(id=r['id'], periodo=p['periodo'],
                    deficit_mentoria=p['indicadores']['U'], exceso_salarial=p['indicadores']['s_R'],
                    deficit_piso=p['indicadores']['Def'],
                    initial_sin_meta={i:v for i,v in p['mentoria_individual'].items() if v['deficit_dias']}))
    candidatas = ['base', 'rho_alto', 'beta_bajo']
    motivos = {
        'base': 'Referencia sin déficits de piso o mentoría ni inversión salarial. Compromiso entre mínimo, dispersión, acompañamiento y jornadas.',
        'rho_alto': 'Contraste directo de equidad: reduce el rango acumulado total en 580 y el mínimo en 160, con igual cantidad de jornadas y más fragmentación.',
        'beta_bajo': 'Contraste directo de disponibilidad: mantiene el mínimo y ahorra una jornada, con 320 más de dispersión, más fragmentación y tres días-sesión menos de mentoría.',
    }
    criterios = dict(
        cobertura_por_periodo=[sorted({p['indicadores']['N'] for p in periodos if p['periodo']==n}) for n in (1,2)],
        todas_coberturas_probadas=all(p['cobertura_probada'] for p in periodos),
        participacion_en_todos_los_planes=sorted({p['participacion'] for p in periodos}),
        planes_sin_deficit_piso=sum(p['indicadores']['Def']==0 for p in periodos),
        trayectorias_con_meta_en_ambas=sum(r['trayectoria']['U_total']==0 for r in filas),
        trayectorias_con_inversion=sum(r['trayectoria']['s_R_total']>0 for r in filas),
        planes_con_inversion=sum(p['indicadores']['s_R']>0 for p in periodos),
        calidad_dentro_tolerancia=sum(e['tolerancia_alcanzada'] for e in calidad),
        calidad_optima_exacta=sum(e['optimo_exacto_segun_solver'] for e in calidad),
        estados_calidad=dict(Counter(e['estado'] for e in calidad)),
        brechas_pct_por_periodo={str(n): dict(
            minimo=min(gaps), maximo=max(gaps), mediana=statistics.median(gaps))
            for n in (1,2) for gaps in [[e['brecha_relativa']*100
                for p in periodos if p['periodo']==n for e in p['resolucion']['etapas'] if e['etapa']=='2_calidad']]},
        incidencias_reloj=sum(e['revision_tiempo_recomendada'] for e in etapas),
        maxima_diferencia_relojes_s=max(abs(e['diferencia_tiempos_s']) for e in etapas),
        tiempo_optimacion_completada_s=sum(e['tiempo_monotono_s'] for e in etapas),
        archivos_completos_preservados_tras_reanudacion=preservados)
    resultado = dict(fecha=datetime.now(ZoneInfo('America/Argentina/Salta')).isoformat(),
        campana=str(CAMPANA.relative_to(ROOT)), auditoria='50 planes y 25 transiciones reconstruidos; sin ejecutar solver',
        criterios=criterios, referencia=por_id['base'], diferencias_frente_base=deltas,
        casos_con_deficits=defectos, trayectorias=filas,
        candidatas_para_validar=[dict(id=k, razon=motivos[k], parametros=por_id[k]['parametros']) for k in candidatas],
        limites=['Una sola semilla por vector; calidad aproximada y estados heredados diferentes.',
                 'No comparar Q de pesos diferentes ni interpretar brecha como calidad del reparto.',
                 'Gamma y eta no quedan identificados: todos participan y todos alcanzan el piso, incluso con esos pesos en cero.',
                 'Las candidatas representan compromisos distintos; no se ha demostrado un vector óptimo.',
                 'La sensibilidad individual no valida combinaciones simultáneas de cambios.'],
        fuentes_sha256=fuentes)
    guardar(OUT/'analisis.json', resultado)
    for k in candidatas:
        guardar(OUT/f'parametros_{k}.json', por_id[k]['parametros'])
    guardar(OUT/'validacion_propuesta.json', dict(configuraciones=candidatas, semillas_nuevas=[2,3],
        reutilizar_semilla_1_de=str(CAMPANA.relative_to(ROOT)), tiempo_por_quincena_s=1800,
        trayectorias_nuevas=6, resoluciones_nuevas=12, presupuesto_nominal_s=21600,
        no_modifica_pesos_predeterminados=True, razones=motivos))
    print(json.dumps(dict(auditoria=resultado['auditoria'], criterios=criterios,
                         candidatas=candidatas), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
