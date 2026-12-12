import argparse
import csv
import os
import platform
import random
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from time import perf_counter

from solucion_arreglos import cargar_encuesta as cargar_arreglos
from solucion_enlazada import cargar_encuesta as cargar_enlazada


RAIZ = Path(__file__).resolve().parent
SEMILLA = 2026
REPETICIONES = 5
CONFIGURACIONES = (
    (2, 2, 2, 4),
    (4, 5, 5, 15),
    (5, 10, 10, 30),
    (10, 10, 20, 40),
    (10, 20, 30, 70),
)
SOLUCIONES = (("Arreglos", cargar_arreglos), ("Enlazada", cargar_enlazada))
METRICAS = ("carga", "procesamiento", "total")


def generar_instancias(carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    aleatorio = random.Random(SEMILLA)
    for k, m, minimo, maximo in CONFIGURACIONES:
        ruta = carpeta / f"encuesta_{k}_{m}_{minimo}_{maximo}.tsv"
        with ruta.open("w", encoding="utf-8", newline="\n") as archivo:
            archivo.write(f"ENCUESTA\t{k}\t{m}\t{minimo}\t{maximo}\n")
            identificador = 1
            for tema in range(1, k + 1):
                archivo.write(f"TEMA\tTema {tema}\n")
                for _ in range(m):
                    cantidad = aleatorio.randint(minimo, maximo)
                    archivo.write(f"PREGUNTA\t{cantidad}\n")
                    for _ in range(cantidad):
                        experticia = aleatorio.randint(0, 10)
                        opinion = aleatorio.randint(0, 10)
                        archivo.write(
                            f"RESPUESTA\t{identificador}\tPersona {identificador}\t{experticia}\t{opinion}\n"
                        )
                        identificador += 1
        yield ruta, "generada"


def medir(ruta, cargar):
    """La carga incluye validación, promedios y consultas. Procesar llama a ordenar."""
    inicio = perf_counter()
    with ruta.open(encoding="utf-8") as archivo:
        encuesta = cargar(archivo)
    fin_carga = perf_counter()
    encuesta.ordenar()
    fin = perf_counter()
    return encuesta, (fin_carga - inicio, fin - fin_carga, fin - inicio)


def salida_de(encuesta):
    salida = StringIO()
    with redirect_stdout(salida):
        encuesta.imprimir()
    return salida.getvalue()


def verificar_resultados(ruta, arreglos, enlazada):
    if salida_de(arreglos) != salida_de(enlazada):
        raise ValueError(f"Las soluciones imprimen resultados distintos para {ruta}.")

    for tema_arreglos, tema_enlazada in zip(arreglos.temas, enlazada.temas):
        if (tema_arreglos.promedio_opinion != tema_enlazada.promedio_opinion
                or tema_arreglos.promedio_experticia != tema_enlazada.promedio_experticia):
            raise ValueError(f"Los promedios exactos de tema difieren para {ruta}.")
        for pregunta_arreglos, pregunta_enlazada in zip(tema_arreglos.preguntas, tema_enlazada.preguntas):
            if (pregunta_arreglos.promedio_opinion != pregunta_enlazada.promedio_opinion
                    or pregunta_arreglos.promedio_experticia != pregunta_enlazada.promedio_experticia):
                raise ValueError(f"Los promedios exactos de pregunta difieren para {ruta}.")

    for consulta_arreglos, consulta_enlazada in zip(arreglos.consultas, enlazada.consultas):
        if consulta_arreglos[2] != consulta_enlazada[2]:
            raise ValueError(f"Los valores exactos de las consultas difieren para {ruta}.")


def mediana(valores):
    # Con cinco muestras, la mediana tiene a lo sumo dos valores menores y dos mayores.
    centro = len(valores) // 2
    for candidato in valores:
        menores = sum(valor < candidato for valor in valores)
        mayores = sum(valor > candidato for valor in valores)
        if menores <= centro and mayores <= centro:
            return candidato


def medir_instancia(ruta, origen, equipo):
    muestras = {nombre: [] for nombre, _ in SOLUCIONES}
    encuestas = {}
    for repeticion in range(REPETICIONES):
        # Alternar el primer turno reduce el efecto del orden de ejecución.
        turno = SOLUCIONES if repeticion % 2 == 0 else reversed(SOLUCIONES)
        for nombre, cargador in turno:
            encuesta, tiempos = medir(ruta, cargador)
            muestras[nombre].append(tiempos)
            if repeticion == REPETICIONES - 1:
                encuestas[nombre] = encuesta
            del encuesta

    verificar_resultados(ruta, encuestas["Arreglos"], encuestas["Enlazada"])
    with ruta.open(encoding="utf-8") as archivo:
        _, k, m, minimo, maximo = archivo.readline().rstrip("\r\n").split("\t")
    datos = {
        "instancia": os.path.relpath(ruta),
        "origen": origen,
        "semilla": SEMILLA if origen == "generada" else "",
        "K": int(k),
        "M": int(m),
        "Nmin": int(minimo),
        "Nmax": int(maximo),
        "T": len(encuestas["Arreglos"].encuestados),
    }
    for nombre, tiempos in muestras.items():
        fila = {**datos, "solucion": nombre}
        for metrica, valores in zip(METRICAS, zip(*tiempos)):
            for repeticion, valor in enumerate(valores, 1):
                fila[f"{metrica}_{repeticion}_s"] = valor
            fila[f"{metrica}_promedio_s"] = sum(valores) / len(valores)
            fila[f"{metrica}_mediana_s"] = mediana(valores)
        yield {**fila, **equipo}


def datos_del_equipo():
    procesador = platform.processor() or platform.machine()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        with cpuinfo.open(encoding="utf-8") as archivo:
            for linea in archivo:
                if linea.startswith("model name"):
                    procesador = linea.partition(":")[2].strip()
                    break

    ram_gib = ""
    if "SC_PHYS_PAGES" in getattr(os, "sysconf_names", {}):
        ram_gib = round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30, 2)
    return {
        "python": platform.python_version(),
        "sistema": f"{platform.system()} {platform.release()}",
        "arquitectura": platform.machine(),
        "procesador": procesador,
        "cpu_logicas": os.cpu_count(),
        "ram_GiB": ram_gib,
    }


def graficar(filas, carpeta):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    for escala, nombre_archivo in (("linear", "tiempos.png"), ("log", "tiempos_log.png")):
        figura, ejes = plt.subplots(1, 3, figsize=(12, 4))
        for eje, metrica in zip(ejes, METRICAS):
            for (solucion, _), marcador in zip(SOLUCIONES, ("o", "^")):
                datos = [fila for fila in filas if fila["solucion"] == solucion]
                eje.scatter(
                    [fila["T"] for fila in datos],
                    [1000 * fila[f"{metrica}_mediana_s"] for fila in datos],
                    label=solucion, marker=marcador, alpha=0.8,
                )
            eje.set_title(metrica.capitalize())
            eje.set_xlabel("Encuestados (T)")
            eje.set_ylabel("Mediana (ms)")
            eje.set_xscale(escala)
            eje.set_yscale(escala)
            eje.grid(alpha=0.25)
        marcadores, etiquetas = ejes[0].get_legend_handles_labels()
        figura.legend(marcadores, etiquetas, loc="lower center", ncol=2)
        figura.tight_layout(rect=(0, 0.08, 1, 1))
        figura.savefig(carpeta / nombre_archivo, dpi=150)
        plt.close(figura)


def main():
    parser = argparse.ArgumentParser(description="Mide las dos soluciones de la encuesta.")
    parser.add_argument("--salida", type=Path, default=RAIZ / "resultados_benchmark",
                        help="carpeta para instancias, CSV y gráficas")
    parser.add_argument("--oficial", type=Path, action="append", default=[],
                        help="archivo oficial adicional en formato TSV, opción repetible")
    opciones = parser.parse_args()
    salida = opciones.salida.resolve()
    ejemplo = RAIZ / "datos" / "ejemplo_pdf.tsv"
    casos_del_grupo = RAIZ / "datos" / "companera"
    entradas = (ejemplo, *(RAIZ / "datos").rglob("*.tsv"), *opciones.oficial)
    existentes = dict.fromkeys(ruta.resolve() for ruta in entradas)
    equipo = datos_del_equipo()

    filas = []
    try:
        generadas = dict(generar_instancias(salida / "instancias"))
        for ruta, origen in generadas.items():
            filas.extend(medir_instancia(ruta, origen, equipo))
        for ruta in existentes:
            if ruta not in generadas:
                if ruta == ejemplo:
                    origen = "ejemplo_pdf"
                elif casos_del_grupo in ruta.parents:
                    origen = "prueba_grupo"
                else:
                    origen = "oficial"
                filas.extend(medir_instancia(ruta, origen, equipo))
        with (salida / "tiempos.csv").open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(filas)
        graficar(filas, salida)
    except (OSError, ValueError, ImportError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Resultados guardados en {salida}")


if __name__ == "__main__":
    main()
