Proyecto: Scraper histórico de anexos SRI

Requisitos:

- Python 3.8+
- Instalar dependencias:

  """Annexes & Guides Scraper — SRI

  This repository provides a scraper that extracts annexes, guides and
  downloadable resources from the SRI page:
  https://www.sri.gob.ec/formularios-e-instructivos1. The tool is implemented in
  Python using Playwright. Extracted items are normalized and persisted to a
  SQLite database; changes (adds/updates/deletes) are recorded for history.

  Prerequisites
  - Python 3.8 or newer
  - Playwright and its browser dependencies
  - Python dependencies listed in `requirements.txt`

  Quick setup
  1. Create and activate a virtual environment (recommended):

  ```bash
  python -m venv .venv
  # Windows
  .venv\Scripts\activate
  # macOS / Linux
  source .venv/bin/activate
  ```

  2. Install Python dependencies:

  ```bash
  pip install -r requirements.txt
  ```

  3. Install Playwright browsers (one-time step):

  ```bash
  python -m playwright install
  ```

  Usage
  - Run the scraper against the live SRI page (default):

  ```bash
  py main.py
  ```

  - Use a local HTML file as source (useful for tests or debugging):

  ```bash
  py main.py --file "Anexos y guías - intersri - Servicio de Rentas Internas.html"
  ```

  - Specify a custom SQLite database path (default: `data.db`):

  ```bash
  py main.py --db mydata.db
  ```

  Output and persistence
  - The scraper prints a JSON structure to stdout with the hierarchy: assets → sections → subsections.
  - Dates are normalized to Python `date` objects and serialized as ISO strings (YYYY-MM-DD).
  - Results are persisted to a SQLite database and changes are logged in the `changes` table.

  Project layout
  - `main.py` — CLI entrypoint; parses arguments, calls the scraper and persists results.
  - `src/playwright_scraper.py` — Reusable scraping and parsing functions.
  - `src/storage.py` — Database initialization (`init_db`) and persistence/change-detection (`save_assets`).
  - `requirements.txt` — Project dependencies.

  Notes and recommendations
  - To debug with a visible browser, change `headless=True` to `False` in
    `src/playwright_scraper.py` when launching the browser.
  - Change detection relies on a content hash. If the same subsection produces
    many `[updated]` records in a single run, consider strengthening the unique
    key for subsections (for example: `asset_id + section_name + link_url + title`).
  - To run the scraper on a schedule, use the system scheduler (Task Scheduler,
    cron) or a CI/CD job.

  Extending the project
  - Export to JSON file, webhook notifications or automated tests can be added
    on request.

  Support

  For help or feature requests, please open an issue or contact the maintainer.
  """
