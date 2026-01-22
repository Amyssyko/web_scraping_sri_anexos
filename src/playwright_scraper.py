from pathlib import Path
import re
import datetime
from playwright.sync_api import sync_playwright


def parse_spanish_date_to_dateobj(text: str):
    """Intentar parsear una fecha en español y devolver datetime.date o None.

    Soporta formatos como:
      - '31 de julio de 2023'
      - '07 de septiembre de 2016'
      - 'febrero de 2022' (se asume día 1)
      - '2022' (se asume 1 de enero)
    """
    if not text:
        return None
    s = ' '.join(text.split()).lower()

    # map de meses en español a número
    meses = {
        'enero': 1,
        'febrero': 2,
        'marzo': 3,
        'abril': 4,
        'mayo': 5,
        'junio': 6,
        'julio': 7,
        'agosto': 8,
        'septiembre': 9,
        'setiembre': 9,
        'octubre': 10,
        'noviembre': 11,
        'diciembre': 12,
    }

    # buscar patrones con día
    m = re.search(r"(\d{1,2})\s+de\s+([a-záéíóúñ]+)\s+de\s+(\d{4})", s)
    if m:
        day = int(m.group(1))
        month_name = m.group(2)
        year = int(m.group(3))
        month = meses.get(month_name)
        if month:
            try:
                return datetime.date(year, month, day)
            except Exception:
                return None

    # buscar patrones sin día, solo mes y año
    m2 = re.search(r"([a-záéíóúñ]+)\s+de\s+(\d{4})", s)
    if m2:
        month_name = m2.group(1)
        year = int(m2.group(2))
        month = meses.get(month_name)
        if month:
            try:
                return datetime.date(year, month, 1)
            except Exception:
                return None

    # buscar solo año
    m3 = re.search(r"(\d{4})", s)
    if m3:
        year = int(m3.group(1))
        try:
            return datetime.date(year, 1, 1)
        except Exception:
            return None

    return None


def extract_date(text: str):
    """Extrae el texto que acompaña a 'fecha actualización' o 'fecha publicación' y devuelve datetime.date o None."""
    if not text:
        return None
    text = ' '.join(text.split())
    # Aceptar variantes como:
    #   (fecha de publicación: 03 de febrero de 2021)
    #   fecha publicación: 03 de febrero de 2021
    #   fecha de actualización 03 de febrero de 2021
    # Usamos una 'de' opcional entre 'fecha' y 'publicación/actualización'.
    m = re.search(r"fecha(?:\s+de)?\s*(?:actualizaci[oó]n|publicaci[oó]n)\s*[:\-]?\s*([^\)]+)", text, re.IGNORECASE)
    if m:
        candidate = m.group(1).strip()
        return parse_spanish_date_to_dateobj(candidate)
    # fallback: buscar la frase dentro de paréntesis que contenga 'fecha' y una fecha reconocible
    m2 = re.search(r"\(([^\)]+fecha[^\)]*)\)", text, re.IGNORECASE)
    if m2:
        inside = m2.group(1)
        # intentar extraer la porción de fecha dentro
        m3 = re.search(r"(\d{1,2}\s+de\s+[a-záéíóúñ]+\s+de\s+\d{4})", inside, re.IGNORECASE)
        if m3:
            return parse_spanish_date_to_dateobj(m3.group(1))
    return None


def scrape(source):
    """source: puede ser Path a archivo local o URL str"""
    if isinstance(source, (str,)) and source.startswith('http'):
        file_url = source
    else:
        path = Path(source)
        file_url = path.resolve().as_uri()

    assets = []

    def process_article(article):
        aid = article.get_attribute('data-analytics-asset-id') or ''
        atitle = article.get_attribute('data-analytics-asset-title') or ''
        atype = article.get_attribute('data-analytics-asset-type') or ''

        asset = {'id': aid, 'title': atitle, 'type': atype, 'sections': []}

        section_headers = article.query_selector_all('div.ul-download > h3')
        for sh in section_headers:
            strong = sh.query_selector('strong')
            section_name = strong.inner_text().strip() if strong else sh.inner_text().strip()

            sib = sh.evaluate_handle('node => node.nextElementSibling')
            if not sib:
                continue
            sib_ele = sib.as_element()
            if not sib_ele:
                continue

            subsections = []
            sub_headers = sib_ele.query_selector_all('h3')
            for sub_h in sub_headers:
                title_el = sub_h.query_selector('strong')
                sub_title = title_el.inner_text().strip() if title_el else sub_h.inner_text().strip()
                panel_handle = sub_h.evaluate_handle('node => node.nextElementSibling')
                if not panel_handle:
                    continue
                panel = panel_handle.as_element()
                if not panel:
                    continue

                ps = panel.query_selector_all('p')
                if not ps:
                    txt = panel.inner_text().strip()
                    txt = ' '.join(txt.split())
                    fecha = extract_date(txt)
                    subsections.append({'title': sub_title, 'description': txt, 'fecha_actualizacion': fecha, 'link': None})
                else:
                    for p in ps:
                        a = p.query_selector('a')
                        link = None
                        if a:
                            link = {
                                'url': a.get_attribute('href') or '',
                                'title': a.get_attribute('title') or '',
                                'text': a.inner_text().strip()
                            }
                        full_text = p.inner_text().strip()
                        full_text = ' '.join(full_text.split())
                        if link and full_text.endswith(link['text']):
                            desc = full_text[: -len(link['text'])].strip()
                        else:
                            desc = full_text
                        fecha = extract_date(full_text)
                        subsections.append({'title': sub_title, 'description': desc, 'fecha_actualizacion': fecha, 'link': link})

            asset['sections'].append({'name': section_name, 'subsections': subsections})

        return asset

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(file_url)
        # esperar a que los artículos estén presentes (la página puede cargar contenido dinámico)
        try:
            page.wait_for_selector('div.journal-content-article[data-analytics-asset-id]', timeout=15000)
        except Exception:
            # fallback al estado DOMContentLoaded si el selector no aparece a tiempo
            page.wait_for_load_state('domcontentloaded')

        articles = page.query_selector_all('div.journal-content-article[data-analytics-asset-id]')
        for art in articles:
            assets.append(process_article(art))

        browser.close()

    return {'assets': assets}
