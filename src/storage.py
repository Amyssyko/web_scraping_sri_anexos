import sqlite3
from typing import List, Dict, Any, Optional
from datetime import datetime ,date
import hashlib


def _hash_subsection(desc: Optional[str], link: Optional[Dict[str, str]], fecha: Optional[date]) -> str:
    s = (desc or '') + '||' + (link.get('url') if link else '') + '||' + (fecha.isoformat() if fecha else '')
    return hashlib.sha256(s.encode('utf-8')).hexdigest()



def init_db(db_path: str = 'data.db'):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS assets (
        id INTEGER PRIMARY KEY,
        asset_id TEXT UNIQUE,
        title TEXT,
        type TEXT,
        scraped_at TEXT
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS sections (
        id INTEGER PRIMARY KEY,
        asset_id INTEGER,
        name TEXT,
        UNIQUE(asset_id, name),
        FOREIGN KEY(asset_id) REFERENCES assets(id) ON DELETE CASCADE
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS subsections (
        id INTEGER PRIMARY KEY,
        section_id INTEGER,
        title TEXT,
        description TEXT,
        fecha_actualizacion TEXT,
        link_url TEXT,
        link_title TEXT,
        link_text TEXT,
        content_hash TEXT,
        UNIQUE(section_id, title),
        FOREIGN KEY(section_id) REFERENCES sections(id) ON DELETE CASCADE
    )
    ''')

    cur.execute('''
    CREATE TABLE IF NOT EXISTS changes (
        id INTEGER PRIMARY KEY,
        ts TEXT,
        asset_id TEXT,
        entity TEXT,
        change_type TEXT,
        details TEXT
    )
    ''')

    conn.commit()
    return conn


def save_assets(conn: sqlite3.Connection, assets: List[Dict[str, Any]]):
    cur = conn.cursor()
    changes = []
    now = datetime.now().isoformat()

    # cargar activos existentes en DB por asset_id
    cur.execute('SELECT id, asset_id FROM assets')
    db_assets = {row[1]: row[0] for row in cur.fetchall()}

    # marcar presentes para detectar eliminaciones
    seen_sections = set()
    seen_subsections = set()

    for a in assets:
        aid = a.get('id')
        title = a.get('title')
        atype = a.get('type')

        if aid in db_assets:
            asset_db_id = db_assets[aid]
            cur.execute('UPDATE assets SET title=?, type=?, scraped_at=? WHERE id=?', (title, atype, now, asset_db_id))
        else:
            cur.execute('INSERT INTO assets(asset_id, title, type, scraped_at) VALUES (?, ?, ?, ?)', (aid, title, atype, now))
            asset_db_id = cur.lastrowid
            db_assets[aid] = asset_db_id
            changes.append({'ts': now, 'asset_id': aid, 'entity': 'asset', 'change_type': 'added', 'details': f'Asset {aid} added'})

        # process sections
        for sec in a.get('sections', []):
            name = sec.get('name')
            # find or create section
            cur.execute('SELECT id FROM sections WHERE asset_id=? AND name=?', (asset_db_id, name))
            row = cur.fetchone()
            if row:
                section_id = row[0]
            else:
                cur.execute('INSERT INTO sections(asset_id, name) VALUES(?, ?)', (asset_db_id, name))
                section_id = cur.lastrowid
                changes.append({'ts': now, 'asset_id': aid, 'entity': 'section', 'change_type': 'added', 'details': f'Section "{name}" added to asset {aid}'})

            seen_sections.add(section_id)

            # process subsections
            for sub in sec.get('subsections', []):
                title = sub.get('title')
                desc = sub.get('description')
                fecha = sub.get('fecha_actualizacion')
                # fecha puede venir como ISO string
                if isinstance(fecha, str):
                    fecha_iso = fecha
                elif isinstance(fecha, (date, datetime)):
                    fecha_iso = fecha.isoformat()
                else:
                    fecha_iso = None
                print ('fecha_iso:', fecha_iso)
                link = sub.get('link') or {}
                content_hash = _hash_subsection(desc or '', link or {}, date.fromisoformat(fecha_iso) if fecha_iso else None)

                cur.execute('SELECT id, content_hash FROM subsections WHERE section_id=? AND title=?', (section_id, title))
                row = cur.fetchone()
                if row:
                    sub_id, old_hash = row
                    seen_subsections.add(sub_id)
                    if old_hash != content_hash:
                        cur.execute('''UPDATE subsections SET description=?, fecha_actualizacion=?, link_url=?, link_title=?, link_text=?, content_hash=? WHERE id=?''',
                                    (desc, fecha_iso, link.get('url'), link.get('title'), link.get('text'), content_hash, sub_id))
                        changes.append({'ts': now, 'asset_id': aid, 'entity': 'subsection', 'change_type': 'updated', 'details': f'Subsection "{title}" updated in section "{name}" of asset {aid}'})
                else:
                    cur.execute('''INSERT INTO subsections(section_id, title, description, fecha_actualizacion, link_url, link_title, link_text, content_hash)
                                   VALUES(?,?,?,?,?,?,?,?)''',
                                (section_id, title, desc, fecha_iso, link.get('url'), link.get('title'), link.get('text'), content_hash))
                    sub_id = cur.lastrowid
                    seen_subsections.add(sub_id)
                    changes.append({'ts': now, 'asset_id': aid, 'entity': 'subsection', 'change_type': 'added', 'details': f'Subsection "{title}" added in section "{name}" of asset {aid}'})

    # detect deletions: subsections and sections in DB not seen in this run
    cur.execute('SELECT id, section_id, title FROM subsections')
    for row in cur.fetchall():
        sid = row[0]
        section_fk = row[1]
        title = row[2]
        if sid not in seen_subsections:
            changes.append({'ts': now, 'asset_id': None, 'entity': 'subsection', 'change_type': 'deleted', 'details': f'Subsection "{title}" (id {sid}) deleted/absent in latest scrape'})

    cur.execute('SELECT id, asset_id, name FROM sections')
    for row in cur.fetchall():
        secid = row[0]
        asset_fk = row[1]
        name = row[2]
        if secid not in seen_sections:
            changes.append({'ts': now, 'asset_id': None, 'entity': 'section', 'change_type': 'deleted', 'details': f'Section "{name}" (id {secid}) deleted/absent in latest scrape'})

    # persist changes log
    for c in changes:
        cur.execute('INSERT INTO changes(ts, asset_id, entity, change_type, details) VALUES(?,?,?,?,?)', (c['ts'], c.get('asset_id'), c['entity'], c['change_type'], c['details']))

    conn.commit()
    return changes
