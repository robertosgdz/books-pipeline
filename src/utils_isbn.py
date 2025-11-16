# src/utils_isbn.py

def is_valid_isbn13(isbn: str) -> bool:
    """
    Valida un número ISBN-13 usando el algoritmo de checksum.
    """
    if not isinstance(isbn, str) or len(isbn) != 13 or not isbn.isdigit():
        return False
    
    # Algoritmo de checksum para ISBN-13
    total = sum(int(digit) * (1 if i % 2 == 0 else 3) for i, digit in enumerate(isbn[:-1]))
    checksum = (10 - (total % 10)) % 10
    
    return checksum == int(isbn[-1])

def is_valid_isbn10(isbn: str) -> bool:
    """
    Valida un número ISBN-10 usando el algoritmo de checksum.
    """
    if not isinstance(isbn, str) or len(isbn) != 10:
        return False
    
    if not isbn[:-1].isdigit():
        return False

    # Algoritmo de checksum para ISBN-10
    total = sum(int(digit) * (i + 1) for i, digit in enumerate(isbn[:-1]))
    
    last_char = isbn[-1]
    if last_char.upper() == 'X':
        total += 10 * 10
    elif last_char.isdigit():
        total += int(last_char) * 10
    else:
        return False
        
    return total % 11 == 0