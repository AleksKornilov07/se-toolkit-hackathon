import httpx
from bs4 import BeautifulSoup
from decimal import Decimal, InvalidOperation
from typing import Optional
import re


async def fetch_price(url: str, store: str) -> Optional[Decimal]:
    """Fetch price from store URL"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, timeout=30)
            response.raise_for_status()

            if store == "amazon":
                return parse_amazon_price(response.text)
            elif store == "bestbuy":
                return parse_bestbuy_price(response.text)
            else:
                return parse_generic_price(response.text)
    except Exception as e:
        print(f"Error fetching price: {e}")
        return None


def parse_amazon_price(html: str) -> Optional[Decimal]:
    soup = BeautifulSoup(html, "html.parser")
    for container in soup.select('.a-price'):
        accessible = container.select_one('.a-offscreen')
        if accessible:
            price = _amount(accessible.get_text(' ', strip=True))
            if price is not None:
                return price
        whole = container.select_one('.a-price-whole')
        fraction = container.select_one('.a-price-fraction')
        if whole and fraction:
            return _amount(whole.get_text(strip=True).rstrip('.,') + '.' + fraction.get_text(strip=True))
    price_elem = soup.select_one('.a-price-whole')
    if price_elem:
        return _amount(price_elem.get_text(strip=True))
    return None


def parse_bestbuy_price(html: str) -> Optional[Decimal]:
    soup = BeautifulSoup(html, "html.parser")
    price_elem = soup.find("span", class_="priceView-hero-price")
    if price_elem:
        return _amount(price_elem.get_text(' ', strip=True))
    return None


def parse_generic_price(html: str) -> Optional[Decimal]:
    """Generic price finder using common patterns"""
    soup = BeautifulSoup(html, "html.parser")

    price_patterns = [
        {"class": "price"},
        {"class": "product-price"},
        {"itemprop": "price"},
        {"data-price": True},
    ]

    for pattern in price_patterns:
        for elem in soup.find_all(**pattern):
            text = elem.get('content') or elem.get('data-price') or elem.get_text(' ', strip=True)
            price = _amount(text)
            if price is not None:
                return price

    return None


def _amount(text: str) -> Optional[Decimal]:
    """Parse one positive amount; ranges, discounts and unrelated text are not prices.

    One/two trailing digits denote cents; groups of three denote thousands.
    Currency symbols are accepted here, but currency storage remains unchanged.
    """
    text = text.strip().replace('\u00a0', ' ').replace('\u202f', ' ')
    text = re.sub(r'^[$£€₽]\s*|\s*[$£€₽]$', '', text).strip()
    if not re.fullmatch(r'\d[\d .,]*\d|\d', text):
        return None
    punctuation = [char for char in text if char in '.,']
    decimal = None
    if punctuation:
        last = punctuation[-1]
        tail = text.rsplit(last, 1)[1]
        if len(tail) in (1, 2):
            decimal = last
        elif len(tail) != 3:
            return None
    whole, fraction = (text.rsplit(decimal, 1) if decimal else (text, None))
    groups = re.split(r'[ .,]', whole)
    if len(groups) > 1 and (not 1 <= len(groups[0]) <= 3 or any(len(g) != 3 for g in groups[1:])):
        return None
    normalized = ''.join(groups) + ('.' + fraction if fraction else '')
    try:
        amount = Decimal(normalized)
    except InvalidOperation:
        return None
    return amount if amount.is_finite() and amount > 0 else None
