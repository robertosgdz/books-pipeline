# Mini-Pipeline de Libros

**Autor:** Roberto Segado Díaz  
**Repositorio:** [https://github.com/robertosgdz/books-pipeline](https://github.com/robertosgdz/books-pipeline)

---

## Descripción del Proyecto

Este repositorio contiene un mini-pipeline de datos implementado en Python. El objetivo del proyecto es construir un flujo de **Extracción -> Enriquecimiento -> Integración** para un conjunto de libros sobre "Data Science".

El pipeline sigue estos pasos:
1.  **Extrae** datos de libros desde [Goodreads](https://www.goodreads.com/) mediante web scraping.
2.  **Enriquece** los datos obtenidos utilizando la [Google Books API](https://developers.google.com/books).
3.  **Integra** y consolida ambas fuentes en un modelo de datos canónico, aplicando controles de calidad, normalizaciones y reglas de supervivencia.

El resultado final son dos datasets limpios en formato Parquet: una tabla dimensional de libros (`dim_book`) y una tabla de trazabilidad (`book_source_detail`).

## Estructura del Repositorio

```
books-pipeline/
├─ README.md                 # Documentación principal
├─ requirements.txt          # Dependencias del proyecto
├─ .env.example              # Plantilla para la clave de API
├─ landing/                  # Datos crudos extraídos
│  ├─ goodreads_books.json
│  └─ googlebooks_books.csv
├─ standard/                 # Datasets finales y limpios
│  ├─ dim_book.parquet
│  └─ book_source_detail.parquet
├─ docs/                     # Documentación y métricas
│  ├─ schema.md
│  └─ quality_metrics.json
└─ src/                      # Código fuente
   ├─ scrape_goodreads.py     # Script de extracción (Fase 1)
   ├─ enrich_googlebooks.py   # Script de enriquecimiento (Fase 2)
   ├─ integrate_pipeline.py   # Script de integración (Fase 3)
   ├─ utils_quality.py        # Módulo de utilidades para calidad
   └─ utils_isbn.py           # Módulo de utilidades para ISBN
```

## Cómo Ejecutar el Pipeline

### 1. Prerrequisitos

- Python 3.9+
- Git

### 2. Configuración del Entorno

1.  **Clonar el repositorio:**
    ```bash
    git clone https://github.com/robertosgdz/books-pipeline.git
    cd books-pipeline
    ```

2.  **Crear un entorno virtual e instalar dependencias:**
    ```bash
    python -m venv venv
    # En Windows PowerShell
    .\venv\Scripts\Activate.ps1
    # En macOS/Linux
    # source venv/bin/activate
    
    pip install -r requirements.txt
    ```

3.  **Configurar la clave de API:**
    - Obtén una clave de API para la **Google Books API** desde la Google Cloud Console.
    - Copia el archivo `.env.example` a un nuevo archivo llamado `.env`.
    - Pega tu clave de API en el archivo `.env`:
      ```
      GOOGLE_BOOKS_API_KEY="TU_API_KEY_AQUI"
      ```

### 3. Ejecución del Pipeline Completo

Ejecuta los scripts en orden desde la raíz del proyecto.

**Paso 1: Extracción de Goodreads**
El scraper tiene dos estrategias: `fast` (rápida, sin ISBN) y `full` (lenta, con Selenium, para obtener ISBNs).

```bash
# Opción A (Recomendada y Robusta)
python src/scrape_goodreads.py --strategy full

# Opción B (Rápida, para pruebas)
python src/scrape_goodreads.py --strategy fast
```
**Resultado:** Se genera `landing/goodreads_books.json`.

**Paso 2: Enriquecimiento con Google Books API**
```bash
python src/enrich_googlebooks.py
```
**Resultado:** Se genera `landing/googlebooks_books.csv`.

**Paso 3: Integración y Estandarización**
```bash
python src/integrate_pipeline.py
```
**Resultado:** Se generan los archivos finales en `standard/` y `docs/`.

## Resultados

El pipeline genera cuatro artefactos principales:
- **`standard/dim_book.parquet`:** Una tabla con **10-15 registros únicos**, donde cada fila representa un libro consolidado con la mejor información de ambas fuentes.
- **`standard/book_source_detail.parquet`:** Una tabla de trazabilidad con todos los registros originales (aprox. 30 filas).
- **`docs/quality_metrics.json`:** Un informe con métricas clave del proceso, como el número de filas procesadas, duplicados eliminados y porcentajes de valores nulos en campos importantes.
- **`docs/schema.md`:** La documentación detallada del esquema de las tablas Parquet.

## Metadatos de Extracción

### Goodreads (Scraping)
- **URL de Búsqueda:** `https://www.goodreads.com/search?q=data+science`
- **User-Agent:** `Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...`
- **Selectores CSS/XPath Clave:**
  - Tabla de libros: `table.tableList`
  - Título y URL: `a.bookTitle`
  - Autor: `a.authorName`
  - Rating: `span.minirating`
  - (Estrategia `full`):
    - Botón de detalles: `button[aria-label="Book details and editions"]`
    - Contenedor de ISBN: `//dt[text()='ISBN']/following-sibling::dd`

### Google Books (CSV)
- **Codificación:** `UTF-8`
- **Separador:** `,` (coma)

## Decisiones Clave de Diseño

1.  **Doble Estrategia de Scraping:** Se implementaron dos métodos para la Fase 1. La estrategia `full` (con Selenium) es la preferida ya que obtiene los ISBNs, que son cruciales para una integración de alta precisión. La estrategia `fast` (con `requests`) sirve como un fallback rápido que demuestra la necesidad del enriquecimiento, ya que conduce a una menor calidad en la consolidación final.

2.  **Estrategia de Búsqueda en API:** El script `enrich_googlebooks.py` prioriza la búsqueda por ISBN-13 y ISBN-10. Si estos fallan o no están disponibles (como en la estrategia `fast`), recurre a una búsqueda menos precisa por `título` + `autor`.

3.  **Modelo Canónico y Clave Única:**
    - Se eligió el **ISBN-13** como el identificador de negocio principal (`book_id`) por ser un estándar universal.
    - Como fallback para libros sin una correspondencia de ISBN, se genera un `hash SHA-1` a partir de la concatenación normalizada de `título`, `autores` y `editorial`, asegurando un ID único y determinista.

4.  **Integración y Deduplicación:**
    - El método final de integración es un proceso de **concatenar, agrupar y agregar**.
    - **Clave de Agrupación:** Se genera una `grouping_key` robusta a partir de una versión normalizada del título y el apellido del autor principal para identificar registros que probablemente pertenecen al mismo libro.
    - **Consolidación:** Se utiliza `groupby().agg()` en `pandas` para consolidar cada grupo en un único "golden record", aplicando las reglas de supervivencia.

5.  **Reglas de Supervivencia:**
    - **Prioridad de Fuente:** Se da prioridad a los datos de **Google Books** al ordenar los datos antes de la agregación, considerándola una fuente más estructurada.
    - **`first()` como regla general:** Para la mayoría de los campos (`publisher`, `isbn13`, `language`, etc.), se toma el primer valor no nulo del grupo, que corresponderá al de Google Books si existe.
    - **Título:** Se elige el título más largo disponible en el grupo, asumiendo que es el más completo (ej., incluye subtítulo).
    - **Campos de Múltiples Valores (autores):** Se combinan los valores de ambas fuentes y se eliminan los duplicados para crear una lista única y completa.

6.  **Calidad de Datos:** Se implementa una aserción bloqueante (`assert df_final['book_id'].is_unique`) que detiene el pipeline si la unicidad de la clave final falla, evitando la corrupción de datos. Las métricas clave del proceso se exportan a `docs/quality_metrics.json`.

---
