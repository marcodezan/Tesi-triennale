"""Divide data.js in un file principale leggero e in file di dati caricati solo quando servono.

Uso (dalla cartella della dashboard, dopo build_dashboard.py):

    python tools/split_data.py

build_dashboard.py scrive tutto in data.js (circa 17 MB). La pagina però ne usa subito solo una parte: le serie
temporali del test (nell'esploratore e nei grafici delle singole configurazioni), la potenza dei fogli di
Generation data e le serie delle reti con lo stato aggiornato servono solo su alcune pagine. Questo script le sposta
in data/<gruppo>_<stagione>.js e al loro posto, in data.js, lascia un riferimento "@<gruppo>/<stagione>#<chiave>".
app.js carica ogni file la prima volta che una pagina ne ha bisogno.

Nessun valore cambia: prima di scrivere, lo script ricompone i dati dai file nuovi e controlla che siano identici,
carattere per carattere, al data.js di partenza. Se il controllo fallisce non tocca niente.
Rilanciato su un data.js già diviso non fa nulla. La pagina funziona anche con un data.js non diviso.
"""
import json
import os
import shutil
import sys

PREFIX = 'window.DASH = '
CHUNK_DIR = 'data'
# famiglie di configurazioni in data.js -> nome breve del gruppo di file
FAMILIES = {'abruzzo': 'abr', 'exogenous': 'exo', 'endo_gd': 'endo', 'exo_joined': 'exoJ', 'endo_joined': 'endoJ'}


def dumps(obj):
    # stesso formato di build_dashboard.py (verificato: rileggere e riscrivere data.js dà lo stesso testo)
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def read_dash(path):
    with open(path, encoding='utf-8') as f:
        text = f.read()
    if not text.startswith(PREFIX):
        sys.exit(f'{path}: non comincia con "{PREFIX}"')
    body = text[len(PREFIX):].rstrip()
    if body.endswith(';'):
        body = body[:-1]
    return text, body, json.loads(body)


def chunk_file(cid):
    return f'{CHUNK_DIR}/{cid.replace("/", "_")}.js'


def split(dash):
    """Toglie le parti pesanti da dash (modificandolo) e le restituisce raggruppate: {id del file: {chiave: valore}}."""
    chunks = {}

    def take(entry, cid, key):
        value = entry.get('series')
        if not isinstance(value, (dict, list)):
            return
        chunks.setdefault(cid, {})[key] = value
        entry['series'] = f'@{cid}#{key}'      # sostituito sul posto: l'ordine delle chiavi resta quello originale

    for fam, short in FAMILIES.items():
        for cf in (dash.get(fam) or {}).get('configs', []):
            for season, entry in cf['seasons'].items():
                take(entry, f'{short}/{season}', cf['id'])
    stato = dash.get('stato')
    if isinstance(stato, dict):
        for fk, fam in stato.items():
            for net in fam.get('nets', []):
                for mk, method in net['methods'].items():
                    for season, entry in method['seasons'].items():
                        take(entry, f'st-{fk}/{season}', f'{net["id"]}|{mk}')
    power = dash.get('gd_power')
    if isinstance(power, dict):
        for sheet, values in list(power.items()):
            cid = f'gdp/{sheet}'
            chunks[cid] = values
            power[sheet] = f'@{cid}'
    return chunks


def resolve(ref, chunks):
    cid, _, key = ref[1:].partition('#')
    return chunks[cid][key] if key else chunks[cid]


def merge(dash, chunks):
    """Operazione inversa di split, usata per il controllo."""
    for fam in FAMILIES:
        for cf in (dash.get(fam) or {}).get('configs', []):
            for entry in cf['seasons'].values():
                if isinstance(entry.get('series'), str):
                    entry['series'] = resolve(entry['series'], chunks)
    for fam in (dash.get('stato') or {}).values():
        for net in fam.get('nets', []):
            for method in net['methods'].values():
                for entry in method['seasons'].values():
                    if isinstance(entry.get('series'), str):
                        entry['series'] = resolve(entry['series'], chunks)
    power = dash.get('gd_power') or {}
    for sheet, value in power.items():
        if isinstance(value, str):
            power[sheet] = resolve(value, chunks)
    dash.pop('chunks', None)
    return dash


def chunk_js(cid, value):
    return f'(window.DASH_CHUNKS = window.DASH_CHUNKS || {{}})[{json.dumps(cid)}] = {dumps(value)};\n'


def read_chunk(path, cid):
    with open(path, encoding='utf-8') as f:
        text = f.read()
    head = f'(window.DASH_CHUNKS = window.DASH_CHUNKS || {{}})[{json.dumps(cid)}] = '
    if not text.startswith(head):
        raise ValueError(f'{path}: intestazione inattesa')
    return json.loads(text[len(head):].rstrip().rstrip(';'))


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(root)
    text, body, dash = read_dash('data.js')
    if 'chunks' in dash:
        print('data.js è già diviso: niente da fare.')
        return
    if dumps(dash) != body:
        sys.exit('data.js non è nel formato atteso (JSON compatto): non lo tocco.')

    chunks = split(dash)
    dash['chunks'] = {cid: chunk_file(cid) for cid in chunks}

    tmp_dir = CHUNK_DIR + '.tmp'
    shutil.rmtree(tmp_dir, ignore_errors=True)
    os.makedirs(tmp_dir)
    for cid, value in chunks.items():
        with open(os.path.join(tmp_dir, os.path.basename(chunk_file(cid))), 'w', encoding='utf-8', newline='\n') as f:
            f.write(chunk_js(cid, value))
    core = PREFIX + dumps(dash) + ';\n'

    # controllo: i dati ricomposti dai file appena scritti devono essere identici all'originale
    check = json.loads(core[len(PREFIX):].rstrip().rstrip(';'))
    back = {cid: read_chunk(os.path.join(tmp_dir, os.path.basename(chunk_file(cid))), cid) for cid in check['chunks']}
    if dumps(merge(check, back)) != body:
        shutil.rmtree(tmp_dir)
        sys.exit('Controllo fallito: i dati ricomposti non coincidono con data.js. Nessun file modificato.')

    shutil.rmtree(CHUNK_DIR, ignore_errors=True)
    os.replace(tmp_dir, CHUNK_DIR)
    with open('data.js.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write(core)
    os.replace('data.js.tmp', 'data.js')
    size = sum(os.path.getsize(os.path.join(CHUNK_DIR, n)) for n in os.listdir(CHUNK_DIR))
    print(f'data.js: {len(text.encode()) / 1e6:.1f} MB -> {len(core.encode()) / 1e6:.1f} MB; '
          f'{len(chunks)} file in {CHUNK_DIR}/ ({size / 1e6:.1f} MB). Controllo superato: dati identici.')


if __name__ == '__main__':
    main()
