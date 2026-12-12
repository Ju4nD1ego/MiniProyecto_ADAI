from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from fractions import Fraction


@dataclass(frozen=True)
class Encuestado:
    identificador: int
    nombre: str
    experticia: int
    opinion: int


@dataclass
class Pregunta:
    rotulo: str
    encuestados: list[Encuestado]
    promedio_opinion: Fraction = field(init=False)
    promedio_experticia: Fraction = field(init=False)

    def __post_init__(self):
        suma_opinion = suma_experticia = 0
        for encuestado in self.encuestados:
            suma_opinion += encuestado.opinion
            suma_experticia += encuestado.experticia
        cantidad = len(self.encuestados)
        self.promedio_opinion = Fraction(suma_opinion, cantidad)
        self.promedio_experticia = Fraction(suma_experticia, cantidad)


@dataclass
class Tema:
    nombre: str
    preguntas: list[Pregunta]
    promedio_opinion: Fraction = field(init=False)
    promedio_experticia: Fraction = field(init=False)
    cantidad_encuestados: int = field(init=False)

    def __post_init__(self):
        suma_opinion = suma_experticia = Fraction(0)
        self.cantidad_encuestados = 0
        for pregunta in self.preguntas:
            suma_opinion += pregunta.promedio_opinion
            suma_experticia += pregunta.promedio_experticia
            self.cantidad_encuestados += len(pregunta.encuestados)
        self.promedio_opinion = suma_opinion / len(self.preguntas)
        self.promedio_experticia = suma_experticia / len(self.preguntas)


def ordenar_conteo(encuestados, clave):
    """Counting Sort descendente y estable para claves de 0 a 10."""
    conteos = [0] * 11
    for encuestado in encuestados:
        conteos[10 - clave(encuestado)] += 1
    for indice in range(1, len(conteos)):
        conteos[indice] += conteos[indice - 1]

    salida = [None] * len(encuestados)
    for encuestado in reversed(encuestados):
        indice = 10 - clave(encuestado)
        conteos[indice] -= 1
        salida[conteos[indice]] = encuestado
    return salida


def ordenar_radix(encuestados):
    """Radix Sort de dos pasadas estables en O(n) tiempo y espacio auxiliar."""
    por_experticia = ordenar_conteo(encuestados, lambda encuestado: encuestado.experticia)
    encuestados[:] = ordenar_conteo(por_experticia, lambda encuestado: encuestado.opinion)


def ordenar_mezcla(elementos, clave):
    """Merge Sort descendente y estable en O(n log n) tiempo y O(n) espacio auxiliar."""
    auxiliar = [None] * len(elementos)
    _ordenar_rango(elementos, auxiliar, clave, 0, len(elementos))


def _ordenar_rango(elementos, auxiliar, clave, inicio, fin):
    if fin - inicio < 2:
        return
    mitad = (inicio + fin) // 2
    _ordenar_rango(elementos, auxiliar, clave, inicio, mitad)
    _ordenar_rango(elementos, auxiliar, clave, mitad, fin)

    izquierda = inicio
    derecha = mitad
    for destino in range(inicio, fin):
        if izquierda < mitad and (
            derecha == fin or clave(elementos[izquierda]) >= clave(elementos[derecha])
        ):
            auxiliar[destino] = elementos[izquierda]
            izquierda += 1
        else:
            auxiliar[destino] = elementos[derecha]
            derecha += 1
    for destino in range(inicio, fin):
        elementos[destino] = auxiliar[destino]


def formatear_promedio(promedio):
    centesimas = round(promedio * 100)
    return f"{centesimas // 100}.{centesimas % 100:02d}"


class EncuestaArreglos:
    def __init__(self, temas, encuestados):
        self.temas = temas
        self.encuestados = encuestados
        # Las consultas conservan el primer registro leído cuando hay empate.
        self.consultas = self._calcular_consultas()

    def ordenar(self):
        for tema in self.temas:
            for pregunta in tema.preguntas:
                ordenar_radix(pregunta.encuestados)
            ordenar_mezcla(
                tema.preguntas,
                lambda pregunta: (
                    pregunta.promedio_opinion,
                    pregunta.promedio_experticia,
                    len(pregunta.encuestados),
                ),
            )
        ordenar_mezcla(
            self.temas,
            lambda tema: (
                tema.promedio_opinion,
                tema.promedio_experticia,
                tema.cantidad_encuestados,
            ),
        )
        ordenar_mezcla(
            self.encuestados,
            lambda encuestado: (encuestado.experticia, encuestado.identificador),
        )

    def _calcular_consultas(self):
        """Halla extremos y sumas en O(KM + R) tiempo y O(1) espacio auxiliar."""
        primera_pregunta = self.temas[0].preguntas[0]
        pregunta_mayor_opinion = pregunta_menor_opinion = primera_pregunta
        pregunta_mayor_experticia = pregunta_menor_experticia = primera_pregunta
        for tema in self.temas:
            for pregunta in tema.preguntas:
                if pregunta.promedio_opinion > pregunta_mayor_opinion.promedio_opinion:
                    pregunta_mayor_opinion = pregunta
                if pregunta.promedio_opinion < pregunta_menor_opinion.promedio_opinion:
                    pregunta_menor_opinion = pregunta
                if pregunta.promedio_experticia > pregunta_mayor_experticia.promedio_experticia:
                    pregunta_mayor_experticia = pregunta
                if pregunta.promedio_experticia < pregunta_menor_experticia.promedio_experticia:
                    pregunta_menor_experticia = pregunta

        primer_encuestado = self.encuestados[0]
        encuestado_mayor_opinion = encuestado_menor_opinion = primer_encuestado
        encuestado_mayor_experticia = encuestado_menor_experticia = primer_encuestado
        suma_experticia = suma_opinion = 0
        for encuestado in self.encuestados:
            if encuestado.experticia > encuestado_mayor_experticia.experticia:
                encuestado_mayor_experticia = encuestado
            if encuestado.experticia < encuestado_menor_experticia.experticia:
                encuestado_menor_experticia = encuestado
            if encuestado.opinion < encuestado_menor_opinion.opinion:
                encuestado_menor_opinion = encuestado
            if encuestado.opinion > encuestado_mayor_opinion.opinion:
                encuestado_mayor_opinion = encuestado
            suma_experticia += encuestado.experticia
            suma_opinion += encuestado.opinion

        cantidad = len(self.encuestados)
        return (
            ("Pregunta con mayor promedio de opinión", pregunta_mayor_opinion,
             pregunta_mayor_opinion.promedio_opinion),
            ("Pregunta con menor promedio de opinión", pregunta_menor_opinion,
             pregunta_menor_opinion.promedio_opinion),
            ("Pregunta con mayor promedio de experticia", pregunta_mayor_experticia,
             pregunta_mayor_experticia.promedio_experticia),
            ("Pregunta con menor promedio de experticia", pregunta_menor_experticia,
             pregunta_menor_experticia.promedio_experticia),
            ("Encuestado con mayor experticia", encuestado_mayor_experticia,
             encuestado_mayor_experticia.experticia),
            ("Encuestado con menor experticia", encuestado_menor_experticia,
             encuestado_menor_experticia.experticia),
            ("Encuestado con menor opinión", encuestado_menor_opinion,
             encuestado_menor_opinion.opinion),
            ("Encuestado con mayor opinión", encuestado_mayor_opinion,
             encuestado_mayor_opinion.opinion),
            ("Promedio de experticia de los encuestados", None, Fraction(suma_experticia, cantidad)),
            ("Promedio del valor de opinión de los encuestados", None, Fraction(suma_opinion, cantidad)),
        )

    def imprimir(self):
        for tema in self.temas:
            print(f"[{formatear_promedio(tema.promedio_opinion)}] {tema.nombre}:")
            for pregunta in tema.preguntas:
                promedio = formatear_promedio(pregunta.promedio_opinion)
                identificadores = ", ".join(
                    str(persona.identificador) for persona in pregunta.encuestados
                )
                print(f"    [{promedio}] {pregunta.rotulo}: ({identificadores})")
            print()

        identificadores = ", ".join(str(persona.identificador) for persona in self.encuestados)
        print(f"Lista de encuestados:\n{{{identificadores}}}\n")
        print("Resultados:")
        for consulta, resultado, valor in self.consultas:
            if isinstance(resultado, Pregunta):
                detalle = f"[{formatear_promedio(valor)}] {resultado.rotulo}"
            elif isinstance(resultado, Encuestado):
                detalle = f"({resultado.identificador}, Nombre: '{resultado.nombre}' Valor: {valor})"
            else:
                detalle = formatear_promedio(valor)
            print(f"{consulta}: {detalle}")


def _leer_campos(lineas, tipo, cantidad):
    linea = next(lineas, None)
    if linea is None:
        raise ValueError(f"Falta un registro {tipo}.")
    campos = linea.rstrip("\r\n").split("\t")
    if campos[0] != tipo or len(campos) != cantidad + 1:
        raise ValueError(f"Se esperaba un registro {tipo} con {cantidad} campos.")
    return campos[1:]


def cargar_encuesta(archivo):
    """Lee el TSV en orden y agrega los datos directamente a las listas."""
    lineas = iter(archivo)
    encabezado = _leer_campos(lineas, "ENCUESTA", 4)
    cantidad_temas, preguntas_por_tema, minimo, maximo = map(int, encabezado)
    if cantidad_temas < 1 or preguntas_por_tema < 1 or not 0 < minimo < maximo:
        raise ValueError("K, M, Nmin y Nmax deben ser positivos y Nmin debe ser menor que Nmax.")

    temas = []
    encuestados = []
    identificadores = set()
    for numero_tema in range(1, cantidad_temas + 1):
        nombre_tema, = _leer_campos(lineas, "TEMA", 1)
        if not nombre_tema.strip():
            raise ValueError("El nombre del tema está vacío.")
        preguntas = []
        for numero_pregunta in range(1, preguntas_por_tema + 1):
            rotulo = f"Pregunta {numero_tema}.{numero_pregunta}"
            cantidad, = _leer_campos(lineas, "PREGUNTA", 1)
            cantidad = int(cantidad)
            if not minimo <= cantidad <= maximo:
                raise ValueError(f"{rotulo} debe tener entre {minimo} y {maximo} respuestas.")
            respuestas = []
            for _ in range(cantidad):
                identificador, nombre, experticia, opinion = _leer_campos(lineas, "RESPUESTA", 4)
                identificador = int(identificador)
                experticia, opinion = int(experticia), int(opinion)
                if not nombre.strip() or not (0 <= experticia <= 10 and 0 <= opinion <= 10):
                    raise ValueError(f"Respuesta {identificador} inválida en {rotulo}.")
                if identificador in identificadores:
                    raise ValueError(f"El identificador {identificador} aparece más de una vez.")
                identificadores.add(identificador)
                encuestado = Encuestado(identificador, nombre, experticia, opinion)
                respuestas.append(encuestado)
                encuestados.append(encuestado)
            preguntas.append(Pregunta(rotulo, respuestas))
        temas.append(Tema(nombre_tema, preguntas))

    if next(lineas, None) is not None:
        raise ValueError("Hay registros adicionales después del último tema.")
    return EncuestaArreglos(temas, encuestados)


def main():
    argumentos = argparse.ArgumentParser(description="Procesa una encuesta mediante listas de Python.")
    argumentos.add_argument("archivo", help="archivo de entrada TSV en UTF-8")
    opciones = argumentos.parse_args()
    try:
        with open(opciones.archivo, encoding="utf-8") as archivo:
            encuesta = cargar_encuesta(archivo)
    except (OSError, ValueError) as error:
        argumentos.error(str(error))
    encuesta.ordenar()
    encuesta.imprimir()


if __name__ == "__main__":
    main()
