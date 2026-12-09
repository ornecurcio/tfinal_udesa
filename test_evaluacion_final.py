"""Cuatro quincenas: perfil fijo, herencia íntegra, auditoría y reanudación."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ejecutar_evaluacion_final as f
import test_modelo_buceo_revision as b


class EvaluacionFinal(unittest.TestCase):
    def preparar_datos(self, root):
        archivos = []
        for n in range(1, 5):
            largo = n in (1, 3)
            ins = b.instructor(ingreso_acumulado=90000 if n > 1 else 1000,
                historial=[-3], trabajo_previo=[7] if n > 1 else [], no_disponible=[6])
            d = b.datos([ins], [b.grupo(f'q{n}', 14 if largo else 3, ['OW'] if largo else ['BD'])])
            d['ingreso_minimo_general'] = 100*n
            # El perfil explícito debe reemplazar también los pesos de la demanda.
            d['parametros'] = {'rho': 0}
            p = root/f'real{n}.json'
            p.write_text(json.dumps(d))
            archivos.append(p)
        perfil = root/'perfil.json'
        perfil.write_bytes((f.ROOT/'parametros_evaluacion_final.json').read_bytes())
        args = ['--datos', *map(str, archivos), '--parametros', str(perfil),
                '--carpeta', str(root/'campana'), '--tiempo-total', '5', '--hilos', '1']
        return args, archivos

    def test_preparacion_congela_perfil_sin_resolver_ni_inventar_continuidad(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args, archivos = self.preparar_datos(root)
            originales = [p.read_bytes() for p in archivos]
            with patch.object(f.cadena, 'ejecutar_periodo', side_effect=AssertionError('No resolver')):
                self.assertEqual(f.main(args + ['--preparar']), 0)
            self.assertEqual(originales, [p.read_bytes() for p in archivos])
            campana = root/'campana'
            protocolo = f.cadena.leer(campana/'protocolo.json')
            self.assertEqual(protocolo['parametros']['rho'], .4)
            self.assertEqual(protocolo['presupuesto_nominal_total_s'], 20)
            self.assertFalse((campana/'periodo_2/entrada.json').exists())
            entrada = f.cadena.leer(campana/'periodo_1/entrada.json')
            self.assertEqual(entrada['instructores'][0]['ingreso_acumulado'], 0)
            self.assertEqual(entrada['parametros'], protocolo['parametros'])

    def test_rechaza_datos_o_perfil_cambiados_al_reanudar(self):
        for cambiado in ['perfil.json', 'real4.json']:
            with self.subTest(cambiado=cambiado), tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
                root = Path(td)
                args, _ = self.preparar_datos(root)
                f.main(args + ['--preparar'])
                antes = {str(p): p.read_bytes() for p in (root/'campana').rglob('*.json')}
                path = root/cambiado
                d = f.cadena.leer(path)
                if cambiado == 'perfil.json':
                    d['rho'] = .2
                else:
                    d['ingreso_minimo_general'] += 10
                path.write_text(json.dumps(d))
                with self.assertRaisesRegex(RuntimeError, 'Cambiaron código, datos, perfil'):
                    f.main(args + ['--preparar'])
                self.assertEqual(antes, {str(p): p.read_bytes() for p in (root/'campana').rglob('*.json')})

    def test_rechaza_cambio_de_plantel_y_presupuesto_excesivo(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args, archivos = self.preparar_datos(root)
            d = f.cadena.leer(archivos[3])
            d['instructores'][0]['id'] = 'OTRO'
            archivos[3].write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError, 'mismos instructores'):
                f.main(args + ['--preparar'])
            self.assertFalse((root/'campana').exists())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                f.main(args + ['--tiempo-total', '1801', '--preparar'])

    @unittest.skipUnless(b.SOLVER, 'Requiere CPLEX')
    def test_cuatro_periodos_sin_doble_pago_y_reanudacion(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args, archivos = self.preparar_datos(root)
            originales = [p.read_bytes() for p in archivos]
            self.assertEqual(f.main(args), 0)
            campana = root/'campana'
            r = f.cadena.leer(campana/'resultados_auditados.json')
            self.assertTrue(r['completa'])
            self.assertEqual(r['trayectoria']['reservas_cubiertas'], 4)
            self.assertEqual(r['instructores']['S']['acumulado'], 5600)
            self.assertEqual([r['instructores']['S'][f'ingreso_periodo_{n}'] for n in range(1, 5)],
                             [2000, 800, 2000, 800])
            for n in range(2, 5):
                entrada = f.cadena.leer(campana/f'periodo_{n}/entrada.json')
                sig = f.cadena.leer(campana/f'periodo_{n-1}/siguiente.json')
                for campo in ('ingreso_acumulado', 'historial_trabajo', 'trabajo_previo', 'descanso_obligatorio'):
                    self.assertEqual(entrada['instructores'][0][campo], sig['instructores'][0][campo])
                self.assertEqual(entrada['instructores'][0]['no_disponible'], [6])
                self.assertEqual(entrada['ingreso_minimo_general'], 100*n)
                self.assertEqual(entrada['grupos'], f.cadena.leer(archivos[n-1])['grupos'])
                self.assertEqual(entrada['parametros'], r['parametros'])
                cambios = f.cadena.leer(campana/f'construccion_real{n}.json')['cambios']
                self.assertIn(f'original_real{n}', cambios['S']['ingreso_acumulado'])
            antes = {str(p): p.read_bytes() for p in campana.glob('periodo_*/*.json')}
            self.assertEqual(f.main(args), 0)
            self.assertEqual(antes, {str(p): p.read_bytes() for p in campana.glob('periodo_*/*.json')})
            self.assertEqual(originales, [p.read_bytes() for p in archivos])

    @unittest.skipUnless(b.SOLVER, 'Requiere CPLEX')
    def test_interrupcion_en_tercero_conserva_los_dos_primeros(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            args, _ = self.preparar_datos(root)
            ejecutar = f.cadena.ejecutar_periodo
            def interrumpir(carpeta, nombre, entrada, opciones):
                if nombre == 'periodo_3':
                    raise KeyboardInterrupt('Interrupción de prueba')
                return ejecutar(carpeta, nombre, entrada, opciones)
            with patch.object(f.cadena, 'ejecutar_periodo', side_effect=interrumpir):
                with self.assertRaises(KeyboardInterrupt):
                    f.main(args)
            campana = root/'campana'
            self.assertEqual(f.cadena.leer(campana/'estado.json')['periodos_completados'], 2)
            self.assertFalse(f.cadena.leer(campana/'resultados_parciales.json')['completa'])
            antes = {str(p): p.read_bytes() for p in campana.glob('periodo_*/*.json')}
            self.assertEqual(f.main(args), 0)
            for path, contenido in antes.items():
                self.assertEqual(Path(path).read_bytes(), contenido)
            self.assertEqual(f.cadena.leer(campana/'estado.json')['estado'], 'completada')


if __name__ == '__main__':
    unittest.main()
