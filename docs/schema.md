# Esquema de Datos - Pipeline de Libros

Este documento describe el esquema de los datasets generados en la capa `standard`.

---

## `dim_book.parquet`

Tabla dimensional principal con los datos de libros limpios, integrados y deduplicados. Un registro por libro canónico.

| Columna            | Tipo de Dato   | Descripción                                                                 | Ejemplo                               |
|--------------------|----------------|-----------------------------------------------------------------------------|---------------------------------------|
| `book_id`          | string         | Identificador único del libro. Prioriza el ISBN-13; si no existe, genera un hash. | `9781449361327`                       |
| `title`            | string         | Título del libro, seleccionado por regla de supervivencia (el más largo).  | `Data Science for Business`           |
| `authors`          | string         | Autor(es) del libro, consolidados de ambas fuentes.                         | `Foster Provost, Tom Fawcett`         |
| `publisher`        | string         | Editorial del libro (fuente: Google Books).                                 | `"O'Reilly Media, Inc."`              |
| `publication_date` | string (ISO)   | Fecha de publicación en formato YYYY-MM-DD.                                 | `2013-07-27`                          |
| `language`         | string (BCP-47)| Código de idioma en formato BCP-47 (ej. `en`, `es`).                        | `en`                                  |
| `categories`       | string         | Categorías del libro, separadas por coma (fuente: Google Books).            | `Business & Economics`                |
| `price_amount`     | float          | Precio del libro (fuente: Google Books).                                    | `30.99`                               |
| `price_currency`   | string (ISO)   | Código de moneda en formato ISO-4217 (fuente: Google Books).                | `EUR`                                 |
| `isbn13`           | string         | ISBN de 13 dígitos.                                                         | `9781449361327`                       |
| `isbn10`           | string         | ISBN de 10 dígitos.                                                         | `1449361327`                          |
| `isbn13_is_valid`  | boolean        | Flag que indica si el ISBN-13 pasa la validación de checksum.               | `True`                                |
| `rating`           | float          | Valoración media del libro (fuente: Goodreads).                             | `4.13`                                |
| `ratings_count`    | integer        | Número total de valoraciones (fuente: Goodreads).                           | `2623`                                |
| `book_url`         | string         | URL a la página del libro en Goodreads.                                     | `https://www.goodreads.com/...`       |

---

## `book_source_detail.parquet`

Tabla de trazabilidad que contiene una copia fiel de todos los registros extraídos de las fuentes originales antes de cualquier transformación mayor.

| Columna      | Tipo de Dato | Descripción                                                |
|--------------|--------------|------------------------------------------------------------|
| `title`      | string       | Título original de la fuente.                              |
| `authors`    | string       | Autores originales de la fuente (`author` en Goodreads).   |
| `isbn13`     | string       | ISBN-13 original de la fuente.                             |
| `source`     | string       | Nombre de la fuente (`goodreads` o `google_books`).        |
| `...`        | ...          | Resto de columnas originales específicas de cada fuente.   |