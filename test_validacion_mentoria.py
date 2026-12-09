"""Controles del diseño comparativo de pesos de mentoría y del ejecutor."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import calibrar_revision as c
import test_modelo_buceo_revision as base


class DisenoValidacion(unittest.TestCase):
    def test_comparaciones_y_presupuesto_sin_repetir_exploracion(self):
        plan=c.experimentos(diseno='validacion-mentoria')
        self.assertEqual(len(plan),14)
        self.assertEqual(sum(x['tiempo_total_s'] for x in plan),10800)
        def clave(x):
            return json.dumps(x['parametros'],sort_keys=True),x['semilla'],x['tiempo_total_s']
        self.assertEqual(len({clave(x) for x in plan}),14)
        self.assertFalse({clave(x) for x in plan}&{clave(x) for x in c.experimentos(diseno='exploracion-mentoria')})
        semillas=[x for x in plan if x['fase']=='estabilidad']
        self.assertEqual({(x['parametros']['mu'],x['semilla']) for x in semillas},{(100,2),(100,3),(400,2),(400,3)})
        self.assertTrue(all(x['tiempo_total_s']==600 for x in semillas))
        largos=[x for x in plan if x['fase']=='validacion']
        self.assertEqual({x['parametros']['mu'] for x in largos},{100,400})
        self.assertTrue(all(x['tiempo_total_s']==1800 and x['semilla']==1 for x in largos))
        for x in plan:
            self.assertEqual(x['parametros']['meta_mentoria'],3)
            self.assertEqual(x['parametros']['lambda_dias'],0)

    def test_rechaza_presupuesto_mayor_30_minutos(self):
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
            c.main(['--diseno','validacion-mentoria','--tiempo-total','1801','--preparar'])

    @unittest.skipUnless(base.SOLVER,'Requiere DOcplex y CPLEX')
    def test_ejecucion_real_y_reanudacion_con_datos_pequenos(self):
        with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
            root=Path(td); datos=root/'datos.json';campana=root/'campana'
            datos.write_text(json.dumps(base.datos([base.instructor(),base.instructor('I','Initial')],
                                [base.grupo('a',1,alumnos=4)])))
            args=['--datos',str(datos),'--carpeta',str(campana),'--diseno','validacion-mentoria',
                  '--tiempo-exploracion','3','--tiempo-total','5','--hilos','1']
            self.assertEqual(c.main(args),0)
            antes={str(p.relative_to(campana)):p.read_bytes() for p in campana.glob('*/ejecucion.json')}
            self.assertEqual(len(antes),14)
            self.assertTrue(all(json.loads(v)['estado']=='completada' for v in antes.values()))
            self.assertEqual(c.main(args),0)
            despues={str(p.relative_to(campana)):p.read_bytes() for p in campana.glob('*/ejecucion.json')}
            self.assertEqual(antes,despues)
            self.assertFalse(list(campana.glob('*/intento_*')))


if __name__=='__main__': unittest.main()
