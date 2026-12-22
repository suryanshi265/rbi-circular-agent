"""Fetch an RBI circular (web page or PDF) and return clean text."""
import io
import re
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

# RBI's site rejects unknown clients, so requests identify as a normal desktop browser.
# If a page is still blocked, download the circular PDF and pass the file path instead.
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/131.0 Safari/537.36", "Accept-Language": "en-IN,en;q=0.9"}


def clean(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def text_from_pdf_bytes(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return clean("\n".join(page.extract_text() or "" for page in reader.pages))


def text_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()
    # RBI notification pages keep the circular inside a table with class "tablebg"
    main = soup.find("table", class_="tablebg") or soup.find("div", id="example-min") or soup.body or soup
    return clean(main.get_text("\n"))


def load(source: str) -> str:
    """source: a URL (HTML or PDF) or a local .pdf / .txt path."""
    if source.startswith("http"):
        r = requests.get(source, headers=HEADERS, timeout=30)
        if r.status_code in (403, 418):
            raise RuntimeError("RBI blocked the request. Download the circular PDF and pass its file path instead.")
        r.raise_for_status()
        if source.lower().endswith(".pdf") or "pdf" in r.headers.get("Content-Type", ""):
            return text_from_pdf_bytes(r.content)
        return text_from_html(r.text)
    if source.lower().endswith(".pdf"):
        with open(source, "rb") as f:
            return text_from_pdf_bytes(f.read())
    with open(source, encoding="utf-8") as f:
        return clean(f.read())
