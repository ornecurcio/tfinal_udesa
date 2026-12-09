"""Casos de borde de la meta flexible de mentoría individual."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import modelo_buceo_cplex as m
import test_modelo_buceo_revision as base
from calibrar_revision import experimentos


class DatosMentoria(unittest.TestCase):
    def test_parametros_invalidos(self):
        for clave, valores in [('meta_mentoria',[-1,15,3.5,True,'3',None]),
                               ('mu',[-1,float('nan'),float('inf'),True])]:
            for valor in valores:
                with self.subTest(clave=clave,valor=valor), self.assertRaises(m.ErrorDeDatos):
                    m.preparar(base.datos(),parametros={clave:valor})

    def test_exploracion_cuatro_pesos_comparables(self):
        plan=experimentos(diseno='exploracion-mentoria')
        self.assertEqual([c['parametros']['mu'] for c in plan],[0,100,200,400])
        self.assertEqual(sum(c['tiempo_total_s'] for c in plan),2400)
        self.assertEqual(len({c['id'] for c in plan}),4)
        sin_mu=[{k:v for k,v in c['parametros'].items() if k!='mu'} for c in plan]
        self.assertTrue(all(p==sin_mu[0] for p in sin_mu))
        self.assertTrue(all(c['semilla']==1 and c['parametros']['meta_mentoria']==3 for c in plan))

    def test_sin_reservas_informa_deficit_y_conserva_parametros(self):
        d=base.datos([base.instructor('I','Initial')])
        d['parametros']={'mu':100,'meta_mentoria':3}
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()) as salida:
            r=m.resolver(d,salida_reporte=str(Path(td)/'r.json'),salida_siguiente=str(Path(td)/'s.json'))
            self.assertEqual(r['deficit_mentoria'],3)
            self.assertEqual(r['indicadores']['Q'],-300)
            self.assertEqual(r['mentoria_individual']['I']['deficit_dias'],3)
            self.assertIn('faltan=3',salida.getvalue())
            siguiente=json.loads((Path(td)/'s.json').read_text())
            self.assertEqual(siguiente['parametros'],d['parametros'])


@unittest.skipUnless(base.SOLVER,'Requiere DOcplex y CPLEX')
class SolverMentoria(unittest.TestCase):
    def comprobar_fijo(self,d,asignaciones,esperados,mu=200,meta=3):
        from docplex.mp.model import Model
        p=m.preparar(d,parametros={'mu':mu,'meta_mentoria':meta,'alpha':0})
        mod=m.construir_modelo(p,Model);mdl=mod['mdl']
        try:
            mdl.parameters.timelimit=5
            mdl.parameters.mip.tolerances.mipgap=0
            mdl.parameters.mip.tolerances.absmipgap=0
            for (i,g),var in mod['m'].items():
                mdl.add_constraint(var==dict(asignaciones.get(i,[])).get(g,0))
            mdl.maximize(mod['Q']);sol=mdl.solve()
            self.assertIsNotNone(sol,'La meta flexible no debe eliminar el plan fijado.')
            ev=m.evaluar_plan(p,asignaciones)
            self.assertFalse(ev['errores'])
            self.assertAlmostEqual(sol.objective_value,ev['Q'],places=5)
            for i,dias in esperados.items():
                self.assertEqual(len(ev['mentoria_individual'][i]['dias_mentoria_nueva_quincena']),dias)
                self.assertEqual(ev['mentoria_individual'][i]['deficit_dias'],max(0,meta-dias))
                if i in mod['dias_mentoria_individual']:
                    self.assertAlmostEqual(sol.get_value(mod['dias_mentoria_individual'][i]),dias)
            self.assertGreaterEqual(p['B'],abs(ev['Q']))
            return ev
        finally:
            mdl.end()

    def test_cero_dos_tres_y_mas_dias(self):
        for dias in [0,2,3,4]:
            with self.subTest(dias=dias):
                d=base.datos([base.instructor(),base.instructor('I','Initial')],
                             [base.grupo(str(j),j,alumnos=4) for j in range(1,5)])
                a={'S':[(str(j),3 if j<=dias else 4) for j in range(1,5)],
                   'I':[(str(j),1) for j in range(1,dias+1)]}
                self.comprobar_fijo(d,a,{'I':dias})

    def test_mu_cero_no_penaliza_y_meta_cero_desactiva(self):
        d=base.datos([base.instructor(),base.instructor('I','Initial')],[base.grupo('a',1,alumnos=4)])
        a={'S':[('a',4)],'I':[]}
        ev0=self.comprobar_fijo(d,a,{'I':0},mu=0)
        ev1=self.comprobar_fijo(d,a,{'I':0},mu=200)
        ev2=self.comprobar_fijo(d,a,{'I':0},mu=200,meta=0)
        self.assertEqual(ev0['Q']-ev1['Q'],600)
        self.assertEqual(ev0['Q'],ev2['Q'])

    def test_dias_posteriores_al_14_no_cumplen_meta(self):
        d=base.datos([base.instructor(),base.instructor('I','Initial')],
                     [base.grupo('a',14,['OW'],4)])
        ev=self.comprobar_fijo(d,{'S':[('a',3)],'I':[('a',1)]},{'I':1})
        self.assertEqual(ev['M'],3)
        self.assertEqual(ev['U'],2)

    def test_varias_reservas_y_seniors_no_duplican_dias(self):
        d=base.datos([base.instructor(),base.instructor('S2'),base.instructor('I','Initial')],
                     [base.grupo('a',1,alumnos=3),base.grupo('b',1,alumnos=3),
                      base.grupo('c',1),base.grupo('d',1)])
        self.comprobar_fijo(d,{'S':[('a',3)],'S2':[('b',3)],'I':[('c',1),('d',1)]},{'I':1})

    def test_otra_sesion_o_senior_ausente_no_cuentan(self):
        for variante in ['otra_sesion','ausente']:
            with self.subTest(variante=variante):
                d=base.datos([base.instructor(no_disponible=[1] if variante=='ausente' else []),
                              base.instructor('I','Initial')],
                             [base.grupo('a',1),base.grupo('b',1)])
                for g in d['grupos']:g['compartible']=False
                asign={'I':[('b',1)],'S':[('a',1)] if variante=='otra_sesion' else []}
                self.comprobar_fijo(d,asign,{'I':0})

    def test_sin_senior_sin_initial_y_solo_herencia(self):
        self.comprobar_fijo(base.datos([base.instructor('I','Initial')],[base.grupo('a',1)]),
                            {'I':[('a',1)]},{'I':0})
        self.comprobar_fijo(base.datos(gs=[base.grupo('a',1)]),{'S':[('a',1)]},{})
        d=base.datos([base.instructor(trabajo_previo=[1]),
                      base.instructor('I','Initial',trabajo_previo=[1])],[base.grupo('a',2)])
        self.comprobar_fijo(d,{'S':[('a',1)],'I':[]},{'I':0})

    def test_penalizacion_individual_actua_con_alpha_cero(self):
        d=base.datos([base.instructor(),base.instructor('I1','Initial'),base.instructor('I2','Initial'),
                      base.instructor('I3','Initial',no_disponible=list(range(1,22)))],
                     [base.grupo(str(j),j,alumnos=4) for j in range(1,4)])
        comunes={'gamma':dict.fromkeys(m.CATEGORIAS,0),'rho':0,'eta':0,'lambda_ingresos':0,
                 'beta':0,'kappa':100,'alpha':0,'meta_mentoria':1}
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            resultados=[]
            for mu in [0,200]:
                r=m.resolver(d,parametros=dict(comunes,mu=mu),
                             opciones=m.Opciones(tiempo_total=10,brecha=0,brecha_abs=0),
                             salida_reporte=str(Path(td)/f'r{mu}.json'),
                             salida_siguiente=str(Path(td)/f's{mu}.json'))
                self.assertTrue(r['verificacion']['ok'])
                self.assertEqual(r['indicadores']['N'],3)
                self.assertEqual(len(r['resolucion']['etapas']),2)
                resultados.append(r)
            self.assertEqual(resultados[0]['indicadores']['M'],0)
            self.assertEqual(resultados[1]['indicadores']['M'],2)
            self.assertEqual(resultados[1]['deficit_mentoria'],1)
            for i in ['I1','I2']:self.assertTrue(resultados[1]['mentoria_individual'][i]['cumple_meta'])
            self.assertFalse(resultados[1]['mentoria_individual']['I3']['cumple_meta'])


if __name__=='__main__':unittest.main()
