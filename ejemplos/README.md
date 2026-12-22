# Ejemplos Prácticos — Kit Docente con IA

Esta carpeta contiene un caso real completo de Física y Química de 3º ESO («El Átomo y la Materia») para ilustrar cómo se estructura cada componente del kit.

## Dónde está cada ejemplo

- **Recurso interactivo**: `web/contenidos/atomo-y-materia.html` y `data-atomo-y-materia.js`.
- **Examen y solucionario**: `skills/crear-examen/assets/ejemplo/examen.json`.
- **Informes y hojas de refuerzo**: `skills/informe-examen/assets/ejemplo/` (datos inventados).

## Cómo probarlo
1. Lanza el servidor local desde la raíz del kit:
   ```bash
   python3 -m http.server 8000 --directory web
   ```
2. Abre en tu navegador: [http://localhost:8000](http://localhost:8000)
3. Verás la tarjeta de «El Átomo y la Materia» lista para probar los 6 modos de estudio interactivos.
