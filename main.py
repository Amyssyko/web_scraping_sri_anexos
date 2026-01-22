from pathlib import Path
import argparse
import json
import datetime
from src import playwright_scraper as scraper
from src import storage


def _default(o):
    if isinstance(o, datetime.date):
        return o.isoformat()
    raise TypeError(f'Type not serializable: {type(o)}')


def main():
    parser = argparse.ArgumentParser(description='Runner para scraper SRI')
    parser.add_argument('--file', '-f', help='Ruta al archivo HTML local (opcional)')
    parser.add_argument('--url', '-u', help='URL a scrapear (si no se especifica, usa la del SRI)', default='https://www.sri.gob.ec/formularios-e-instructivos1')
    parser.add_argument('--db', help='Ruta a la base de datos sqlite', default='data.db')
    args = parser.parse_args()

    # elegir fuente
    if args.file:
        path = Path(args.file)
        if not path.exists():
            print(f'Archivo no encontrado: {path}')
            return
        data = scraper.scrape(path)
    else:
        data = scraper.scrape(args.url)

    print(json.dumps(data, ensure_ascii=False, indent=2, default=_default))

    # persistir en sqlite y mostrar cambios
    conn = storage.init_db(args.db)
    assets = data.get('assets') or []
    changes = storage.save_assets(conn, assets)
    if changes:
        print('\nCambios detectados y registrados en DB:')
        for c in changes:
            print(f"- [{c['change_type']}] {c['entity']}: {c['details']}")
    else:
        print('\nNo se detectaron cambios en esta ejecución.')

    conn.close()


if __name__ == '__main__':
    main()
