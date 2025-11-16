# src/utils_quality.py

import json
from pathlib import Path

OUTPUT_FILE = Path("docs/quality_metrics.json")

def run_quality_checks_and_save_metrics(
    df_goodreads, df_google, df_integrated, df_final, duplicates_found
):
    """
    Calcula un conjunto de métricas de calidad y las guarda en un archivo JSON.
    """
    metrics = {
        "filas_por_fuente": {
            "goodreads": len(df_goodreads),
            "google_books": len(df_google)
        },
        "filas_integradas_antes_deduplicacion": len(df_integrated),
        "filas_finales": len(df_final),
        "duplicados_encontrados": duplicates_found,
        "nulos_por_campo_final": {
            "title": (df_final['title'].isnull().sum() / len(df_final)) * 100 if not df_final.empty else 0,
            "isbn13": (df_final['isbn13'].isnull().sum() / len(df_final)) * 100 if not df_final.empty else 0,
            "price_amount": (df_final['price_amount'].isnull().sum() / len(df_final)) * 100 if not df_final.empty else 0,
        },
        "validaciones": {
            # Estas validaciones se hacen sobre el DataFrame final
            "porcentaje_isbn13_validos": (df_final['isbn13_is_valid'].sum() / len(df_final)) * 100 if 'isbn13_is_valid' in df_final.columns and not df_final.empty else 0,
            "porcentaje_fechas_validas_iso": (df_final['publication_date'].str.match(r'^\d{4}-\d{2}-\d{2}$', na=False).sum() / len(df_final)) * 100 if not df_final.empty else 0,
        }
    }

    # Asegurarse de que el directorio 'docs' exista
    OUTPUT_FILE.parent.mkdir(exist_ok=True)

    try:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(metrics, f, ensure_ascii=False, indent=4)
        print(f"Métricas de calidad guardadas en '{OUTPUT_FILE}'.")
    except IOError as e:
        print(f"Error al guardar el archivo de métricas: {e}")
        
    return metrics