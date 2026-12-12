MINIPROYECTO DE ANÁLISIS Y DISEÑO DE ALGORITMOS I
Procesamiento de encuestas

ARCHIVOS

solucion_arreglos.py
    Solución con listas de Python. Ordena los encuestados de cada pregunta con
    Radix Sort y Counting Sort. Ordena las preguntas, los temas y la lista
    global con Merge Sort sobre arreglos.

solucion_enlazada.py
    Solución con listas simplemente enlazadas. Ordena las cuatro colecciones
    con Merge Sort, modificando las referencias entre nodos.

test_solucion_arreglos.py y test_solucion_enlazada.py
    Pruebas de las dos soluciones y de su equivalencia. Cubren el ejemplo del
    enunciado, desempates, precisión, identificadores y entradas inválidas.

benchmark.py
    Genera cinco instancias con semilla 2026. Mide ambas soluciones y compara
    los resultados. Escribe un CSV y dos gráficas PNG.

datos/ejemplo_pdf.tsv
    Transcripción de la encuesta de ejemplo del enunciado.

datos/companera/prueba1.tsv a datos/companera/prueba4.tsv
    Cuatro instancias aportadas por una integrante del grupo y convertidas
    del TXT original al formato TSV.

resultados_benchmark/
    Resultados conservados de la medición de las 10 instancias. tiempos.csv
    contiene las muestras individuales, los promedios, las medianas y el
    equipo utilizado. tiempos.png y tiempos_log.png muestran la comparación
    con escala lineal y logarítmica. instancias/ contiene los cinco TSV
    generados por el benchmark.

REQUISITOS

Las dos soluciones y las pruebas usan Python 3 y su biblioteca estándar.
La ejecución se verificó con Python 3.15.2. El benchmark requiere Matplotlib
para generar las gráficas. Para instalarlo en un entorno virtual en Linux
o macOS, ejecuta estos comandos en la carpeta del proyecto.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install matplotlib

En PowerShell de Windows, el entorno se puede crear con py -3 -m venv .venv
y activar con .\.venv\Scripts\Activate.ps1. Los comandos siguientes usan
python con el entorno activo. En Linux o macOS también se puede usar python3.

FORMATO DE ENTRADA

Archivo de texto TSV en UTF-8. Cada línea tiene campos separados por un
tabulador. La primera línea contiene ENCUESTA, K, M, Nmin y Nmax. Sigue un
registro TEMA con el nombre de cada tema. Dentro de cada tema hay M registros
PREGUNTA, cada uno seguido de su cantidad declarada de registros RESPUESTA.
Cada respuesta contiene un identificador entero único en la encuesta, un
nombre y los valores enteros de experticia y opinión entre 0 y 10.

K y M deben ser positivos y 0 < Nmin < Nmax. Cada pregunta debe tener entre
Nmin y Nmax respuestas, inclusive. Los nombres pueden contener espacios.
El siguiente ejemplo tiene una pregunta y una respuesta.

    ENCUESTA	1	1	1	2
    TEMA	Transporte público
    PREGUNTA	1
    RESPUESTA	23	Ana María Rojas	8	6

EJECUCIÓN Y PRUEBAS

Ejecutar estos comandos en la carpeta raíz del repositorio, con datos/
disponible. El argumento final de cada solución es la ruta de la encuesta.

    python solucion_arreglos.py datos/ejemplo_pdf.tsv
    python solucion_enlazada.py datos/ejemplo_pdf.tsv
    python -m unittest discover -v

REPRODUCCIÓN DEL BENCHMARK

Con Matplotlib instalado, usar una carpeta de salida nueva para conservar
las mediciones entregadas.

    python benchmark.py --salida resultados_reproduccion

El programa usa las cinco entradas que genera y los TSV de datos/. Se puede
agregar --oficial ruta/al/archivo.tsv para incorporar una prueba oficial en
TSV desde otra carpeta. El CSV registra cinco repeticiones por solución e
instancia. La carga incluye validación, promedios y consultas. El tiempo total
mide la carga y el ordenamiento. La impresión, la verificación de resultados
y la generación de gráficas se ejecutan fuera del cronómetro.
