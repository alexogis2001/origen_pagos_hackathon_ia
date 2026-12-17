# Datos de origen

Aquí vive `PAGOS_HACKATHON.csv` (ligero, versión actualizada).

Por tamaño **no se incluyen** `WHATSAPP_I6.csv` (~52 MB) ni `CALIXTA.csv` (~27 MB).
Para regenerar el sitio, copia los tres archivos a esta carpeta (o apunta a otra con `--raw`) y ejecuta:

    python scripts/build.py --raw data/raw

Contienen datos personales; no los subas a un repositorio público.
