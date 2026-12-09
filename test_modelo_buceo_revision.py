"""Pruebas del descanso móvil y de las dos etapas ponderadas."""
import contextlib
import io
import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import modelo_buceo_cplex as m


def instructor(id='S', categoria='Senior', historial=None, **kwargs):
    return dict(id=id, categoria=categoria, historial_trabajo=historial or [], **kwargs)


def grupo(id, dia, ruta=None, alumnos=1):
    return dict(id=id, inicio=dia, ruta=ruta or ['BD'], alumnos=alumnos)


def datos(ins=None, gs=None):
    return dict(instructores=ins if ins is not None else [instructor()], grupos=gs or [])


class JerarquiaIngresos(unittest.TestCase):
    def test_lambda_dias_solo_admite_cero(self):
        d = datos()
        d['parametros'] = {'lambda_dias': 1200}
        with self.assertRaisesRegex(m.ErrorDeDatos, 'lambda_dias solo admite 0'):
            m.preparar(d)
        d['parametros']['lambda_dias'] = 0
        self.assertEqual(m.preparar(d)['par']['lambda_dias'], 0)

    def test_exceso_ingreso_sigue_penalizado(self):
        d = datos([instructor('SS','SemiSenior'), instructor('I','Initial')],
                  [grupo('a',1),grupo('b',2),grupo('c',3)])
        a = {'SS':[('a',1)], 'I':[('b',1),('c',1)]}
        ev1 = m.evaluar_plan(m.preparar(d), a)
        d['parametros'] = {'lambda_ingresos': 0}
        ev0 = m.evaluar_plan(m.preparar(d), a)
        self.assertFalse(ev1['errores'])
        self.assertEqual(ev1['s_D'], 1)
        self.assertEqual(ev1['s_R'], 800)
        self.assertEqual(ev0['Q'] - ev1['Q'], 800)

    def test_diseno_completo_omite_lambda_dias(self):
        from calibrar_revision import experimentos
        plan = experimentos()
        self.assertEqual(len(plan), 30)
        for c in plan:
            self.assertNotIn('lambda_dias', c['id'])
            self.assertNotEqual(c['id'], 'exploracion_A_jerarquia_0')
            p = m.preparar(datos(), parametros=c['parametros'])
            self.assertEqual(p['par']['lambda_dias'], 0)

    def test_calibracion_sin_duplicados_y_presupuestos_totales(self):
        from calibrar_revision import experimentos
        plan = experimentos(tiempo_exploracion=600, tiempo_total=1800)
        # Elegir otro rho operativo no debe cambiar el control histórico
        # ni convertir una sensibilidad ya declarada en una repetición.
        with patch.object(m, 'RHO', 0.8):
            self.assertEqual(plan, experimentos(tiempo_exploracion=600, tiempo_total=1800))
        firmas = [(json.dumps(c['parametros'],sort_keys=True),c['semilla'],c['tiempo_total_s'])
                  for c in plan]
        self.assertEqual(len(firmas), len(set(firmas)))
        por_id = {c['id']:c for c in plan}
        base = por_id['exploracion_C00_base']['parametros']['alpha']
        self.assertLess(por_id['exploracion_S_alpha_bajo']['parametros']['alpha'], base)
        self.assertGreater(por_id['exploracion_S_alpha_alto']['parametros']['alpha'], base)
        for c in plan:
            self.assertEqual(c['tiempo_total_s'],600 if c['fase']=='exploracion' else 1800)
        self.assertEqual(sum(c['tiempo_total_s'] for c in plan),8*3600)

class Presupuesto(unittest.TestCase):
    def test_presupuesto_compartido_y_limite_por_etapa(self):
        opc = m.Opciones(tiempo_total=100, tiempo_limite=60)
        with patch.object(m.time, 'perf_counter', return_value=10):
            self.assertEqual(m._opciones_con_presupuesto(opc, 0).tiempo_limite, 60)
        with patch.object(m.time, 'perf_counter', return_value=75):
            self.assertEqual(m._opciones_con_presupuesto(opc, 0).tiempo_limite, 25)
        with patch.object(m.time, 'perf_counter', return_value=100):
            self.assertIsNone(m._opciones_con_presupuesto(opc, 0))
        self.assertEqual(opc.tiempo_limite, 60)

    def test_limites_invalidos(self):
        for campo in ('tiempo_total', 'tiempo_limite'):
            for valor in (0, -1, float('nan'), float('inf')):
                with self.assertRaises(m.ErrorDeDatos):
                    m.resolver(datos(), opciones=m.Opciones(**{campo: valor}))

class Descanso(unittest.TestCase):
    def test_historial_no_se_inventa(self):
        d=datos([dict(id='S',categoria='Senior')])
        with self.assertRaises(m.ErrorDeDatos): m.preparar(d)
        self.assertTrue(m.preparar(d, asumir_historial_libre=True)['par']['advertencias'])

    def test_historial_invalido(self):
        for h in [[1],[-6],[0,0],[True]]:
            with self.assertRaises(m.ErrorDeDatos): m.preparar(datos([instructor(historial=h)]))

    def test_fijos_cruzan_frontera(self):
        with self.assertRaises(m.ErrorDeDatos):
            m.preparar(datos([instructor(historial=list(range(-5,1)), trabajo_previo=[1])]))

    def test_fijos_extension(self):
        with self.assertRaises(m.ErrorDeDatos):
            m.preparar(datos([instructor(trabajo_previo=list(range(15,22)))]))

    def test_verificador_rechaza_doce_consecutivos(self):
        p=m.preparar(datos(gs=[grupo(str(d),d) for d in range(2,14)]))
        e=m.evaluar_plan(p,{'S':[(str(d),1) for d in range(2,14)]})
        self.assertTrue(e['errores'])

    def test_seis_si_siete_no(self):
        p=m.preparar(datos(gs=[grupo(str(d),d) for d in range(1,8)]))
        self.assertFalse(m.evaluar_plan(p,{'S':[(str(d),1) for d in range(1,7)]})['errores'])
        self.assertTrue(m.evaluar_plan(p,{'S':[(str(d),1) for d in range(1,8)]})['errores'])

    def test_descanso_postprogresion(self):
        p=m.preparar(datos(gs=[grupo('a',1,['OW','AOW']),grupo('b',6)]))
        self.assertTrue(m.evaluar_plan(p,{'S':[('a',1),('b',1)]})['errores'])

    def test_encadenamiento(self):
        p=m.preparar(datos(gs=[grupo('a',10,['BD','OW','AOW'])]))
        siguiente=m.generar_entrada_siguiente(p,{'S':[('a',1)]})
        i=siguiente['instructores'][0]
        self.assertEqual(i['historial_trabajo'],[-4,-3,-2,-1,0])
        self.assertEqual([x['dia'] for x in i['trabajo_previo']],[1])
        self.assertEqual(i['descanso_obligatorio'],[2])
        m.preparar(siguiente)

    def test_mentoria_individual(self):
        p=m.preparar(datos([instructor(),instructor('I','Initial'),instructor('I2','Initial')],
                          [grupo('a',14,['OW'],2)]))
        e=m.evaluar_plan(p,{'S':[('a',1)],'I':[('a',1)]})
        self.assertEqual(e['M'],3)
        self.assertEqual(e['mentoria_individual']['I']['dias_mentoria_nueva_quincena'],[14])
        self.assertEqual(e['mentoria_individual']['I']['proporcion_mentoria_nueva'],1)
        self.assertIsNone(e['mentoria_individual']['I2']['proporcion_mentoria_nueva'])


class Reportes(unittest.TestCase):
    def detalle(self, estado, brecha, solver_s=10, medido_s=10, solucion=True):
        mdl=SimpleNamespace(solve_details=SimpleNamespace(
            status=estado, mip_relative_gap=brecha, time=solver_s))
        sol=SimpleNamespace(objective_value=100) if solucion else None
        return m._detalle_etapa(mdl,'2_calidad',sol,medido_s)

    def test_tolerancia_no_es_exactitud(self):
        d=self.detalle('integer optimal, tolerance',0.005)
        self.assertTrue(d['tolerancia_alcanzada'])
        self.assertFalse(d['optimo_exacto_segun_solver'])
        self.assertTrue(self.detalle('integer optimal solution',0)['optimo_exacto_segun_solver'])

    def test_limite_tiempo_puede_ser_factible(self):
        d=self.detalle('time limit exceeded',0.02)
        self.assertTrue(d['factible'])
        self.assertFalse(d['tolerancia_alcanzada'])
        self.assertFalse(d['optimo_exacto_segun_solver'])

    def test_preserva_tiempos_discrepantes(self):
        d=self.detalle('time limit exceeded',0.04,1214,169)
        self.assertEqual(d['tiempo_s'],1214)
        self.assertEqual(d['tiempo_cplex_s'],1214)
        self.assertEqual(d['tiempo_monotono_s'],169)
        self.assertTrue(d['revision_tiempo_recomendada'])
        self.assertFalse(self.detalle('integer optimal solution',0)['revision_tiempo_recomendada'])

    def test_medicion_rodea_solve(self):
        sol=SimpleNamespace(objective_value=5)
        mdl=SimpleNamespace(solve=lambda **kwargs:sol,solve_details=SimpleNamespace(
            status='integer optimal solution',mip_relative_gap=0,time=2))
        with patch.object(m.time,'perf_counter',side_effect=[100,102]):
            salida,d=m._resolver_etapa(mdl,'1_cobertura',False)
        self.assertIs(salida,sol)
        self.assertEqual(d['tiempo_monotono_s'],2)


class SalidaDiasLibres(unittest.TestCase):
    def test_libres_separan_bloqueos_y_descansos(self):
        p=m.preparar(datos([instructor(trabajo_previo=[1], descanso_obligatorio=[2],
                                      no_disponible=[3])], [grupo('a',4,['OW','AOW'])]))
        d=m._dias_libres_por_instructor(p,{'S':[('a',1)]})['S']
        self.assertEqual(d['dias_sin_trabajo_quincena'],[2,3,9,10,11,12,13,14])
        self.assertEqual(d['dias_libres_quincena'],[2,9,10,11,12,13,14])
        self.assertEqual(d['descansos_obligatorios_quincena'],[2,9])
        self.assertEqual(d['otras_indisponibilidades_quincena'],[3])

    def test_reporte_nombre_fecha_local_y_colision(self):
        inicio=m.datetime(2026,11,24,1,2,3,tzinfo=m.timezone.utc)
        with tempfile.TemporaryDirectory() as td:
            nombre=m._nombre_reporte(inicio,Path(td))
            self.assertEqual(Path(nombre).name,'Plan_Buceo_2026-11-23_22-02-03.json')
            Path(nombre).write_text('original')
            otro=m._nombre_reporte(inicio,Path(td))
            self.assertEqual(Path(otro).name,'Plan_Buceo_2026-11-23_22-02-03_02.json')
            self.assertEqual(Path(nombre).read_text(),'original')
        self.assertEqual(m._fecha_reporte(inicio.isoformat())['fecha_hora_local'],
                         '2026-11-23T22:02:03-03:00')

    def test_sin_reservas_reporte_y_consola(self):
        import json
        with tempfile.TemporaryDirectory() as td:
            salida=io.StringIO()
            destino=Path(td)/'elegido.json'
            with contextlib.redirect_stdout(salida):
                r=m.resolver(datos([instructor(no_disponible=[3])]),
                             salida_reporte=str(destino),salida_siguiente=str(Path(td)/'sig.json'))
            self.assertEqual(json.loads(destino.read_text())['instructores']['S']['dias_libres_quincena'],
                             [1,2,4,5,6,7,8,9,10,11,12,13,14])
            self.assertIn('días libres: 1, 2, 4',salida.getvalue())
            self.assertIn('Otras indisponibilidades: 3',salida.getvalue())
            self.assertEqual(r['zona_horaria_reporte'],'America/Argentina/Salta')


try:
    import cplex
    from docplex.mp.model import Model
    SOLVER=True
except ImportError:
    SOLVER=False


@unittest.skipUnless(SOLVER,'Requiere DOcplex y CPLEX')
class Solver(unittest.TestCase):
    def resolver(self,d,**opts):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            return m.resolver(d, opciones=m.Opciones(tiempo_limite=20,**opts),
                              salida_reporte=str(Path(td)/'reporte.json'),
                              salida_siguiente=str(Path(td)/'siguiente.json'))

    def test_dos_etapas_y_seis_de_siete(self):
        r=self.resolver(datos(gs=[grupo(str(d),d) for d in range(1,8)]),desempate=True)
        self.assertEqual(len(r['resolucion']['etapas']),2)
        self.assertEqual(r['indicadores']['N'],6)
        self.assertFalse(r['resolucion']['desempate_aplicado'])
        self.assertTrue(r['verificacion']['ok'])
        self.assertEqual(r['resolucion']['solver']['brecha_relativa'],0.005)
        self.assertTrue(r['factibilidad_verificada'])
        i=r['instructores']['S']
        self.assertEqual(set(i['dias_libres_quincena']),
                         set(range(1,15))-set(i['dias_trabajados_quincena']))
        self.assertIn('fecha_hora_local',r)
        self.assertTrue(r['tolerancias_alcanzadas'])
        for e in r['resolucion']['etapas']:
            self.assertGreaterEqual(e['tiempo_monotono_s'],0)
            self.assertIn('optimo_exacto_segun_solver',e)

    def test_agotamiento_conserva_plan_de_primera_etapa(self):
        with patch.object(m, '_opciones_con_presupuesto',
                          side_effect=[m.Opciones(tiempo_limite=20), None]):
            r = self.resolver(datos(gs=[grupo('a', 1)]))
        self.assertTrue(r['factibilidad_verificada'])
        self.assertFalse(r['tolerancias_alcanzadas'])

    def test_historial_impide_trabajar_dia_uno(self):
        r=self.resolver(datos([instructor(historial=list(range(-5,1)))],[grupo('a',1)]))
        self.assertEqual(r['indicadores']['N'],0)
        self.assertTrue(r['verificacion']['ok'])

    def test_initial_trabaja_mas_dias_y_gana_menos(self):
        d = datos([instructor('SS','SemiSenior',no_disponible=[2,3]),
                   instructor('I','Initial',no_disponible=[1])],
                  [grupo('a',1,alumnos=3),grupo('b',2),grupo('c',3)])
        r = self.resolver(d)
        self.assertEqual(r['indicadores']['N'], 3)
        self.assertEqual(r['indicadores']['s_D'], 1)
        self.assertEqual(r['indicadores']['s_R'], 0)
        self.assertTrue(r['verificacion']['ok'])
        self.assertGreater(r['instructores']['I']['jornadas_trabajadas_quincena'],
                           r['instructores']['SS']['jornadas_trabajadas_quincena'])
        self.assertLess(r['instructores']['I']['ingresos_nuevos'],
                        r['instructores']['SS']['ingresos_nuevos'])
        self.assertFalse(r['jerarquia_semisenior_initial']['jerarquia_dias_activa'])
        self.assertTrue(r['jerarquia_semisenior_initial']['activa'])

    def test_jerarquia_ingresos_es_flexible(self):
        d = datos([instructor('SS','SemiSenior',no_disponible=[1]),
                   instructor('I','Initial')], [grupo('a',1)])
        r = self.resolver(d)
        self.assertEqual(r['indicadores']['N'], 1)
        self.assertEqual(r['indicadores']['s_R'], 800)
        self.assertTrue(r['verificacion']['ok'])

    def test_integridad_en_solver(self):
        # Fijar cada reparto verifica la región factible, independientemente del objetivo.
        from docplex.mp.model import Model
        casos = [
            (3, [('SS', 'SemiSenior', 2), ('I', 'Initial', 1)], False),
            (4, [('SS', 'SemiSenior', 3), ('I', 'Initial', 1)], False),
            (4, [('S', 'Senior', 2), ('I', 'Initial', 2)], False),
            (4, [('S', 'Senior', 4)], True),
            (4, [('S', 'Senior', 3), ('I', 'Initial', 1)], True),
            (5, [('S', 'Senior', 2), ('SS', 'SemiSenior', 3)], True),
            (6, [('S', 'Senior', 4), ('I', 'Initial', 2)], True),
            (6, [('SS', 'SemiSenior', 3), ('SS2', 'SemiSenior', 3)], True),
            (8, [('S', 'Senior', 3), ('S2', 'Senior', 3),
                 ('I', 'Initial', 1), ('I2', 'Initial', 1)], True),
        ]
        for n, equipo, esperado in casos:
            with self.subTest(n=n, equipo=equipo):
                p = m.preparar(datos([instructor(i,c) for i,c,_ in equipo],
                                     [grupo('a',1,alumnos=n)]))
                mod = m.construir_modelo(p, Model)
                mdl = mod['mdl']
                try:
                    mdl.parameters.timelimit = 5
                    for i, _, cantidad in equipo:
                        mdl.add_constraint(mod['m'][i,'a'] == cantidad)
                    self.assertEqual(mdl.solve() is not None, esperado)
                    ev = m.evaluar_plan(p, {i:[('a',cantidad)] for i,_,cantidad in equipo})
                    self.assertEqual(not ev['errores'], esperado)
                finally:
                    mdl.end()

    def test_pesos_permiten_intercambio(self):
        # Dos Initial: el segundo fija E=0; alfa alto favorece mentoría
        # aunque exige una jornada extra y fragmentar una reserva.
        d=datos([instructor(),instructor('I','Initial'),instructor('I2','Initial',no_disponible=list(range(1,22)))],
                [grupo('a',1,alumnos=4)])
        d['parametros']={'gamma':dict.fromkeys(m.CATEGORIAS,0),'rho':0,'eta':0,
                         'lambda_dias':0,'lambda_ingresos':0,'beta':0,'kappa':100,'alpha':0,'mu':0}
        r0=self.resolver(d)
        d['parametros']['alpha']=1000
        r1=self.resolver(d)
        self.assertEqual(r0['indicadores']['M'],0)
        self.assertEqual(r1['indicadores']['M'],1)
        self.assertTrue(r1['verificacion']['ok'])

if __name__=='__main__': unittest.main()
