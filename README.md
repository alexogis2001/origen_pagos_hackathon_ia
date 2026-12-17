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

## Actualización automática (cada hora)

El workflow `.github/workflows/actualizar-datos.yml` corre cada hora:

1. `scripts/download_data.py` baja las 3 pestañas del Google Sheet como CSV a `data/raw/` con los nombres `PAGOS_HACKATHON.csv`, `CALIXTA.csv` y `WHATSAPP_I6.csv`.
2. `scripts/build.py` regenera `assets/js/data.js` e `index.html`.
3. Si hay cambios, hace commit y push a `main` (GitHub Pages se republica solo).

Requisitos: el Sheet debe estar como **"Cualquier persona con el enlace → Lector"** y en Settings → Actions → General → *Workflow permissions* debe estar **Read and write**. Los CSV no se suben al repo (`.gitignore`); sólo se publican los datos agregados.
Para correrlo a mano: pestaña **Actions → Actualizar datos cada hora → Run workflow**.

## Actualizar los datos (manual)

```bash
pip install -r requirements.txt
python scripts/build.py --raw data/raw
```

Luego sube los cambios (`index.html` y `assets/js/data.js`).

### Cómo se cuentan las ventas

- **Una venta = una matrícula única** de `PAGOS_HACKATHON`. Si una matrícula aparece más de una vez, se cuenta una sola vez.
- La venta se cuenta en el **mes de la venta** (columna `MES` de Pagos) y en su **PC de origen** (Calixta, WhatsApp i6, Llamada, etc.).
- **Un solo enlace venta → chat.** Cada venta de Calixta o WhatsApp i6 se liga una vez a su primera fila de chat con `Fue Venta` = SI. Equipo, medio, primer mensaje y fecha de envío salen de ese enlace. **Pagos, Calixta y WhatsApp i6 leen ese mismo enlace**, así que muestran los mismos números.
- **Pagos muestra las interacciones de origen de cada venta** con la misma lógica que las páginas de chat:
  - Si el grupo de la venta tiene equipo, medio y primer mensaje, Pagos muestra todas las filas del chat de ese grupo (mismo mes, equipo, medio, fecha y primer mensaje). Es el mismo número que en Calixta o WhatsApp i6, y cada grupo se cuenta una sola vez.
  - Si el grupo no está clasificado ("Sin dato"), el grupo del chat mezcla miles de filas ajenas a la venta; por eso Pagos muestra sólo las filas de chat de la matrícula de esa venta.
- Si una venta no tiene fila de chat queda como "Sin registro en chat". Si la fila existe pero le faltan datos, queda como "Sin dato".
- Las filas de los chats son **interacciones**; nunca suman ventas por sí mismas.
- El build revisa que Pagos y cada página den el mismo número por PC, mes y medio; si no cuadra, el script se detiene con un error.

## Publicar en GitHub Pages

Settings → Pages → Branch `main` → carpeta `/ (root)`.

## Privacidad

El sitio sólo contiene conteos y montos agregados. No incluye nombres, teléfonos ni matrículas.
