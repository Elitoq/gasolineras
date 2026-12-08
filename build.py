"""Descarga los precios del Ministerio y genera _site/data.json compacto para la web.

Uso:  python build.py            -> descarga de la API
      python build.py fichero.json -> usa un JSON ya descargado (pruebas)
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = ('https://energia.serviciosmin.gob.es/ServiciosRestCarburantes/'
       'PreciosCarburantes/EstacionesTerrestres/')

# clave corta -> (columna de la API, nombre que se muestra)
COMBUSTIBLES = {
    'g95': ('Precio Gasolina 95 E5', 'Gasolina 95'),
    'g98': ('Precio Gasolina 98 E5', 'Gasolina 98'),
    'ga': ('Precio Gasoleo A', 'Diésel'),
    'gap': ('Precio Gasoleo Premium', 'Diésel Premium'),
    'g95e10': ('Precio Gasolina 95 E10', 'Gasolina 95 E10'),
    'glp': ('Precio Gases licuados del petróleo', 'GLP'),
}
SALIDA = Path('_site/data.json')


def descargar() -> dict:
    peticion = urllib.request.Request(
        URL, headers={'Accept': 'application/json', 'User-Agent': 'gasolineras-web/1.0'})
    for intento in range(1, 5):
        try:
            with urllib.request.urlopen(peticion, timeout=120) as r:
                return json.load(r)
        except Exception as e:  # la API a veces tarda o corta la conexión
            print(f'Intento {intento} fallido: {e}')
            time.sleep(15 * intento)
    sys.exit('No se pudo descargar la API')


def num(texto: str):
    return float(texto.replace(',', '.')) if texto and texto.strip() else None


def main() -> None:
    datos = json.loads(Path(sys.argv[1]).read_text('utf-8')) if len(sys.argv) > 1 else descargar()

    filas = []
    for e in datos['ListaEESSPrecio']:
        lat, lon = num(e['Latitud']), num(e['Longitud (WGS84)'])
        precios = [num(e.get(col, '')) for col, _ in COMBUSTIBLES.values()]
        if lat is None or lon is None or not any(precios):
            continue
        filas.append([
            e['Rótulo'].strip(), e['Dirección'].strip().title(), e['Municipio'].strip(),
            e['Provincia'].strip().title(), e['C.P.'].strip(), e['Horario'].strip(),
            round(lat, 5), round(lon, 5), *precios,
        ])

    if len(filas) < 50:  # protección: no publicar datos vacíos o rotos
        sys.exit(f'Solo {len(filas)} estaciones: algo falla, no se publica')

    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps({
        'fecha': datos['Fecha'],
        'generado': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'combustibles': [[k, nombre] for k, (_, nombre) in COMBUSTIBLES.items()],
        'filas': filas,
    }, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    print(f'{len(filas)} estaciones · {datos["Fecha"]} · {SALIDA.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
