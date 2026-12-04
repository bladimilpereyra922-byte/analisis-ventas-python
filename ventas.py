import csv
from pathlib import Path
from typing import TypedDict

from prettytable import PrettyTable

RUTA_CSV = Path("ventas.csv")


class RegistroVenta(TypedDict):
    id_venta: str
    producto: str
    categoria: str
    precio: float
    cantidad: int
    subtotal: float


class MetricasVentas(TypedDict):
    total_ventas: int
    total_unidades: int
    monto_total: float
    precio_promedio: float
    precio_minimo: float
    precio_maximo: float


def _parsear_precio(valor_raw: str, numero_fila: int) -> float:
    """Convierte un texto de precio a float con validación explícita."""
    limpio = valor_raw.strip().replace(",", "")
    try:
        precio = float(limpio)
    except ValueError as exc:
        raise ValueError(f"Precio inválido en la fila {numero_fila}: '{valor_raw}'.") from exc
    if precio < 0:
        raise ValueError(f"Precio negativo en la fila {numero_fila}: {precio}.")
    return precio


def _parsear_cantidad(valor_raw: str, numero_fila: int) -> int:
    """Convierte un texto de cantidad a int con validación explícita."""
    limpio = valor_raw.strip()
    try:
        cantidad = int(limpio)
    except ValueError as exc:
        raise ValueError(f"Cantidad inválida en la fila {numero_fila}: '{valor_raw}'.") from exc
    if cantidad < 0:
        raise ValueError(f"Cantidad negativa en la fila {numero_fila}: {cantidad}.")
    return cantidad


def leer_ventas(ruta_archivo: Path) -> list[RegistroVenta]:
    """Lee el archivo CSV con csv.DictReader, valida tipos y calcula subtotales."""
    if not ruta_archivo.exists():
        raise FileNotFoundError(f"No se encontró el archivo '{ruta_archivo}'.")
    if not ruta_archivo.is_file():
        raise IsADirectoryError(f"La ruta '{ruta_archivo}' no corresponde a un archivo.")

    registros: list[RegistroVenta] = []
    with ruta_archivo.open(mode="r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames is None:
            raise ValueError(f"El archivo '{ruta_archivo}' está vacío o sin encabezados.")

        columnas_requeridas = {"producto", "precio", "cantidad"}
        encabezados = {campo.strip() for campo in lector.fieldnames if campo}
        faltantes = columnas_requeridas - encabezados
        if faltantes:
            raise ValueError(
                f"Faltan columnas obligatorias en '{ruta_archivo}': {', '.join(sorted(faltantes))}."
            )

        for numero_fila, fila in enumerate(lector, start=2):
            producto = (fila.get("producto") or "").strip()
            categoria = (fila.get("categoria") or "").strip()
            precio_raw = (fila.get("precio") or "").strip()
            cantidad_raw = (fila.get("cantidad") or "").strip()

            if not producto and not precio_raw and not cantidad_raw:
                continue

            if not producto or not precio_raw or not cantidad_raw:
                raise ValueError(
                    f"Fila {numero_fila} incompleta (producto, precio o cantidad faltante)."
                )

            precio = _parsear_precio(precio_raw, numero_fila)
            cantidad = _parsear_cantidad(cantidad_raw, numero_fila)
            subtotal = precio * cantidad
            id_venta = (fila.get("id_venta") or "").strip()

            registros.append({
                "id_venta": id_venta,
                "producto": producto,
                "categoria": categoria,
                "precio": precio,
                "cantidad": cantidad,
                "subtotal": subtotal,
            })

    return registros


def mostrar_registros(registros: list[RegistroVenta], limite: int | None = 20) -> None:
    """Muestra los registros de ventas mediante PrettyTable."""
    tabla = PrettyTable()
    tabla.field_names = ["ID", "Producto", "Categoría", "Precio", "Cantidad", "Subtotal"]
    tabla.align["ID"] = "r"
    tabla.align["Producto"] = "l"
    tabla.align["Categoría"] = "l"
    tabla.align["Precio"] = "r"
    tabla.align["Cantidad"] = "r"
    tabla.align["Subtotal"] = "r"

    mostrados = 0
    for idx, item in enumerate(registros, start=1):
        if limite is not None and idx > limite:
            break
        tabla.add_row([
            item["id_venta"] or idx,
            item["producto"],
            item["categoria"],
            f"${item['precio']:,.2f}",
            item["cantidad"],
            f"${item['subtotal']:,.2f}",
        ])
        mostrados = idx

    print("\n=== REGISTROS DE VENTAS ===")
    print(tabla)
    if limite is not None and len(registros) > limite:
        print(f"(Mostrando {mostrados} de {len(registros)} registros para facilitar la lectura)")


def calcular_metricas(registros: list[RegistroVenta]) -> MetricasVentas:
    """Calcula métricas usando contadores, acumuladores, listas, min() y max()."""
    total_ventas = 0
    total_unidades = 0
    monto_total = 0.0
    precios: list[float] = []

    for item in registros:
        total_ventas += 1
        total_unidades += item["cantidad"]
        monto_total += item["subtotal"]
        precios.append(item["precio"])

    if total_ventas == 0 or not precios:
        return {
            "total_ventas": 0,
            "total_unidades": 0,
            "monto_total": 0.0,
            "precio_promedio": 0.0,
            "precio_minimo": 0.0,
            "precio_maximo": 0.0,
        }

    acumulador_precios = 0.0
    for precio in precios:
        acumulador_precios += precio

    precio_promedio = acumulador_precios / len(precios)
    precio_minimo = min(precios)
    precio_maximo = max(precios)

    return {
        "total_ventas": total_ventas,
        "total_unidades": total_unidades,
        "monto_total": monto_total,
        "precio_promedio": precio_promedio,
        "precio_minimo": precio_minimo,
        "precio_maximo": precio_maximo,
    }


def mostrar_resumen(metricas: MetricasVentas) -> None:
    """Muestra las métricas de forma organizada y legible."""
    resumen = PrettyTable()
    resumen.field_names = ["Métrica", "Valor"]
    resumen.align["Métrica"] = "l"
    resumen.align["Valor"] = "r"

    resumen.add_row(["Cantidad total de ventas registradas", metricas["total_ventas"]])
    resumen.add_row(["Total de unidades vendidas", metricas["total_unidades"]])
    resumen.add_row(["Monto total de las ventas", f"${metricas['monto_total']:,.2f}"])
    resumen.add_row(["Precio promedio de los productos", f"${metricas['precio_promedio']:,.2f}"])
    resumen.add_row(["Precio mínimo registrado", f"${metricas['precio_minimo']:,.2f}"])
    resumen.add_row(["Precio máximo registrado", f"${metricas['precio_maximo']:,.2f}"])

    print("\n=== RESUMEN DE VENTAS ===")
    print(resumen)


def main(ruta_csv: Path = RUTA_CSV, limite: int | None = 20) -> int:
    try:
        registros = leer_ventas(ruta_csv)
    except (FileNotFoundError, IsADirectoryError, ValueError) as exc:
        print(f"Error al procesar '{ruta_csv}': {exc}")
        return 1

    mostrar_registros(registros, limite=limite)
    metricas = calcular_metricas(registros)
    mostrar_resumen(metricas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())