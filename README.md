# Origen de ventas · Hackathon IA

Dashboard estático que muestra de dónde vienen las ventas del Hackathon IA, cruzando **Pagos**, **Calixta** y **WhatsApp i6**.

## Estructura

```
├── index.html                 Página principal (generada por build.py)
├── .nojekyll                  Necesario para GitHub Pages
├── requirements.txt
├── assets/
│   ├── css/styles.css         Estilos (tema claro/oscuro, responsive)
│   ├── js/app.js              Filtros, gráficas y tablas
│   ├── js/data.js             Datos agregados (generado)
│   └── img/                   Logo, favicon e íconos
├── src/index.template.html    Plantilla HTML (edita aquí, no en index.html)
├── scripts/build.py           Procesa los CSV y genera data.js + index.html
└── data/raw/                  CSV de origen (ver data/raw/README.md)
```

## Actualizar los datos

```bash
pip install -r requirements.txt
python scripts/build.py --raw data/raw
```

Luego sube los cambios (`index.html` y `assets/js/data.js`).

## Publicar en GitHub Pages

Settings → Pages → Branch `main` → carpeta `/ (root)`.

## Privacidad

El sitio sólo contiene conteos y montos agregados. No incluye nombres, teléfonos ni matrículas.
