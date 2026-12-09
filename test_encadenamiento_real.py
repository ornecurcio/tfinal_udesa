"""Traslado coherente del estado y ejecución de dos períodos consecutivos."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

import ejecutar_encadenamiento as e
import modelo_buceo_cplex as m
import test_modelo_buceo_revision as b


class EncadenamientoReal(unittest.TestCase):
    def siguiente(self):
        d=b.datos([b.instructor(ingreso_acumulado=1000)], [b.grupo('curso',14,['OW'])])
        d['ingreso_minimo_general']=1500
        return m.generar_entrada_siguiente(m.preparar(d),{'S':[('curso',1)]})

    def test_traslada_estado_completo_y_preserva_demanda_piso_y_bloqueos(self):
        sig=self.siguiente()
        demanda=b.datos([b.instructor(historial=[-1],trabajo_previo=[3],no_disponible=[4])],
                         [b.grupo('nueva',5)])
        demanda['ingreso_minimo_general']=2000
        copia_sig=copy.deepcopy(sig);copia_demanda=copy.deepcopy(demanda)
        siguiente,cambios=e.construir_segunda_entrada(sig,demanda)
        i=siguiente['instructores'][0]
        self.assertEqual(i['ingreso_acumulado'],3000)
        self.assertEqual(i['historial_trabajo'],[0])
        self.assertEqual([x['dia'] for x in i['trabajo_previo']],[1,2])
        self.assertEqual(i['no_disponible'],[4])
        self.assertEqual(siguiente['ingreso_minimo_general'],2000)
        self.assertEqual(siguiente['grupos'],demanda['grupos'])
        self.assertIn('trabajo_previo',cambios['S'])
        self.assertEqual(sig,copia_sig);self.assertEqual(demanda,copia_demanda)

    def test_rechaza_planteles_y_categorias_incompatibles(self):
        for ins in ([b.instructor('Otro')],[b.instructor(categoria='Initial')],
                    [b.instructor(),b.instructor()]):
            with self.subTest(ins=ins),self.assertRaises(ValueError):
                e.construir_segunda_entrada(self.siguiente(),b.datos(ins))

    def test_no_descarta_indisponibilidades_que_conflictuan_con_herencia(self):
        with self.assertRaises(m.ErrorDeDatos):
            e.construir_segunda_entrada(self.siguiente(),b.datos([b.instructor(no_disponible=[1])]))

    @unittest.skipUnless(b.SOLVER,'Requiere CPLEX')
    def test_dos_corridas_auditoria_y_reanudacion(self):
        with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
            root=Path(td);c=root/'campana'
            d1=b.datos([b.instructor('A',ingreso_acumulado=1000),b.instructor('B')],[b.grupo('q1',1)])
            d2=b.datos([b.instructor('A',historial=list(range(-5,1))),b.instructor('B')],[b.grupo('q2',1)])
            for nombre,d in [('d1',d1),('d2',d2)]:
                (root/f'{nombre}.json').write_text(json.dumps(d))
            args=['--datos-real1',str(root/'d1.json'),'--datos-real2',str(root/'d2.json'),
                  '--carpeta',str(c),'--tiempo-total','5','--hilos','1']
            self.assertEqual(e.main(args),0)
            self.assertEqual(json.loads((c/'estado.json').read_text())['estado'],'completada')
            r=json.loads((c/'resultados_auditados.json').read_text())
            self.assertEqual([i['acumulado'] for i in r['instructores'].values()],[800,800])
            entrada1=json.loads((c/'periodo_1/entrada.json').read_text())
            self.assertTrue(all(i['ingreso_acumulado']==0 for i in entrada1['instructores']))
            antes={str(p):p.read_bytes() for p in c.glob('periodo_*/*.json')}
            self.assertEqual(e.main(args),0)
            self.assertEqual(antes,{str(p):p.read_bytes() for p in c.glob('periodo_*/*.json')})
            self.assertEqual(json.loads((root/'d1.json').read_text()),d1)
            self.assertEqual(json.loads((root/'d2.json').read_text()),d2)


if __name__=='__main__':unittest.main()
