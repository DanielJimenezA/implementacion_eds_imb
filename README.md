# Avance de Expediente Digital — IMSS-Bienestar

Sitio estático. GitHub Pages: Settings → Pages → Deploy from a branch → main → / (root).

## Actualización local

Instalar `pip install pandas openpyxl`. Ejecutar `python scripts/build_data.py` desde la raíz para generar ambos JSON. Para actualizar solo preparaciones: `python scripts/build_implementacion.py`. La cartografía optimizada existente se conserva; para regenerarla instalar geopandas, colocar la fuente original en data/mexico_estados_original.geojson y ejecutar `python scripts/build_data.py --cartografia`.

Los Excel son fuentes locales, no se necesitan en Pages. No publicar información institucional sin autorización. La fuente cartográfica original supera 100 MB y no se incluye en este paquete; conservarla localmente si se necesita.

Probar con `python -m http.server 8080` y abrir http://localhost:8080. Publicar index.html, css/, js/, assets/, data/unidades.json, data/implementacion.json, data/mexico_estados.geojson y .nojekyll. Conservar el .git existente. Si los Excel ya están rastreados, .gitignore no los retira automáticamente.

Al modificar CSS o JS, actualizar el parámetro ?v= de sus enlaces en index.html para evitar caché antigua. Los JSON solicitan revalidación HTTP. La matriz suma cifras cuantificables y distingue cero de ausencia de dato; solo responde al filtro de entidad. Los decimales ambiguos se conservan como notas sin sumarse.
