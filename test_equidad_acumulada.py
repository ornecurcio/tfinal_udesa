"""Equidad acumulada, reconocimiento único y continuidad entre quincenas."""
import contextlib
import copy
import io
import itertools
import json
from pathlib import Path
import tempfile
import unittest

import modelo_buceo_cplex as m
import test_modelo_buceo_revision as b


class RegistroAcumulado(unittest.TestCase):
    def test_validacion_y_inicio_registro(self):
        for v in (-1,True,None,'100',float('nan'),float('inf')):
            with self.subTest(v=v),self.assertRaises(m.ErrorDeDatos):
                m.preparar(b.datos([b.instructor(ingreso_acumulado=v)]))
        p=m.preparar(b.datos())
        self.assertEqual(p['ingreso_acumulado'],{'S':0})
        self.assertEqual(p['inicio_registro_ingresos'],['S'])
        self.assertTrue(any('ingreso_acumulado' in a for a in p['par']['advertencias']))

    def test_progresion_se_reconoce_una_vez_y_no_muta_entrada(self):
        d=b.datos([b.instructor(ingreso_acumulado=1000.25)],
                  [b.grupo('p',10,['BD','OW','AOW'])]);original=copy.deepcopy(d)
        p=m.preparar(d);asign={'S':[('p',1)]}
        s=m.generar_entrada_siguiente(p,asign)
        self.assertEqual(s['instructores'][0]['ingreso_acumulado'],6580.25)
        self.assertEqual(s,m.generar_entrada_siguiente(p,asign))
        self.assertEqual(d,original)
        self.assertEqual(s['instructores'][0]['trabajo_previo'][0]['dia'],1)
        s2=m.generar_entrada_siguiente(m.preparar(s),{})
        self.assertEqual(s2['instructores'][0]['ingreso_acumulado'],6580.25)
        self.assertEqual(s2['instructores'][0]['trabajo_previo'],[])

    def test_piso_y_jerarquia_son_de_ingresos_nuevos(self):
        d=b.datos([b.instructor('SS','SemiSenior',ingreso_acumulado=50000),
                   b.instructor('I','Initial',ingreso_acumulado=100000)], [b.grupo('a',1)])
        d['ingreso_minimo_general']=800
        e=m.evaluar_plan(m.preparar(d),{'I':[('a',1)]})
        self.assertFalse(e['errores']);self.assertEqual(e['Def'],800)
        self.assertEqual(e['s_R'],800)
        self.assertEqual(e['E'],50000)
        self.assertEqual(e['minimo_ingreso_nuevo'],0)

    def test_saldos_comunes_no_inflan_calidad_ni_cota(self):
        d=b.datos([b.instructor('A',ingreso_acumulado=2000),b.instructor('B',ingreso_acumulado=0)],
                  [b.grupo('a',1),b.grupo('b',2)])
        p=m.preparar(d);a={'B':[('a',1),('b',1)]};e=m.evaluar_plan(p,a)
        d2=copy.deepcopy(d)
        for i in d2['instructores']:i['ingreso_acumulado']+=1000000
        p2=m.preparar(d2);e2=m.evaluar_plan(p2,a)
        self.assertEqual(e['Q'],e2['Q']);self.assertEqual(p['B'],p2['B'])
        self.assertEqual(e2['E']-e['E'],1000000)
        # Cota de rango y prioridad de cobertura, con acumulados desiguales.
        planes=[]
        for opciones in itertools.product((None,'A','B'),repeat=2):
            asign={i:[] for i in p['I']}
            for g,i in zip(p['G'],opciones):
                if i:asign[i].append((g,1))
            ev=m.evaluar_plan(p,asign);self.assertFalse(ev['errores']);planes.append(ev)
        self.assertLessEqual(max(x['Q'] for x in planes)-min(x['Q'] for x in planes),p['B'])
        for x,y in itertools.product(planes,repeat=2):
            if x['N']>y['N']:self.assertGreater(x['Z'],y['Z'])

    def test_sin_reservas_conserva_saldos_en_ambas_salidas(self):
        d=b.datos([b.instructor('A',ingreso_acumulado=1234.56),b.instructor('B',ingreso_acumulado=4567)])
        with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
            r=m.resolver(d,salida_reporte=str(Path(td)/'r.json'),salida_siguiente=str(Path(td)/'s.json'))
            s=json.loads((Path(td)/'s.json').read_text())
        self.assertEqual(r['instructores']['A']['ingreso_acumulado'],1234.56)
        self.assertEqual(s['instructores'][0]['ingreso_acumulado'],1234.56)
        self.assertEqual(r['indicadores']['Q'],0)
        self.assertEqual(r['ingreso_minimo_global'],1234.56)
        self.assertEqual(r['ingreso_minimo_nuevas_reservas'],0)


@unittest.skipUnless(b.SOLVER,'Requiere DOcplex y CPLEX')
class SolverAcumulado(unittest.TestCase):
    def resolver(self,d,modo='etapas',**par):
        with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
            r=m.resolver(d,parametros=par or None,opciones=m.Opciones(modo=modo,tiempo_total=5,brecha=0,brecha_abs=0),
                         salida_reporte=str(Path(td)/'r.json'),salida_siguiente=str(Path(td)/'s.json'))
            s=json.loads((Path(td)/'s.json').read_text())
        self.assertTrue(r['verificacion']['ok'])
        return r,s

    def test_asigna_a_quien_tiene_menor_acumulado(self):
        for favorecido in ('A','B'):
            d=b.datos([b.instructor(i,ingreso_acumulado=0 if i==favorecido else 2000) for i in ('A','B')],
                      [b.grupo('a',1)])
            r,s=self.resolver(d,rho=0)
            self.assertEqual(r['instructores'][favorecido]['ingresos_nuevos'],800)
            self.assertEqual(r['ingreso_minimo_global'],800)
            self.assertEqual(r['ingreso_minimo_nuevas_reservas'],0)
            for i in s['instructores']:
                self.assertEqual(i['ingreso_acumulado'],r['instructores'][i['id']]['ingreso_acumulado'])

    def test_dispersion_usa_acumulados_aunque_el_minimo_no_mejore(self):
        d=b.datos([b.instructor('A',ingreso_acumulado=2000),b.instructor('B',ingreso_acumulado=0),
                   b.instructor('I','Initial',ingreso_acumulado=0,no_disponible=list(range(1,22)))],
                  [b.grupo('a',1)])
        r,_=self.resolver(d)
        self.assertEqual(r['indicadores']['E'],0)
        self.assertEqual(r['instructores']['B']['ingresos_nuevos'],800)
        self.assertEqual(r['indicadores']['V'],1200)
        self.assertEqual(r['equidad_acumulada']['cambio_dispersion'],-800)

    def test_dos_quincenas_compensan_y_tercera_conserva(self):
        d=b.datos([b.instructor('A',ingreso_acumulado=0),b.instructor('B',ingreso_acumulado=0)],
                  [b.grupo('a',1)])
        r1,s1=self.resolver(d)
        ganador=next(i for i,v in r1['instructores'].items() if v['ingresos_nuevos'])
        s1['grupos']=[b.grupo('b',1)]
        r2,s2=self.resolver(s1)
        self.assertEqual(r2['instructores'][ganador]['ingresos_nuevos'],0)
        self.assertEqual([v['ingreso_acumulado'] for v in r2['instructores'].values()],[800,800])
        s3=m.generar_entrada_siguiente(m.preparar(s2),{})
        self.assertEqual([i['ingreso_acumulado'] for i in s3['instructores']],[800,800])

    def test_solver_calidad_invariante_a_traslacion_comun(self):
        for modo in ('etapas','unico'):
            with self.subTest(modo=modo):
                resultados=[]
                for extra in (0,1000000):
                    d=b.datos([b.instructor('A',ingreso_acumulado=extra+2000),b.instructor('B',ingreso_acumulado=extra)],
                              [b.grupo('a',1)])
                    r,_=self.resolver(d,modo=modo);resultados.append(r)
                self.assertEqual(resultados[0]['indicadores']['Q'],resultados[1]['indicadores']['Q'])
                self.assertEqual(resultados[0]['resolucion']['huella_plan'],resultados[1]['resolucion']['huella_plan'])


if __name__=='__main__':unittest.main()
