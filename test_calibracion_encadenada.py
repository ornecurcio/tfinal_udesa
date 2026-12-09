"""Protege el diseño experimental y la independencia entre trayectorias."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import calibrar_encadenamiento as c
import test_modelo_buceo_revision as b


class CalibracionEncadenada(unittest.TestCase):
    def test_cubre_todos_los_pesos_sin_duplicar_ni_cambiar_reglas(self):
        plan = c.configuraciones()
        base = plan[0]['parametros']
        self.assertEqual(len(plan), 25)
        self.assertEqual(len({json.dumps(p['parametros'], sort_keys=True) for p in plan}), 25)
        familias = set(c.modelo.CLAVES_PARAMETROS) - {'lambda_dias', 'meta_mentoria'}
        self.assertEqual({p['familia'] for p in plan[1:]}, familias)
        for p in plan[1:]:
            self.assertEqual({k for k in base if base[k] != p['parametros'][k]}, {p['familia']})
            self.assertEqual(p['parametros']['meta_mentoria'], 3)
            self.assertEqual(p['parametros']['lambda_dias'], 0)

    def datos(self, root):
        d1 = b.datos([b.instructor('A', ingreso_acumulado=1000), b.instructor('B')],
                     [b.grupo('q1', 14, ['OW'])])
        d2 = b.datos([b.instructor('A'), b.instructor('B')], [b.grupo('q2', 1)])
        for nombre, d in [('real1', d1), ('real2', d2)]:
            (root/f'{nombre}.json').write_text(json.dumps(d))
        return ['--datos-real1', str(root/'real1.json'), '--datos-real2', str(root/'real2.json'),
                '--carpeta', str(root/'campana'), '--tiempo-total', '5', '--hilos', '1']

    def test_preparar_no_resuelve_ni_modifica_los_datos_originales(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args = self.datos(root)
            originales = {p.name: p.read_bytes() for p in root.glob('*.json')}
            with patch.object(c.subprocess, 'run', side_effect=AssertionError('No debe resolver')):
                self.assertEqual(c.main(args + ['--preparar']), 0)
            self.assertEqual(originales, {p.name: p.read_bytes() for p in root.glob('*.json')})
            self.assertEqual(len(list((root/'campana/entradas').glob('*.json'))), 25)
            for p in (root/'campana/entradas').glob('*.json'):
                self.assertTrue(all(i['ingreso_acumulado'] == 0 for i in c.cadena.leer(p)['instructores']))

    @unittest.skipUnless(b.SOLVER, 'Requiere CPLEX')
    def test_dos_trayectorias_con_herencia_reanudacion_y_guardas(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args = self.datos(root) + ['--seleccionar', 'base', 'mu_bajo']
            self.assertEqual(c.main(args), 0)
            carpeta = root/'campana'
            comparacion = c.cadena.leer(carpeta/'comparacion.json')
            self.assertEqual(comparacion['completadas'], 2)
            for fila in comparacion['trayectorias']:
                self.assertEqual(fila['trayectoria']['cobertura_total'], 2)
                self.assertTrue(fila['trayectoria']['cobertura_probada_ambos'])
                d = carpeta/f"{fila['id']}_s1"
                e2 = c.cadena.leer(d/'periodo_2/entrada.json')
                self.assertEqual(sum(i['ingreso_acumulado'] for i in e2['instructores']), 2000)
                self.assertEqual(sum(len(i['trabajo_previo']) for i in e2['instructores']), 2)
                self.assertEqual(e2['parametros']['mu'], fila['parametros']['mu'])
            archivos = list(carpeta.glob('*_s1/periodo_*/*.json'))
            antes = {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in archivos if p.name != 'entrada.json'}
            self.assertEqual(c.main(args), 0)
            self.assertEqual(antes, {str(p): (p.read_bytes(), p.stat().st_mtime_ns)
                                     for p in archivos if p.name != 'entrada.json'})
            with self.assertRaisesRegex(RuntimeError, 'Cambiaron'):
                c.main(args + ['--tiempo-total', '6'])
            # Un archivo de entrada de otra configuración no puede pasar la auditoría.
            d = carpeta/'mu_bajo_s1'
            entrada = c.cadena.leer(d/'periodo_2/entrada.json')
            entrada['instructores'][0]['ingreso_acumulado'] += 1
            c.cadena.guardar(d/'periodo_2/entrada.json', entrada)
            with self.assertRaises(RuntimeError):
                c.resumen(carpeta, c.cadena.leer(carpeta/'protocolo.json')['plan'])


if __name__ == '__main__':
    unittest.main()
