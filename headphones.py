import re
import csv
from email import policy
from email.parser import BytesParser
from bs4 import BeautifulSoup

MHTML_FILE = "amazon.mhtml"
OUTPUT_CSV = "amazon_headphones.csv"


def extract_html_from_mhtml(path):
    with open(path, "rb") as f:
        msg = BytesParser(policy=policy.default).parse(f)

    html_content = None

    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/html":
                try:
                    html_content = part.get_content()
                except:
                    payload = part.get_payload(decode=True)
                    charset = part.get_content_charset() or "utf-8"
                    html_content = payload.decode(charset, errors="replace")
                break
    else:
        if msg.get_content_type() == "text/html":
            try:
                html_content = msg.get_content()
            except:
                payload = msg.get_payload(decode=True)
                charset = msg.get_content_charset() or "utf-8"
                html_content = payload.decode(charset, errors="replace")

    if not html_content:
        raise ValueError("Could not find HTML content inside the MHTML file.")

    return html_content


def clean_price(card):
    price_container = card.select_one("span.a-price")
    if not price_container:
        return None

    whole = price_container.select_one("span.a-price-whole")
    fraction = price_container.select_one("span.a-price-fraction")

    if not whole or not fraction:
        return None

    whole_text = whole.get_text(strip=True).replace(",", "").replace(".", "")
    fraction_text = fraction.get_text(strip=True)

    price_str = f"{whole_text}.{fraction_text}"

    try:
        return float(price_str)
    except ValueError:
        return None


def clean_rating(card):
    rating_tag = card.select_one('i[data-cy="reviews-ratings-slot"] span.a-icon-alt')
    if not rating_tag:
        rating_tag = card.select_one("i.a-icon-star-mini span.a-icon-alt")
    if not rating_tag:
        rating_tag = card.select_one("span.a-icon-alt")

    if not rating_tag:
        return None

    text = rating_tag.get_text(" ", strip=True)
    match = re.search(r"(\d+(\.\d+)?)\s*out of 5 stars", text, re.I)
    if match:
        return float(match.group(1))

    alt_match = re.search(r"(\d+(\.\d+)?)", text)
    if alt_match:
        return float(alt_match.group(1))

    return None


def clean_review_count(card):
    review_link = card.select_one('a[aria-label*="rating"], a[aria-label*="ratings"]')
    text = None

    if review_link:
        text = review_link.get("aria-label", "")
    else:
        review_span = card.select_one("span.puis-normal-weight-text.s-underline-text")
        if review_span:
            text = review_span.get_text(" ", strip=True)

    if not text:
        return None

    match = re.search(r"([\d,]+)", text)
    if not match:
        return None

    return int(match.group(1).replace(",", ""))


def clean_title(card):
    title_tag = card.select_one("h2 span")
    if not title_tag:
        return None

    title = title_tag.get_text(" ", strip=True)
    return title if title else None


def clean_link(card):
    link_tag = card.select_one("a.a-link-normal.s-link-style")
    if not link_tag:
        link_tag = card.select_one("h2 a")
    if not link_tag:
        return None

    href = link_tag.get("href")
    if not href:
        return None

    if href.startswith("/"):
        return "https://www.amazon.com" + href
    return href


def parse_products_from_html(html):
    soup = BeautifulSoup(html, "html.parser")

    product_cards = soup.select('div[data-component-type="s-search-result"][data-asin]')
    results = []

    for card in product_cards:
        asin = card.get("data-asin", "").strip()
        if not asin:
            continue

        title = clean_title(card)
        rating = clean_rating(card)
        review_count = clean_review_count(card)
        price = clean_price(card)
        link = clean_link(card)

        if title and rating is not None and review_count is not None and price is not None:
            results.append({
                "asin": asin,
                "title": title,
                "price": price,
                "rating": rating,
                "review_count": review_count,
                "link": link
            })

    return results


def save_to_csv(rows, path):
    if not rows:
        print("No matching products found.")
        return

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["asin", "title", "price", "rating", "review_count", "link"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} products to {path}")


def main():
    html = extract_html_from_mhtml(MHTML_FILE)
    products = parse_products_from_html(html)

    for i, product in enumerate(products[:10], start=1):
        print(f"{i}. {product['title']}")
        print(f"   Price: {product['price']}")
        print(f"   Rating: {product['rating']}")
        print(f"   Reviews: {product['review_count']}")
        print(f"   ASIN: {product['asin']}")
        print()

    save_to_csv(products, OUTPUT_CSV)


if __name__ == "__main__":
    main()