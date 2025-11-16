# src/integrate_pipeline.py

import pandas as pd
import numpy as np
from pathlib import Path
import hashlib
import re

from utils_isbn import is_valid_isbn13
from utils_quality import run_quality_checks_and_save_metrics

# --- CONSTANTES ---
# ... (igual que antes) ...
LANDING_DIR = Path("landing")
STANDARD_DIR = Path("standard")

GOODREADS_INPUT = LANDING_DIR / "goodreads_books.json"
GOOGLEBOOKS_INPUT = LANDING_DIR / "googlebooks_books.csv"

DIM_BOOK_OUTPUT = STANDARD_DIR / "dim_book.parquet"
SOURCE_DETAIL_OUTPUT = STANDARD_DIR / "book_source_detail.parquet"

def get_grouping_key(row):
    """Crea una clave de agrupación robusta usando el título y el primer autor."""
    title = str(row.get('title', '') or '').lower()
    authors = str(row.get('authors', '') or '').lower()
    
    # Normalizar título: quitar subtítulo, caracteres especiales y tomar primeras 4 palabras
    title_norm = re.sub(r'[\W_]+', '', title.split(':')[0])
    title_part = "".join(title_norm.split()[:4])
    
    author_part = ""
    if authors and authors != 'nan':
        first_author = authors.split(',')[0].strip()
        author_part = first_author.split()[-1]
        
    return f"{title_part}_{author_part}"

def create_canonical_id(row):
    # ... (sin cambios) ...
    isbn = str(row.get('isbn13', '') or '').strip()
    if isbn and isbn not in ['nan', 'None', '']:
        return isbn
    key_str = f"{str(row.get('title', '')).lower()}{str(row.get('authors', '')).lower()}{str(row.get('publisher', '')).lower()}"
    return hashlib.sha1(key_str.encode('utf-8')).hexdigest()


def main():
    print("\nIniciando Fase 3: Integración y Estandarización...")
    STANDARD_DIR.mkdir(exist_ok=True)
    
    print("Leyendo archivos de la capa 'landing'...")
    try:
        df_goodreads = pd.read_json(GOODREADS_INPUT, dtype=str)
        df_google = pd.read_csv(GOOGLEBOOKS_INPUT, dtype=str)
    except FileNotFoundError as e:
        print(f"Error: {e}"); return
    
    df_goodreads_raw = df_goodreads.copy()
    df_google_raw = df_google.copy()
    df_goodreads_raw['source'] = 'goodreads'
    df_google_raw['source'] = 'google_books'
    df_source_detail = pd.concat([df_goodreads_raw, df_google_raw], ignore_index=True)
    
    print("Normalizando columnas y tipos...")
    df_goodreads.rename(columns=str.lower, inplace=True)
    df_google.rename(columns=str.lower, inplace=True)
    if 'author' in df_goodreads.columns:
        df_goodreads.rename(columns={'author': 'authors'}, inplace=True)
    
    df_goodreads['source'] = 'goodreads'
    df_google['source'] = 'google_books'
    
    print("Consolidando y deduplicando datos...")
    df_combined = pd.concat([df_goodreads, df_google], ignore_index=True)
    
    df_combined['grouping_key'] = df_combined.apply(get_grouping_key, axis=1)

    df_combined['source_priority'] = df_combined['source'].apply(lambda x: 0 if x == 'google_books' else 1)
    df_combined.sort_values(by=['grouping_key', 'source_priority'], ascending=[True, True], inplace=True)
    
    agg_rules = {col: 'first' for col in df_combined.columns if col not in ['title', 'authors']}
    agg_rules['title'] = lambda x: max(x.dropna(), key=len, default=None)
    agg_rules['authors'] = lambda x: ', '.join(sorted(list(set(filter(None, [item.strip() for sublist in x.dropna().str.split(',') for item in sublist])))))
    
    df_final = df_combined.groupby('grouping_key', as_index=False).agg(agg_rules)
    
    print("Generando IDs canónicos y normalización final...")
    df_final['book_id'] = df_final.apply(create_canonical_id, axis=1)
    df_final.drop_duplicates(subset=['book_id'], keep='first', inplace=True, ignore_index=True)
    assert df_final['book_id'].is_unique

    # --- CAMBIO CLAVE: Cálculo correcto de duplicados ---
    # Los duplicados son el número total de filas menos el número de grupos únicos que creamos.
    duplicates_found = len(df_combined) - len(df_final)

    df_final['publication_date'] = pd.to_datetime(df_final['pub_date'], errors='coerce').dt.strftime('%Y-%m-%d').replace('NaT', np.nan)
    df_final['language'] = df_final['language'].astype(str).str.lower().replace('nan', np.nan)
    df_final['price_currency'] = df_final['price_currency'].astype(str).str.upper().replace('NAN', np.nan)
    df_final['price_amount'] = pd.to_numeric(df_final['price_amount'], errors='coerce')
    df_final['ratings_count'] = pd.to_numeric(df_final['ratings_count'], errors='coerce')
    df_final['rating'] = pd.to_numeric(df_final['rating'], errors='coerce')
    df_final['isbn13_is_valid'] = df_final['isbn13'].apply(lambda x: is_valid_isbn13(x) if pd.notna(x) and x not in ['None', 'nan'] else False)
    
    print("Ejecutando controles de calidad...")
    run_quality_checks_and_save_metrics(df_goodreads_raw, df_google_raw, df_combined, df_final, int(duplicates_found))
    
    print("Guardando artefactos en la capa 'standard'...")
    final_schema_cols = [
        'book_id', 'title', 'authors', 'publisher', 'publication_date', 
        'language', 'categories', 'price_amount', 'price_currency', 
        'isbn13', 'isbn10', 'isbn13_is_valid',
        'rating', 'ratings_count', 'book_url'
    ]
    df_to_save = df_final.reindex(columns=final_schema_cols)
    df_to_save.to_parquet(DIM_BOOK_OUTPUT, index=False)
    df_source_detail.to_parquet(SOURCE_DETAIL_OUTPUT, index=False)
    
    print(f"Archivos Parquet guardados correctamente en '{STANDARD_DIR}'.")
    print(f"\nFase 3 completada con éxito. Se generaron {len(df_to_save)} registros únicos.")

if __name__ == "__main__":
    main()