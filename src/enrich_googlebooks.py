# src/enrich_googlebooks.py

import requests
import json
import pandas as pd
import os
from dotenv import load_dotenv
from pathlib import Path
import time
from utils_isbn import is_valid_isbn13, is_valid_isbn10 # Importamos nuestras utilidades

# --- CONSTANTES ---
load_dotenv()
API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY")
BOOKS_API_URL = "https://www.googleapis.com/books/v1/volumes"
INPUT_FILE = Path("landing/goodreads_books.json")
OUTPUT_DIR = Path("landing")
OUTPUT_FILE = OUTPUT_DIR / "googlebooks_books.csv"

def search_book_in_google_books(book):
    """
    Busca un libro en la Google Books API con una estrategia de prioridad:
    1. Por ISBN-13 válido.
    2. Por ISBN-10 válido.
    3. Por título y autor.
    """
    if not API_KEY:
        return None

    # Estrategia 1: Búsqueda por ISBN-13
    isbn13 = str(book.get("isbn13", "") or "").strip()
    if isbn13 and is_valid_isbn13(isbn13):
        print(f"  -> Buscando por ISBN-13: {isbn13}")
        query = f"isbn:{isbn13}"
        item = execute_query(query)
        if item:
            return item

    # Estrategia 2: Búsqueda por ISBN-10
    isbn10 = str(book.get("isbn10", "") or "").strip()
    if isbn10 and is_valid_isbn10(isbn10):
        print(f"  -> Buscando por ISBN-10: {isbn10}")
        query = f"isbn:{isbn10}"
        item = execute_query(query)
        if item:
            return item
    
    # Estrategia 3: Fallback a título y autor
    title = book.get("title", "")
    author = book.get("author", "")
    if title and author:
        print(f"  -> Buscando por Título y Autor: '{title}'")
        query = f"intitle:{title}+inauthor:{author}"
        return execute_query(query)

    return None

def execute_query(query):
    """Ejecuta una consulta a la API de Google Books y devuelve el primer resultado."""
    params = {"q": query, "key": API_KEY, "maxResults": 1}
    try:
        response = requests.get(BOOKS_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        if "items" in data and len(data["items"]) > 0:
            return data["items"][0]
    except requests.exceptions.RequestException as e:
        print(f"    -> Error en la petición a Google Books API: {e}")
    return None


def extract_book_details(item):
    # ... (Esta función no necesita cambios, la mantenemos igual) ...
    volume_info = item.get("volumeInfo", {})
    sale_info = item.get("saleInfo", {})
    
    isbn13, isbn10 = None, None
    identifiers = volume_info.get("industryIdentifiers", [])
    for identifier in identifiers:
        if identifier["type"] == "ISBN_13":
            isbn13 = identifier["identifier"]
        elif identifier["type"] == "ISBN_10":
            isbn10 = identifier["identifier"]

    price_amount, price_currency = None, None
    if sale_info.get("saleability") == "FOR_SALE":
        list_price = sale_info.get("listPrice", {})
        price_amount = list_price.get("amount")
        price_currency = list_price.get("currencyCode")
        
    details = {
        "gb_id": item.get("id"),
        "title": volume_info.get("title"),
        "subtitle": volume_info.get("subtitle"),
        "authors": ", ".join(volume_info.get("authors", [])),
        "publisher": volume_info.get("publisher"),
        "pub_date": volume_info.get("publishedDate"),
        "language": volume_info.get("language"),
        "categories": ", ".join(volume_info.get("categories", [])),
        "isbn13": isbn13,
        "isbn10": isbn10,
        "price_amount": price_amount,
        "price_currency": price_currency
    }
    
    return details


def main():
    print("\nIniciando Fase 2: Enriquecimiento con Google Books API...")

    if not API_KEY:
        print("Error: GOOGLE_BOOKS_API_KEY no está configurada.")
        return

    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            goodreads_books = json.load(f)
    except (IOError, json.JSONDecodeError) as e:
        print(f"Error al leer '{INPUT_FILE}': {e}")
        return
        
    enriched_books = []
    
    for book in goodreads_books:
        print(f"Procesando: '{book.get('title', 'Título desconocido')}'")
        
        item = search_book_in_google_books(book)
        
        if item:
            details = extract_book_details(item)
            enriched_books.append(details)
            print("  -> Encontrado y enriquecido.")
        else:
            print("  -> No se encontró en Google Books.")
            
        time.sleep(1) 

    if not enriched_books:
        print("No se pudo enriquecer ningún libro.")
        return

    df = pd.DataFrame(enriched_books)
    
    try:
        df.to_csv(OUTPUT_FILE, index=False, sep=',', encoding='utf-8')
        print(f"\nEnriquecimiento completado. {len(df)} libros guardados en '{OUTPUT_FILE}'.")
    except IOError as e:
        print(f"Error al guardar el archivo CSV: {e}")

if __name__ == "__main__":
    main()