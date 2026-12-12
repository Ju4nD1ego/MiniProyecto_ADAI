import unittest
from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from pathlib import Path

from solucion_arreglos import cargar_encuesta


def cargar_instancia(temas, minimo, maximo):
    # Cada pareja contiene (experticia, opinión). Los identificadores siguen el orden de entrada.
    lineas = [f"ENCUESTA\t{len(temas)}\t{len(temas[0])}\t{minimo}\t{maximo}"]
    identificador = 1
    for numero, preguntas in enumerate(temas, 1):
        lineas.append(f"TEMA\tTema {numero}")
        for respuestas in preguntas:
            lineas.append(f"PREGUNTA\t{len(respuestas)}")
            for experticia, opinion in respuestas:
                lineas.append(f"RESPUESTA\t{identificador}\tPersona {identificador}\t{experticia}\t{opinion}")
                identificador += 1
    return cargar_encuesta(StringIO("\n".join(lineas)))


class PruebasSolucionArreglos(unittest.TestCase):
    def test_instancia_del_pdf_con_salida_corregida(self):
        ruta = Path(__file__).with_name("datos") / "ejemplo_pdf.tsv"
        with ruta.open(encoding="utf-8") as archivo:
            encuesta = cargar_encuesta(archivo)
        encuesta.ordenar()
        salida = StringIO()
        with redirect_stdout(salida):
            encuesta.imprimir()

        self.assertEqual(salida.getvalue(), """[8.25] Tema 1:
    [9.50] Pregunta 1.1: (2, 10)
    [7.00] Pregunta 1.2: (6, 12, 1, 9)

[3.67] Tema 2:
    [7.00] Pregunta 2.1: (8, 7, 11)
    [0.33] Pregunta 2.2: (4, 3, 5)

Lista de encuestados:
{4, 3, 6, 9, 5, 2, 12, 8, 10, 7, 11, 1}

Resultados:
Pregunta con mayor promedio de opinión: [9.50] Pregunta 1.1
Pregunta con menor promedio de opinión: [0.33] Pregunta 2.2
Pregunta con mayor promedio de experticia: [8.67] Pregunta 2.2
Pregunta con menor promedio de experticia: [2.33] Pregunta 2.1
Encuestado con mayor experticia: (4, Nombre: 'Juan Lopéz' Valor: 10)
Encuestado con menor experticia: (1, Nombre: 'Sofia García' Valor: 1)
Encuestado con menor opinión: (3, Nombre: 'Valentina Rodriguez' Valor: 0)
Encuestado con mayor opinión: (2, Nombre: 'Alejandro Torres' Valor: 10)
Promedio de experticia de los encuestados: 5.33
Promedio del valor de opinión de los encuestados: 5.75
""")
        self.assertEqual(encuesta.temas[0].promedio_opinion, Fraction(33, 4))
        self.assertEqual(encuesta.consultas[8][2], Fraction(16, 3))
        self.assertEqual(encuesta.consultas[9][2], Fraction(23, 4))

    def test_instancia_minima_y_valores_limite(self):
        encuesta = cargar_instancia([[[(0, 10)]]], 1, 2)
        encuesta.ordenar()
        self.assertEqual(encuesta.temas[0].promedio_opinion, 10)
        self.assertEqual(encuesta.temas[0].promedio_experticia, 0)
        self.assertEqual(len(encuesta.encuestados), 1)
        self.assertEqual([valor for _, _, valor in encuesta.consultas], [10, 10, 0, 0, 0, 0, 10, 10, 0, 10])

    def test_desempates_de_preguntas_y_encuestados(self):
        encuesta = cargar_instancia([[
            [(3, 5)],
            [(1, 5), (7, 5)],
            [(9, 4), (1, 6), (3, 5), (3, 5)],
            [(2, 5), (6, 5)],
        ]], 1, 4)
        encuesta.ordenar()
        preguntas = encuesta.temas[0].preguntas
        self.assertEqual([pregunta.rotulo for pregunta in preguntas], [
            "Pregunta 1.3", "Pregunta 1.2", "Pregunta 1.4", "Pregunta 1.1",
        ])
        self.assertEqual([persona.identificador for persona in preguntas[0].encuestados], [5, 6, 7, 4])
        self.assertEqual([persona.identificador for persona in preguntas[1].encuestados], [3, 2])
        self.assertEqual([persona.identificador for persona in encuesta.encuestados], [4, 3, 9, 7, 6, 1, 8, 5, 2])
        self.assertEqual(encuesta.consultas[0][1].rotulo, "Pregunta 1.1")

    def test_desempates_de_temas(self):
        encuesta = cargar_instancia([
            [[(3, 5)] * 3],
            [[(7, 5)]],
            [[(7, 5)] * 2],
            [[(7, 5)] * 2],
        ], 1, 3)
        encuesta.ordenar()
        self.assertEqual([tema.nombre for tema in encuesta.temas], ["Tema 3", "Tema 4", "Tema 2", "Tema 1"])

    def test_lista_global_con_identificadores_dispersos(self):
        entrada = StringIO(
            "ENCUESTA\t1\t1\t1\t5\nTEMA\tTema 1\nPREGUNTA\t4\n"
            "RESPUESTA\t0\tPersona cero\t7\t8\n"
            "RESPUESTA\t1000000000\tPersona mil millones\t7\t8\n"
            "RESPUESTA\t-4\tPersona menos cuatro\t7\t8\n"
            "RESPUESTA\t2\tPersona dos\t8\t8\n"
        )
        encuesta = cargar_encuesta(entrada)
        encuesta.ordenar()
        self.assertEqual([persona.identificador for persona in encuesta.encuestados], [2, 1000000000, 0, -4])
        respuestas = encuesta.temas[0].preguntas[0].encuestados
        self.assertEqual([persona.identificador for persona in respuestas], [2, 0, 1000000000, -4])

    def test_compara_promedios_distintos_que_se_muestran_iguales(self):
        pregunta_menor = [(10, 6)] + [(10, 5)] * 16
        pregunta_mayor = [(0, 6)] + [(0, 5)] * 15
        encuesta = cargar_instancia([
            [pregunta_menor, pregunta_menor],
            [pregunta_menor, pregunta_mayor],
        ], 1, 17)
        encuesta.ordenar()
        self.assertEqual([tema.nombre for tema in encuesta.temas], ["Tema 2", "Tema 1"])
        self.assertEqual([pregunta.rotulo for pregunta in encuesta.temas[0].preguntas], [
            "Pregunta 2.2", "Pregunta 2.1",
        ])
        self.assertEqual(encuesta.consultas[0][1].rotulo, "Pregunta 2.2")
        self.assertEqual(encuesta.consultas[0][2], Fraction(81, 16))

        salida = StringIO()
        with redirect_stdout(salida):
            encuesta.imprimir()
        for rotulo in ("Tema 2", "Tema 1", "Pregunta 2.2", "Pregunta 2.1"):
            self.assertIn(f"[5.06] {rotulo}:", salida.getvalue())

    def test_rechaza_entradas_invalidas(self):
        encabezado = "ENCUESTA\t1\t1\t1\t2\nTEMA\tTema 1\n"
        respuesta = "RESPUESTA\t1\tNombre\t5\t5\n"
        casos = (
            ("ENCUESTA\t1\t1\t2\t2", "Nmin"),
            (encabezado + "PREGUNTA\t3\n", "entre 1 y 2"),
            (encabezado + "PREGUNTA\t1\n", "Falta un registro RESPUESTA"),
            (encabezado + "PREGUNTA\t1\nRESPUESTA\t1\tNombre\t5\t11\n", "inválida"),
            (encabezado + "PREGUNTA\t2\n" + respuesta * 2, "aparece más de una vez"),
            (encabezado + "PREGUNTA\t1\n" + respuesta * 2, "registros adicionales"),
        )
        for contenido, mensaje in casos:
            with self.subTest(mensaje=mensaje):
                with self.assertRaisesRegex(ValueError, mensaje):
                    cargar_encuesta(StringIO(contenido))


if __name__ == "__main__":
    unittest.main()
