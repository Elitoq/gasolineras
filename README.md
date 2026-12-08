# Gasolineras baratas

Web para encontrar la gasolinera más barata cerca de ti, con los precios oficiales del Ministerio.

- **Actualización automática:** una GitHub Action descarga los precios cada 30 minutos y vuelve a publicar la web. Cada vez que abres la página se cargan los datos más recientes, y si la tienes abierta se recargan cada 10 minutos.
- **Alojamiento:** GitHub Pages. Es gratis y funciona en móvil y ordenador sin servidor propio.

## Ficheros

| Fichero | Qué hace |
|---|---|
| `index.html` | La web completa: buscador, mapa (Leaflet + OpenStreetMap) y lista |
| `build.py` | Descarga la API, genera `data.json` y actualiza `historial.json` (solo librería estándar) |
| `historial.json` | Precio medio diario por provincia y combustible (lo actualiza la Action) |
| `sw.js`, `manifest.webmanifest`, `icon-*.png` | Instalación como app en el móvil y funcionamiento con mala cobertura |
| `.github/workflows/actualizar.yml` | Ejecuta `build.py` cada 30 min y publica en GitHub Pages |

## Publicarla (unos 5 minutos)

1. Crea un repositorio **público** en GitHub, por ejemplo `gasolineras`.
2. Sube estos ficheros, incluida la carpeta oculta `.github`. La forma más fácil:
   ```bash
   cd gasolineras-web
   git init && git add . && git commit -m "Web de gasolineras"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/gasolineras.git
   git push -u origin main
   ```
3. En el repositorio, ve a **Settings → Pages → Build and deployment → Source** y elige **GitHub Actions**.
4. Ve a **Actions → "Actualizar precios y publicar" → Run workflow** para la primera publicación (tarda 1–2 min).
5. Tu web estará en `https://TU_USUARIO.github.io/gasolineras/`. En el móvil, ábrela y elige **Añadir a pantalla de inicio**: se abrirá como una app.

## Mantenimiento

- La Action guarda el historial una vez al día con un commit, lo que también mantiene el repositorio activo (GitHub pausa los workflows programados tras 60 días sin actividad).
- Si una ejecución falla (la API del Ministerio a veces tarda o se cae), la web sigue mostrando los últimos datos publicados, y la página indica en rojo cuándo los datos tienen más de 3 horas.
- Probar en local: `python build.py && cp index.html _site/ && python -m http.server -d _site`. Después abre `http://localhost:8000`.
