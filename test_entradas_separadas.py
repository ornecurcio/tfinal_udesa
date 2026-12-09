"""Estado único del plantel, demanda independiente y formato de archivo único."""
import contextlib
import copy
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import ejecutar_evaluacion_final as f
import modelo_buceo_cplex as m
import test_modelo_buceo_revision as b
import test_evaluacion_final as pruebas_finales


class EntradasSeparadas(unittest.TestCase):
    def test_separacion_reversible_y_copia_completa_sin_mutacion(self):
        d = b.datos([b.instructor(ingreso_acumulado=1000, no_disponible=[20], idioma='ingles')],
                    [b.grupo('a', 14, ['OW'])])
        d['ingreso_minimo_general'] = 1500
        d['parametros'] = {'rho': .4}
        copia = copy.deepcopy(d)
        estado, reservas = m.separar_datos(d)
        self.assertEqual(m.combinar_estado_y_reservas(estado, reservas), d)
        estado['instructores'][0]['idioma'] = 'espanol'
        reservas['grupos'][0]['alumnos'] = 2
        self.assertEqual(d, copia)

    def test_estado_previo_no_impone_piso_ni_pesos(self):
        estado = {'instructores': [b.instructor(ingreso_acumulado=123)], 'grupos': [],
                  'ingreso_minimo_general': 90000, 'parametros': {'rho': .1}}
        reservas = {'grupos': [], 'ingreso_minimo_general': 16000, 'parametros': {'rho': .4}}
        combinado = m.combinar_estado_y_reservas(estado, reservas)
        self.assertEqual(combinado['instructores'], estado['instructores'])
        self.assertEqual(combinado['ingreso_minimo_general'], 16000)
        self.assertEqual(combinado['parametros'], {'rho': .4})
        for malo in ({'grupos': [], 'instructores': []}, {}, []):
            with self.assertRaises(m.ErrorDeDatos):
                m.combinar_estado_y_reservas(estado, malo)
        with self.assertRaises(m.ErrorDeDatos):
            m.combinar_estado_y_reservas(dict(estado, grupos=[b.grupo('x', 1)]), reservas)

    def archivos(self, root):
        estado = {'instructores': [b.instructor(ingreso_acumulado=1000, no_disponible=[20]) ]}
        reservas = {'grupos': [], 'ingreso_minimo_general': 1500}
        for nombre, d in [('estado.json', estado), ('reservas.json', reservas)]:
            (root/nombre).write_text(json.dumps(d))
        return ['--instructores', str(root/'estado.json'), '--reservas', str(root/'reservas.json')]

    def test_cli_protege_ambas_entradas_y_exige_pareja(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            root = Path(td)
            args = self.archivos(root)
            originales = {p: p.read_bytes() for p in root.glob('*.json')}
            for extra in [['--salida-siguiente', str(root/'estado.json')],
                          ['--salida-reporte', str(root/'reservas.json')],
                          ['--datos', str(root/'reservas.json')]]:
                with patch.object(m, 'resolver', side_effect=AssertionError('No resolver')):
                    with self.assertRaises(SystemExit):
                        m.main(args + extra)
            with self.assertRaises(SystemExit):
                m.main(args[:2] + ['--validar'])
            self.assertEqual(originales, {p: p.read_bytes() for p in originales})
            self.assertEqual(m.main(args + ['--validar']), 0)

    def test_cli_sin_reservas_devuelve_solo_estado(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args = self.archivos(root)
            self.assertIn(m.main(args + ['--salida-reporte', str(root/'reporte.json')]), (0, 2))
            sig = json.loads((root/'instructores_siguiente_reservas.json').read_text())
            self.assertEqual(set(sig), {'instructores'})
            self.assertEqual(sig['instructores'][0]['ingreso_acumulado'], 1000)
            self.assertEqual(sig['instructores'][0]['no_disponible'], [6])

    @unittest.skipUnless(b.SOLVER, 'Requiere CPLEX')
    def test_cli_dos_quincenas_heredan_estado_sin_copiar_bloques(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            self.archivos(root)
            primera = {'grupos': [b.grupo('q1', 14, ['OW'])], 'ingreso_minimo_general': 1500}
            segunda = {'grupos': [b.grupo('q2', 3)], 'ingreso_minimo_general': 700}
            estado = root/'estado.json'
            for n, demanda in enumerate((primera, segunda), 1):
                archivo = root/f'reservas{n}.json'
                archivo.write_text(json.dumps(demanda))
                siguiente = root/f'instructores_siguiente{n}.json'
                self.assertIn(m.main(['--instructores', str(estado), '--reservas', str(archivo),
                    '--salida-siguiente', str(siguiente), '--salida-reporte', str(root/f'reporte{n}.json'),
                    '--tiempo-total', '5', '--hilos', '1']), (0, 2))
                s = json.loads(siguiente.read_text())
                self.assertEqual(set(s), {'instructores'})
                self.assertEqual(s['instructores'][0]['ingreso_acumulado'], 3000 if n == 1 else 3800)
                if n == 1:
                    self.assertEqual([x['dia'] for x in s['instructores'][0]['trabajo_previo']], [1, 2])
                    self.assertEqual(s['instructores'][0]['no_disponible'], [6])
                estado = siguiente

    @unittest.skipUnless(b.SOLVER, 'Requiere CPLEX')
    def test_cadena_separada_copia_estado_integro_en_cuatro_periodos(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args, originales = pruebas_finales.EvaluacionFinal().preparar_datos(root)
            estado, _ = m.separar_datos(f.cadena.leer(originales[0]))
            estado['instructores'][0].update(no_disponible=[20], idioma='ingles')
            (root/'estado.json').write_text(json.dumps(estado))
            for path in originales:
                _, reservas = m.separar_datos(f.cadena.leer(path))
                path.write_text(json.dumps(reservas))
            args = ['--instructores', str(root/'estado.json'), '--reservas', *map(str, originales)] + args[5:]
            self.assertEqual(f.main(args), 0)
            campana = root/'campana'
            r = f.cadena.leer(campana/'resultados_auditados.json')
            self.assertEqual(r['instructores']['S']['acumulado'], 5600)
            for n in range(2, 5):
                heredado = f.cadena.leer(campana/f'periodo_{n-1}/instructores_siguiente.json')
                entrada = f.cadena.leer(campana/f'periodo_{n}/instructores_entrada.json')
                self.assertEqual(entrada, heredado)
                self.assertEqual(entrada['instructores'][0]['idioma'], 'ingles')
            self.assertEqual(f.cadena.leer(campana/'periodo_2/instructores_entrada.json')['instructores'][0]['no_disponible'], [6])
            antes = {p: p.read_bytes() for p in campana.glob('periodo_*/*.json')}
            self.assertEqual(f.main(args), 0)
            self.assertEqual(antes, {p: p.read_bytes() for p in antes})

    def test_reanuda_con_codigo_archivado_tras_actualizar_codigo_actual(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args, _ = pruebas_finales.EvaluacionFinal().preparar_datos(root)
            indice = args.index('--tiempo-total')
            del args[indice:indice + 2]  # También conservar la representación del presupuesto por defecto.
            self.assertEqual(f.main(args + ['--preparar']), 0)
            cambiado = root/'codigo_actual'
            cambiado.mkdir()
            for nombre in f.ARCHIVOS:
                shutil.copy2(f.ROOT/nombre, cambiado/nombre)
            with (cambiado/'ejecutar_evaluacion_final.py').open('a') as out:
                out.write('\n# Cambio posterior a la preparación.\n')
            protocolo = (root/'campana/protocolo.json').read_bytes()
            with patch.object(f, 'ROOT', cambiado):
                self.assertEqual(f.main(args + ['--preparar']), 0)
            self.assertEqual((root/'campana/protocolo.json').read_bytes(), protocolo)


if __name__ == '__main__':
    unittest.main()
