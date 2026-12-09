#!/usr/bin/env python3
"""Audita las cuatro quincenas y deriva las cifras de la tesis; no optimiza."""
import copy
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
CAMPANA = ROOT/'resultados_revision/campana_08_evaluacion_final'
SALIDA = Path(__file__).resolve().parent


def leer(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    protocolo = leer(CAMPANA/'protocolo.json')
    estado = leer(CAMPANA/'estado.json')
    almacenado = leer(CAMPANA/'resultados_auditados.json')
    assert estado['estado'] == 'completada' and almacenado['completa']
    for nombre, esperado in protocolo['archivos_sha256'].items():
        assert sha(CAMPANA/'fuentes'/nombre) == esperado, nombre
    assert sha(CAMPANA/'modelo_utilizado.py') == protocolo['archivos_sha256']['modelo_buceo_cplex.py']
    assert sha(CAMPANA/'parametros_utilizados.json') == protocolo['perfil_sha256']
    for nombre, esperado in almacenado['fuentes_sha256'].items():
        assert sha(CAMPANA/nombre) == esperado, nombre
    sys.path.insert(0, str(CAMPANA/'fuentes'))
    import modelo_buceo_cplex as modelo  # nombre de la copia archivada
    import ejecutar_encadenamiento as cadena
    import ejecutar_evaluacion_final as ejecutor
    assert Path(modelo.__file__).resolve() == CAMPANA/'fuentes/modelo_buceo_cplex.py'

    reportes = []
    filas = []
    siguiente_anterior = None
    firmas = {str(p.relative_to(ROOT)): sha(p) for p in (
        CAMPANA/'protocolo.json', CAMPANA/'estado.json', CAMPANA/'resultados_auditados.json',
        CAMPANA/'modelo_utilizado.py', CAMPANA/'parametros_utilizados.json', Path(__file__))}
    for nombre in protocolo['archivos_sha256']:
        p = CAMPANA/'fuentes'/nombre
        firmas[str(p.relative_to(ROOT))] = sha(p)
    for n in range(1, 5):
        original = CAMPANA/f'real{n}_original.json'
        assert sha(original) == protocolo['datos_sha256'][f'real{n}']
        demanda = leer(original)
        d = CAMPANA/f'periodo_{n}'
        entrada = leer(d/'entrada.json')
        r, siguiente = cadena.auditar(d)
        if n == 1:
            esperado = copy.deepcopy(demanda)
            for i in esperado['instructores']:
                i['ingreso_acumulado'] = 0
            esperado['parametros'] = protocolo['parametros']
        else:
            esperado, _ = cadena.construir_segunda_entrada(siguiente_anterior, demanda, f'real{n}')
            assert entrada['instructores'] == siguiente_anterior['instructores']
        assert entrada == esperado
        assert r['factibilidad_verificada'] and r['verificacion']['ok']
        assert r['resolucion']['modo'] == 'etapas' and not r['resolucion']['desempate_aplicado']
        for k, v in protocolo['parametros'].items():
            assert r['parametros'][k] == v
        for k, v in [('semilla', 1), ('hilos', 4), ('tiempo_total_s', 1800)]:
            assert r['resolucion']['solver'][k] == v
        asignados = {}
        for i, info in r['instructores'].items():
            for a in info['asignaciones']:
                asignados.setdefault(a['grupo'], {})[i] = a['alumnos']
        partidos = []
        for g in entrada['grupos']:
            equipo = asignados.get(str(g['id']), {})
            if len(equipo) > 1:
                partidos.append(dict(reserva=g['id'], alumnos=g['alumnos'], ruta=g['ruta'], equipo=equipo))
        e1, e2 = r['resolucion']['etapas']
        datos_mentoria = r['mentoria_individual']
        nuevas = r['pago_total_nuevas_reservas']
        total_acumulado = sum(i['ingreso_acumulado'] for i in siguiente['instructores'])
        assert abs(total_acumulado - (sum(i['ingreso_acumulado'] for i in entrada['instructores']) + nuevas)) < .001
        fila = dict(periodo=n, reservas_solicitadas=len(entrada['grupos']),
            alumnos_solicitantes=sum(g['alumnos'] for g in entrada['grupos']),
            cubiertas=r['indicadores']['N'], alumnos_atendidos=r['alumnos_atendidos'],
            pendientes=r['pendientes_detalle'], cobertura_probada=r['cobertura_probada'],
            piso=entrada['ingreso_minimo_general'], minimo_nuevo=r['ingreso_minimo_nuevas_reservas'],
            minimo_acumulado=r['indicadores']['E'], dispersion_acumulada=r['indicadores']['V'],
            por_categoria=r['por_categoria_acumulado'], participacion=r['instructores_con_reservas_nuevas'],
            pago_nuevo_total=nuevas, saldo_total=total_acumulado,
            jornadas_nuevas=r['indicadores']['T'], mentoria_agregada=r['indicadores']['M'],
            fragmentacion=r['indicadores']['F'], reservas_con_varios_instructores=partidos,
            dias_mentoria={i: len(v['dias_mentoria_nueva_quincena']) for i, v in datos_mentoria.items()},
            deficit_mentoria=r['indicadores']['U'], deficit_ingresos=r['indicadores']['Def'],
            exceso_jerarquia=r['indicadores']['s_R'], jerarquia=r['jerarquia_semisenior_initial'],
            jornadas_dentro_quincena=sum(i['jornadas_trabajadas_quincena'] for i in r['instructores'].values()),
            jornadas_heredadas_entrada=sum(len(i['trabajo_previo']) for i in entrada['instructores']),
            jornadas_salida=sum(len(i['trabajo_previo']) for i in siguiente['instructores']),
            dias_libres_min=min(len(i['dias_libres_quincena']) for i in r['instructores'].values()),
            dias_libres_max=max(len(i['dias_libres_quincena']) for i in r['instructores'].values()),
            brecha_calidad_pct=100*e2['brecha_relativa'], estado_calidad=e2['estado'],
            tiempo_etapa1_s=e1['tiempo_s'], tiempo_solver_s=e1['tiempo_s']+e2['tiempo_s'],
            reloj_max_diferencia_s=max(abs(e['diferencia_tiempos_s']) for e in r['resolucion']['etapas']),
            rutas=dict(Counter('+'.join(g['ruta']) for g in demanda['grupos'])),
            tamanos=dict(Counter(g['alumnos'] for g in demanda['grupos'])))
        filas.append(fila)
        reportes.append(r)
        siguiente_anterior = siguiente
        for path in [original, *d.glob('*.json')]:
            firmas[str(path.relative_to(ROOT))] = sha(path)
    recalculado = ejecutor.resumir(reportes, protocolo['parametros'])
    assert recalculado == {k: v for k, v in almacenado.items() if k != 'fuentes_sha256'}
    saldos = almacenado['instructores']
    categorias = []
    for c in modelo.CATEGORIAS:
        valores = [v['acumulado'] for v in saldos.values() if v['categoria'] == c]
        media = sum(valores)/len(valores)
        categorias.append(dict(categoria=c, minimo=min(valores), maximo=max(valores),
            promedio=media, rango=max(valores)-min(valores), rango_sobre_media_pct=100*(max(valores)-min(valores))/media))
    total_reservas = sum(f['reservas_solicitadas'] for f in filas)
    total_alumnos = sum(f['alumnos_solicitantes'] for f in filas)
    total_jornadas = sum(f['jornadas_dentro_quincena'] for f in filas)
    assert total_jornadas == almacenado['trayectoria']['T_total'] - filas[-1]['jornadas_salida']
    cambios_mentoria = [dict(periodo=n, instructor=i, dias=len(v['dias_mentoria_nueva_quincena']),
                            deficit=v['deficit_dias']) for n, r in enumerate(reportes, 1)
                       for i, v in r['mentoria_individual'].items() if v['deficit_dias'] > 0]
    salida = dict(fecha=datetime.now(ZoneInfo('America/Argentina/Salta')).isoformat(),
        auditoria='satisfactoria', nuevas_optimizaciones=False, parametros=protocolo['parametros'],
        periodos=filas, instructores=saldos, categorias_finales=categorias,
        resumen=dict(almacenado['trayectoria'], reservas_solicitadas=total_reservas,
            cobertura_pct=100*almacenado['trayectoria']['reservas_cubiertas']/total_reservas,
            alumnos_solicitantes=total_alumnos,
            alumnos_atendidos_pct=100*almacenado['trayectoria']['alumnos_atendidos']/total_alumnos,
            mentorias_individuales_cumplidas=sum(v['cumple_meta'] for r in reportes for v in r['mentoria_individual'].values()),
            observaciones_mentoria=sum(len(r['mentoria_individual']) for r in reportes),
            deficits_mentoria=cambios_mentoria, ingresos_reconocidos=sum(f['pago_nuevo_total'] for f in filas),
            jornadas_en_56_dias=total_jornadas,
            reduccion_dispersion_inicio_fin_pct=100*(filas[0]['dispersion_acumulada']-filas[-1]['dispersion_acumulada'])/filas[0]['dispersion_acumulada'],
            duracion_total_s=(datetime.fromisoformat(estado['fin'])-datetime.fromisoformat(estado['inicio'])).total_seconds(),
            reloj_max_diferencia_s=max(f['reloj_max_diferencia_s'] for f in filas)),
        fuentes_sha256=firmas,
        limites=['Una trayectoria final; real1 y real2 fueron datos de desarrollo.',
                 'Cobertura probada por período condicionada a su estado, no optimalidad conjunta.',
                 'Todos los planes de calidad terminan por tiempo; no se acredita la tolerancia del 0.5%.',
                 'La dispersión se mide dentro de categorías; el crecimiento del mínimo acumulado no prueba por sí solo más equidad.',
                 'El déficit puntual de mentoría es admisible, pero no prueba un intercambio causal con equidad.',
                 'No hay comparación controlada con reparto manual ni estimación del efecto aislado del acumulado.'])
    SALIDA.mkdir(exist_ok=True)
    (SALIDA/'analisis.json').write_text(json.dumps(salida, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(salida['resumen'], ensure_ascii=False, indent=2))
    for f in filas:
        print('Periodo', f['periodo'], 'rango por categoría', {k: v['dispersion'] for k, v in f['por_categoria'].items()},
              'jornadas calendario', f['jornadas_dentro_quincena'], 'reservas compartidas', f['reservas_con_varios_instructores'])


if __name__ == '__main__':
    main()
