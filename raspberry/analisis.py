# -*- coding: utf-8 -*-
"""Resume el CSV del indicador y genera tabla Markdown y gráfico SVG.

Solo usa la biblioteca estándar y config.py (sin dependencias extra).
Uso: python raspberry/analisis.py --csv resultados/corrida1.csv
"""

import argparse
import csv
import os

import config


def leer_filas(ruta):
    with open(ruta, encoding="utf-8", newline="") as archivo:
        return list(csv.DictReader(archivo))


def resumir(filas):
    """Calcula estadísticas básicas de las ventanas del CSV."""
    valores = [float(f["atencion_pct"]) for f in filas if f["atencion_pct"]]
    niveles = [int(f["nivel"]) for f in filas]
    total = len(filas)

    resumen = {
        "ventanas": total,
        "promedio": round(sum(valores) / len(valores), 1) if valores else 0.0,
        "minimo": min(valores) if valores else 0.0,
        "maximo": max(valores) if valores else 0.0,
    }
    for nivel in (0, 1, 2):
        conteo = niveles.count(nivel)
        resumen["nivel%d" % nivel] = conteo
        resumen["pct_nivel%d" % nivel] = round(100.0 * conteo / total, 1) if total else 0.0
    return resumen


def tabla_markdown(filas, resumen):
    """Devuelve un texto Markdown con el resumen y la tabla de ventanas."""
    lineas = [
        "## Resumen",
        "",
        "| Indicador | Valor |",
        "|---|---|",
        "| Ventanas analizadas | %d |" % resumen["ventanas"],
        "| Atención promedio | %.1f %% |" % resumen["promedio"],
        "| Mínimo / máximo | %.1f %% / %.1f %% |" % (resumen["minimo"], resumen["maximo"]),
        "| Tiempo en nivel 0 (verde) | %.1f %% |" % resumen["pct_nivel0"],
        "| Tiempo en nivel 1 (amarillo) | %.1f %% |" % resumen["pct_nivel1"],
        "| Tiempo en nivel 2 (rojo) | %.1f %% |" % resumen["pct_nivel2"],
        "",
        "## Ventanas",
        "",
        "| # | fecha_hora | atencion_pct | nivel | tipo | analisis |",
        "|---|---|---|---|---|---|",
    ]
    for i, f in enumerate(filas, start=1):
        lineas.append("| %d | %s | %s | %s | %s | %s |" % (
            i, f["fecha_hora"], f["atencion_pct"], f["nivel"], f["tipo"], f["analisis"]))
    return "\n".join(lineas) + "\n"


def grafico_svg(filas, ruta):
    """Gráfico de línea del porcentaje por ventana, con líneas de umbral."""
    valores = [float(f["atencion_pct"]) for f in filas if f["atencion_pct"]]
    if not valores:
        return
    ancho, alto, m = 800, 400, 60
    n = len(valores)

    def x(i):
        return m + i * (ancho - 2 * m) / max(n - 1, 1)

    def y(v):
        return alto - m - (v / 100.0) * (alto - 2 * m)

    puntos = " ".join("%.1f,%.1f" % (x(i), y(v)) for i, v in enumerate(valores))
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'font-family="sans-serif" font-size="12">' % (ancho, alto),
        '<rect width="100%" height="100%" fill="white"/>',
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#333"/>' % (m, m, m, alto - m),
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#333"/>' % (m, alto - m, ancho - m, alto - m),
    ]
    umbrales = (
        (config.UMBRAL_NIVEL_0, "#2c7a4b", "umbral nivel 0"),
        (config.UMBRAL_NIVEL_1, "#d4a017", "umbral nivel 1"),
    )
    for umbral, color, etiqueta in umbrales:
        svg.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-dasharray="6,4"/>'
                   % (m, y(umbral), ancho - m, y(umbral), color))
        svg.append('<text x="%d" y="%.1f" fill="%s">%s (%g %%)</text>'
                   % (m + 6, y(umbral) - 4, color, etiqueta, umbral))
    svg.append('<polyline points="%s" fill="none" stroke="#1f5fa8" stroke-width="2"/>' % puntos)
    for i, v in enumerate(valores):
        svg.append('<circle cx="%.1f" cy="%.1f" r="3" fill="#1f5fa8"/>' % (x(i), y(v)))
        svg.append('<text x="%.1f" y="%d" text-anchor="middle">%d</text>' % (x(i), alto - m + 16, i + 1))
    svg.append('<text x="%d" y="%d" text-anchor="middle">Ventana</text>' % (ancho // 2, alto - 12))
    svg.append('<text x="14" y="%d" transform="rotate(-90 14 %d)" text-anchor="middle">'
               'Atención (%%)</text>' % (alto // 2, alto // 2))
    svg.append("</svg>")

    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(svg))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Resumen del indicador de atención")
    parser.add_argument("--csv", required=True, help="CSV generado por indicador.py")
    parser.add_argument("--salida", default=None,
                        help="Carpeta de salida (por defecto, la misma del CSV)")
    args = parser.parse_args(argv)

    filas = leer_filas(args.csv)
    if not filas:
        print("[error] El CSV no tiene ventanas.")
        return 1

    carpeta = args.salida or os.path.dirname(os.path.abspath(args.csv))
    base = os.path.splitext(os.path.basename(args.csv))[0]
    resumen = resumir(filas)

    ruta_md = os.path.join(carpeta, base + "_resumen.md")
    ruta_svg = os.path.join(carpeta, base + "_grafico.svg")
    texto = tabla_markdown(filas, resumen)
    with open(ruta_md, "w", encoding="utf-8") as archivo:
        archivo.write(texto)
    grafico_svg(filas, ruta_svg)

    print(texto)
    print("[ok] Tabla: %s" % ruta_md)
    print("[ok] Gráfico: %s" % ruta_svg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
