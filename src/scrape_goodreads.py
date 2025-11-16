# src/scrape_goodreads.py

import requests
from bs4 import BeautifulSoup
import json
import time
import re
from pathlib import Path
import argparse
import random

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium_stealth import stealth

# --- CONSTANTES ---
SEARCH_URL = "https://www.goodreads.com/search"
BASE_URL = "https://www.goodreads.com"
SEARCH_QUERY = "data science"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/5.0 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/5.0"
HEADERS = {"User-Agent": USER_AGENT}
TARGET_BOOKS_COUNT = 15

OUTPUT_DIR = Path("landing")
OUTPUT_FILE = OUTPUT_DIR / "goodreads_books.json"


def parse_book_element_fast(book_tr):
    title_element = book_tr.find('a', class_='bookTitle')
    if not title_element: return None
    
    rating_text_element = book_tr.find('span', class_='minirating')
    rating, ratings_count = None, None
    if rating_text_element:
        parts = rating_text_element.text.strip().split('—')
        try:
            rating = float(re.search(r'(\d+\.\d+)', parts[0]).group(1))
            if len(parts) > 1:
                ratings_count = int(re.search(r'([\d,]+)', parts[1]).group(1).replace(',', ''))
        except (AttributeError, ValueError, IndexError): pass

    return {
        "title": title_element.text.strip(),
        "book_url": f"{BASE_URL}{title_element.get('href', '')}",
        "author": book_tr.find('a', class_='authorName').text.strip() if book_tr.find('a', class_='authorName') else None,
        "rating": rating,
        "ratings_count": ratings_count,
        "isbn13": None,
        "isbn10": None
    }

def scrape_fast():
    print("Ejecutando estrategia 'fast' (requests)...")
    session = requests.Session()
    session.headers.update(HEADERS)
    response = session.get(SEARCH_URL, params={'q': SEARCH_QUERY})
    response.raise_for_status()
    
    soup = BeautifulSoup(response.text, 'lxml')
    book_table = soup.find('table', class_='tableList')
    if not book_table: return []

    book_list = []
    for row in book_table.find_all('tr'):
        if len(book_list) >= TARGET_BOOKS_COUNT:
            break 
        book_data = parse_book_element_fast(row)
        if book_data:
            book_list.append(book_data)
            print(f"  -> Extraído: {book_data['title']}")
    return book_list


def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    stealth(driver, languages=["en-US", "en"], vendor="Google Inc.", platform="Win32",
            webgl_vendor="Intel Inc.", renderer="Intel Iris OpenGL Engine", fix_hairline=True)
            
    return driver

def scrape_full():
    print("Ejecutando estrategia 'full' (Selenium - modo aislado)...")
    
    session = requests.Session()
    session.headers.update(HEADERS)
    response = session.get(SEARCH_URL, params={'q': SEARCH_QUERY})
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'lxml')
    book_table = soup.find('table', class_='tableList')
    if not book_table: return []
    
    books_to_process = []
    for row in book_table.find_all('tr'):
        if len(books_to_process) >= TARGET_BOOKS_COUNT:
            break
        basic_info = parse_book_element_fast(row)
        if basic_info:
            books_to_process.append(basic_info)

    if not books_to_process:
        print("No se encontraron libros para visitar.")
        return []

    final_book_list = []
    
    for book_info in books_to_process:
        driver = None
        isbn13, isbn10 = None, None # Resetear ISBNs para cada libro
        try:
            print(f"  -> Visitando (full): {book_info['title']}")
            driver = setup_driver()
            wait = WebDriverWait(driver, 10)
            driver.get(book_info['book_url'])

            try:
                time.sleep(2)
                cookie_button = driver.find_element(By.ID, "onetrust-accept-btn-handler")
                if cookie_button:
                    cookie_button.click()
                    print("    -> Ventana de cookies aceptada.")
                    time.sleep(1)
            except Exception:
                pass

            details_button = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[aria-label="Book details and editions"]'))
            )
            driver.execute_script("arguments[0].click();", details_button)
            
            isbn_container = wait.until(
                EC.presence_of_element_located((By.XPATH, "//dt[text()='ISBN']/following-sibling::dd"))
            )
            isbn_text = isbn_container.text
            
            isbn13_match = re.search(r'(\d{13})', isbn_text)
            if isbn13_match: isbn13 = isbn13_match.group(1)
            
            isbn10_match = re.search(r'\(ISBN10: (\w{10})\)', isbn_text)
            if isbn10_match: isbn10 = isbn10_match.group(1)
                
            if isbn13:
                print(f"    -> ISBN encontrado: {isbn13}")
            else:
                 print("    -> Sección ISBN encontrada, pero sin ISBN-13.")

        except Exception as e:
            print(f"    -> No se pudo extraer el ISBN. Error: {type(e).__name__}")
        
        finally:
            if driver:
                driver.quit()
        
        # **CAMBIO CLAVE: AÑADIR SIEMPRE EL LIBRO A LA LISTA FINAL**
        # Actualizamos el diccionario original con los ISBNs (o None si falló)
        book_info['isbn13'] = isbn13
        book_info['isbn10'] = isbn10
        final_book_list.append(book_info)
        
        time.sleep(random.uniform(1.0, 3.0))

    return final_book_list


def main():
    parser = argparse.ArgumentParser(description="Scraper de Goodreads para el pipeline de libros.")
    parser.add_argument(
        '--strategy', 
        type=str, 
        default='fast', 
        choices=['fast', 'full'],
        help="Estrategia de scraping: 'fast' (rápida, sin ISBN) o 'full' (lenta, con ISBN)."
    )
    args = parser.parse_args()

    print(f"Iniciando Fase 1 con estrategia: '{args.strategy}'...")
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    if args.strategy == 'fast':
        book_list = scrape_fast()
    else:
        book_list = scrape_full()

    if not book_list:
        print("No se extrajo ningún libro.")
        return
        
    try:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(book_list, f, ensure_ascii=False, indent=4)
        print(f"\nScraping completado. {len(book_list)} libros guardados en '{OUTPUT_FILE}'.")
    except IOError as e:
        print(f"Error al guardar el archivo JSON: {e}")

if __name__ == "__main__":
    main()