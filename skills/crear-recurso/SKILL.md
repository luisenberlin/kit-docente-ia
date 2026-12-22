---
name: crear-recurso
description: Genera una página web interactiva de estudio (6 modos: Inicio, Test, Tarjetas, Escribir, Clasificar y Examen) a partir de apuntes o PDFs. Guarda los archivos en web/contenidos/ y actualiza web/recursos.json. Úsala con /crear-recurso.
---

# Crear Recurso Interactivo de Estudio

Convierte apuntes, temas o documentos PDF en un recurso interactivo de estudio de 6 modos (Inicio, Test, Tarjetas, Escribir, Clasificar y Examen) totalmente autónomo y adaptado para móviles y ordenadores.

Responde siempre en español.

---

## 1. Leer el contenido de origen

- **Texto pegado en el chat**: Úsalo directamente.
- **PDF adjunto**: Lee y extrae el texto del archivo PDF.
- **Documento Word (.docx)**: Lee el contenido textual.
- **Imágenes o capturas de apuntes**: Extrae el texto mediante lectura directa de la imagen.
- Si no hay contenido adjunto ni pegado, pídelo amablemente antes de continuar.

---

## 2. Estructurar el temario

1. Identifica los **temas principales** (máximo 3 temas por recurso; si hay más, agrúpalos) y sus **apartados numerados** (1.1, 1.2, 2.1...).
2. Asigna un identificador corto y único a cada apartado (`secId` como `"1.1"`, `"1.2"`).
3. Genera un `<slug>` descriptivo en minúsculas y sin tildes ni espacios (ej: `el-atomo-y-la-materia`, `fracciones-y-decimales`).

---

## 3. Generar los archivos en `web/contenidos/`

### A. Archivo de Datos (`web/contenidos/data-<slug>.js`)

Crea la variable global `window.STUDY_DATA` con la siguiente estructura:

```javascript
window.STUDY_DATA = {
  meta: {
    title: "Título completo del tema",
    kicker: "Curso / Nivel",
    h1: "Título principal visible",
    subject: "Nombre de la Asignatura",
    course: "Código o nivel (ej: 3eso, 1bach, primaria)",
    color: "#2563EB", // Color de acento CSS en hex
    icon: "book-open", // obligatorio; el mismo que en recursos.json
    description: "Descripción breve del contenido"
  },
  CONFIG: {
    key: "<slug>-v1",
    temas: [
      { n: 1, name: "Nombre del Tema 1" },
      { n: 2, name: "Nombre del Tema 2" }
    ]
  },
  SECS: [
    // { id, tema (número de CONFIG.temas), name, short }
    { id: "1.1", tema: 1, name: "1.1 Nombre completo", short: "Etiqueta corta" }
  ],
  MCr: [
    // [secId, pregunta, [4 opciones: LA PRIMERA ES LA CORRECTA, el motor las baraja], explicación]
    ["1.1", "¿Cuál es la unidad de densidad en el SI?", ["kg/m³", "kg", "m³", "N/m²"], "La densidad es masa entre volumen."]
  ],
  VFr: [
    // [secId, afirmación, true o false, explicación]
    ["1.1", "La densidad depende del tamaño del objeto.", false, "Es una propiedad característica de la sustancia."]
  ],
  CARDr: [
    // [secId, concepto, definición]
    ["1.1", "Densidad", "Masa por unidad de volumen."]
  ],
  OPENr: [
    // [secId, pregunta, respuesta modelo, [[idea, [palabras que la delatan]], ...]]
    ["1.1", "¿Por qué flota el hielo?", "Porque es menos denso que el agua líquida.",
      [["densidad", ["denso", "densidad"]]]]
  ],
  SORTr: [
    // [secId, título, consigna, [categorías], [[elemento, índice de su categoría empezando en 0], ...]]
    ["1.1", "Cambios físicos y químicos", "Clasifica cada fenómeno:", ["Físico", "Químico"],
      [["Hervir agua", 0], ["Quemar papel", 1]]]
  ]
};
```

#### Reglas de Calidad para el Contenido:
- **Test (`MCr`)**: Mínimo 4 preguntas por apartado. 4 opciones plausibles. Explicación educativa.
- **Verdadero/Falso (`VFr`)**: Balanceado entre afirmativas y falsas.
- **Tarjetas (`CARDr`)**: Definiciones concisas y fáciles de memorizar.
- **Escribir (`OPENr`)**: Incluir palabras clave para autocorrección.

---

### B. Archivo HTML (`web/contenidos/<slug>.html`)

Copia la plantilla `web/tools/templates/recurso.html` sin cambiar su estructura y sustituye solo estos marcadores:

| Marcador | Valor |
|---|---|
| `{{TITLE}}` | Título del recurso |
| `{{SLUG}}` | El `<slug>` |
| `{{SUBJECT_COLOR}}` | El color de acento (`meta.color`) |
| `{{SUBJECT_INK}}` | Color del texto sobre el acento (normalmente `#FFFFFF`) |

---

## 4. Registrar en el catálogo `web/recursos.json`

Lee `web/recursos.json` e inserta una nueva entrada en la lista `"recursos"`:

```json
{
  "id": "<slug>",
  "title": "Título del tema",
  "description": "Descripción breve del contenido y temas que abarca",
  "course": "Nivel o Curso (ej: 3º ESO)",
  "subject": "Nombre de la Asignatura",
  "color": "#2563EB",
  "icon": "book-open",
  "path": "contenidos/<slug>.html",
  "tags": ["Física", "Química"],
  "date": "YYYY-MM-DD"
}
```

---

## 5. Validación

Ejecuta el script de validación para asegurar la integridad de los datos:

```bash
node web/tools/validar-recurso.js web/contenidos/data-<slug>.js
```

Si todo es correcto, confirma al usuario la creación del recurso y proporciona la ruta para abrirlo localmente.
