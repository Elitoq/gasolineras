"""Descarga los precios del Ministerio y genera los datos de la web.

Genera:
  _site/data.json       estaciones y precios actuales (compacto)
  historial.json        media diaria por provincia y combustible (se guarda en el repo)

Uso:  python build.py              -> descarga de la API
      python build.py fichero.json -> usa un JSON ya descargado (pruebas, sin historial remoto)
"""
import json
import shutil
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import mean

BASE = 'https://energia.serviciosmin.gob.es/ServiciosRestCarburantes/PreciosCarburantes/'
URL, URL_HIST = BASE + 'EstacionesTerrestres/', BASE + 'EstacionesTerrestresHist/'

# clave corta -> (columna de la API, nombre que se muestra)
COMBUSTIBLES = {
    'g95': ('Precio Gasolina 95 E5', 'Gasolina 95'),
    'g98': ('Precio Gasolina 98 E5', 'Gasolina 98'),
    'ga': ('Precio Gasoleo A', 'Diésel'),
    'gap': ('Precio Gasoleo Premium', 'Diésel Premium'),
    'g95e10': ('Precio Gasolina 95 E10', 'Gasolina 95 E10'),
    'glp': ('Precio Gases licuados del petróleo', 'GLP'),
}
SITE, HIST = Path('_site'), Path('historial.json')
PUBLICADA = 'https://elitoq.github.io/gasolineras/data.json'  # copia de respaldo si la API no responde
DIAS_HIST, RELLENO_POR_EJECUCION = 120, 4


def pedir(url: str, intentos: int = 4) -> dict:
    peticion = urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'gasolineras-web/1.0'})
    for i in range(1, intentos + 1):
        try:
            with urllib.request.urlopen(peticion, timeout=90) as r:
                return json.load(r)
        except Exception as e:  # la API a veces tarda o corta la conexión
            print(f'{url} · intento {i} fallido: {e}')
            if i < intentos:
                time.sleep(15 * i)
    raise RuntimeError(f'No se pudo descargar {url}')


def num(texto: str):
    return float(texto.replace(',', '.')) if texto and texto.strip() else None


def estaciones(datos: dict) -> list:
    filas = []
    for e in datos['ListaEESSPrecio']:
        lat, lon = num(e['Latitud']), num(e['Longitud (WGS84)'])
        precios = [num(e.get(col, '')) for col, _ in COMBUSTIBLES.values()]
        if lat is None or lon is None or not any(precios):
            continue
        filas.append([
            e['IDEESS'], e.get('Tipo Venta', 'P'), e['IDProvincia'], e['IDMunicipio'], e['Rótulo'].strip(), e['Dirección'].strip().title(),
            e['Municipio'].strip(), e['Provincia'].strip().title(), e['C.P.'].strip(), e['Horario'].strip(),
            round(lat, 5), round(lon, 5), *precios,
        ])
    return filas


def medias(filas: list) -> dict:
    """Precio medio por provincia (y 'España') y combustible, solo estaciones de venta al público."""
    acc = defaultdict(lambda: defaultdict(list))
    for f in filas:
        if f[1] == 'R':
            continue
        for k, p in zip(COMBUSTIBLES, f[12:]):
            if p:
                acc[f[7]][k].append(p)
                acc['España'][k].append(p)
    return {prov: {k: round(mean(v), 4) for k, v in comb.items()} for prov, comb in acc.items()}


def actualizar_historial(filas: list, hoy: date, remoto: bool) -> None:
    hist = json.loads(HIST.read_text('utf-8')) if HIST.exists() else {}
    hist.setdefault(hoy.isoformat(), medias(filas))
    if remoto:  # rellena días pasados que falten con el endpoint histórico, unos pocos por ejecución
        faltan = [d for d in (hoy - timedelta(days=i) for i in range(1, 31)) if d.isoformat() not in hist]
        for d in faltan[:RELLENO_POR_EJECUCION]:
            try:
                hist[d.isoformat()] = medias(estaciones(pedir(URL_HIST + d.strftime('%d-%m-%Y'), intentos=1)))
                print(f'Historial rellenado: {d}')
            except Exception as e:
                print(f'No se pudo rellenar {d}: {e}')
                break
    hist = dict(sorted(hist.items())[-DIAS_HIST:])
    HIST.write_text(json.dumps(hist, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    shutil.copy(HIST, SITE / HIST.name)
    print(f'Historial: {len(hist)} días')


def respaldo() -> None:
    """La API no responde: se vuelve a publicar la última data.json para que los cambios de la web salgan igual."""
    SITE.mkdir(exist_ok=True)
    with urllib.request.urlopen(PUBLICADA, timeout=60) as r:
        datos = json.load(r)
    ancho = 12 + len(COMBUSTIBLES)  # formato actual de cada fila
    for f in datos['filas']:
        if len(f) == ancho - 1:      # formato anterior, sin IDMunicipio
            f.insert(3, '')
    datos['combustibles'] = [[k, nombre, col] for k, (col, nombre) in COMBUSTIBLES.items()]
    (SITE / 'data.json').write_text(json.dumps(datos, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    if HIST.exists():
        shutil.copy(HIST, SITE / HIST.name)
    print('API sin respuesta: se publica la última copia de los datos')


def main() -> None:
    remoto = len(sys.argv) == 1
    try:
        datos = pedir(URL, intentos=3) if remoto else json.loads(Path(sys.argv[1]).read_text('utf-8'))
    except RuntimeError:
        return respaldo()
    filas = estaciones(datos)
    if len(filas) < 50:  # protección: no publicar datos vacíos o rotos
        sys.exit(f'Solo {len(filas)} estaciones: algo falla, no se publica')

    SITE.mkdir(exist_ok=True)
    (SITE / 'data.json').write_text(json.dumps({
        'fecha': datos['Fecha'],
        'generado': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'combustibles': [[k, nombre, col] for k, (col, nombre) in COMBUSTIBLES.items()],
        'filas': filas,
    }, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    print(f'{len(filas)} estaciones · {datos["Fecha"]}')

    hoy = datetime.strptime(datos['Fecha'][:10], '%d/%m/%Y').date()
    actualizar_historial(filas, hoy, remoto)


if __name__ == '__main__':
    main()
