import unittest
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from pathlib import Path

from solucion_arreglos import cargar_encuesta as cargar_arreglos
from solucion_enlazada import ListaEnlazada, Nodo, cargar_encuesta


def crear_tsv(temas, minimo, maximo):
    lineas = [f"ENCUESTA\t{len(temas)}\t{len(temas[0])}\t{minimo}\t{maximo}"]
    identificador = 1
    for numero, preguntas in enumerate(temas, 1):
        lineas.append(f"TEMA\tTema {numero}")
        for respuestas in preguntas:
            lineas.append(f"PREGUNTA\t{len(respuestas)}")
            for experticia, opinion in respuestas:
                lineas.append(
                    f"RESPUESTA\t{identificador}\tPersona {identificador}\t{experticia}\t{opinion}"
                )
                identificador += 1
    return "\n".join(lineas)


def obtener_salida(encuesta):
    encuesta.ordenar()
    salida = StringIO()
    with redirect_stdout(salida):
        encuesta.imprimir()
    return salida.getvalue()


class PruebasListaEnlazada(unittest.TestCase):
    def test_lista_vacia_y_de_un_nodo(self):
        lista = ListaEnlazada()
        lista.ordenar(lambda valor: valor)
        self.assertEqual(len(lista), 0)
        self.assertIsNone(lista.cabeza)
        self.assertIsNone(lista.cola)

        lista.agregar(5)
        original = lista.cabeza
        lista.ordenar(lambda valor: valor)
        self.assertEqual(len(lista), 1)
        self.assertIsInstance(original, Nodo)
        self.assertIs(lista.cabeza, original)
        self.assertIs(lista.cola, original)
        self.assertIsNone(original.siguiente)
        self.assertEqual(next(iter(lista)), 5)

    def test_fusion_larga_estable_reutiliza_nodos_y_actualiza_cola(self):
        lista = ListaEnlazada()
        originales = []
        cantidad = 2501
        for valor in range(cantidad):
            lista.agregar(valor)
            originales.append(lista.cola)

        lista.ordenar(lambda valor: valor % 2)
        self.assertEqual(len(lista), cantidad)
        nodo = lista.cabeza
        for inicio in (1, 0):
            for indice in range(inicio, cantidad, 2):
                self.assertIs(nodo, originales[indice])
                nodo = nodo.siguiente
        self.assertIsNone(nodo)
        self.assertIs(lista.cola, originales[-1])

        lista.agregar(cantidad)
        self.assertIs(originales[-1].siguiente, lista.cola)
        self.assertIsNone(lista.cola.siguiente)
        self.assertEqual(len(lista), cantidad + 1)


class PruebasSolucionEnlazada(unittest.TestCase):
    def comprobar_instancia(self, contenido):
        enlazada = cargar_encuesta(StringIO(contenido))
        arreglos = cargar_arreglos(StringIO(contenido))
        salida = obtener_salida(enlazada)
        self.assertEqual(salida, obtener_salida(arreglos))
        return enlazada, salida

    def test_ejemplo_del_pdf_corregido(self):
        ruta = Path(__file__).with_name("datos") / "ejemplo_pdf.tsv"
        encuesta, salida = self.comprobar_instancia(ruta.read_text(encoding="utf-8"))
        self.assertIn("[8.25] Tema 1:", salida)
        self.assertIn("[3.67] Tema 2:\n    [7.00] Pregunta 2.1: (8, 7, 11)\n"
                      "    [0.33] Pregunta 2.2: (4, 3, 5)", salida)
        self.assertIn("{4, 3, 6, 9, 5, 2, 12, 8, 10, 7, 11, 1}", salida)
        self.assertEqual(len(encuesta.consultas), 10)
        self.assertEqual(encuesta.consultas[8][2], Fraction(16, 3))
        self.assertEqual(encuesta.consultas[9][2], Fraction(23, 4))
        self.assertIsInstance(encuesta.temas, ListaEnlazada)
        self.assertIsInstance(encuesta.encuestados, ListaEnlazada)
        for tema in encuesta.temas:
            self.assertIsInstance(tema.preguntas, ListaEnlazada)
            for pregunta in tema.preguntas:
                self.assertIsInstance(pregunta.encuestados, ListaEnlazada)

    def test_instancia_minima(self):
        encuesta, _ = self.comprobar_instancia(crear_tsv([[[(0, 10)]]], 1, 2))
        self.assertEqual(len(encuesta.encuestados), 1)
        self.assertEqual(encuesta.temas.cabeza.valor.promedio_opinion, 10)

    def test_desempates_de_preguntas_y_encuestados(self):
        encuesta, salida = self.comprobar_instancia(crear_tsv([[
            [(3, 5)],
            [(1, 5), (7, 5)],
            [(9, 4), (1, 6), (3, 5), (3, 5)],
            [(2, 5), (6, 5)],
        ]], 1, 4))
        preguntas = encuesta.temas.cabeza.valor.preguntas
        self.assertEqual(tuple(pregunta.rotulo for pregunta in preguntas), (
            "Pregunta 1.3", "Pregunta 1.2", "Pregunta 1.4", "Pregunta 1.1",
        ))
        self.assertIn("Pregunta 1.3: (5, 6, 7, 4)", salida)
        self.assertIn("Pregunta 1.2: (3, 2)", salida)
        self.assertIn("{4, 3, 9, 7, 6, 1, 8, 5, 2}", salida)
        self.assertEqual(encuesta.consultas[0][1].rotulo, "Pregunta 1.1")

    def test_desempates_de_temas(self):
        encuesta, _ = self.comprobar_instancia(crear_tsv([
            [[(3, 5)] * 3],
            [[(7, 5)]],
            [[(7, 5)] * 2],
            [[(7, 5)] * 2],
        ], 1, 3))
        self.assertEqual(tuple(tema.nombre for tema in encuesta.temas), (
            "Tema 3", "Tema 4", "Tema 2", "Tema 1",
        ))

    def test_promedios_exactos_con_la_misma_salida_redondeada(self):
        pregunta_menor = [(10, 6)] + [(10, 5)] * 16
        pregunta_mayor = [(0, 6)] + [(0, 5)] * 15
        encuesta, salida = self.comprobar_instancia(crear_tsv([
            [pregunta_menor, pregunta_menor],
            [pregunta_menor, pregunta_mayor],
        ], 1, 17))
        self.assertTrue(salida.startswith("[5.06] Tema 2:\n    [5.06] Pregunta 2.2:"))
        self.assertIn("[5.06] Tema 1:", salida)
        self.assertIn("[5.06] Pregunta 2.1:", salida)
        self.assertEqual(encuesta.consultas[0][1].rotulo, "Pregunta 2.2")
        self.assertEqual(encuesta.consultas[0][2], Fraction(81, 16))

    def test_entradas_invalidas(self):
        encabezado = "ENCUESTA\t1\t1\t1\t2\nTEMA\tTema 1\n"
        respuesta = "RESPUESTA\t1\tNombre\t5\t5\n"
        duplicado = ("ENCUESTA\t1\t2\t1\t2\nTEMA\tTema 1\n"
                     "PREGUNTA\t1\n" + respuesta + "PREGUNTA\t1\nRESPUESTA\t1\tNombre\t7\t8\n")
        casos = (
            ("ENCUESTA\t1\t1\t2\t2\n", "Nmin"),
            (encabezado + "PREGUNTA\t3\n", "entre 1 y 2"),
            (encabezado + "PREGUNTA\t1\n", "Falta un registro RESPUESTA"),
            (encabezado + "PREGUNTA\t1\nRESPUESTA\t1\tNombre\t-1\t5\n", "inválida"),
            (duplicado, "aparece más de una vez"),
            (encabezado + "PREGUNTA\t1\n" + respuesta * 2, "registros adicionales"),
        )
        for contenido, mensaje in casos:
            with self.subTest(mensaje=mensaje):
                with self.assertRaisesRegex(ValueError, mensaje):
                    cargar_encuesta(StringIO(contenido))


if __name__ == "__main__":
    unittest.main()
