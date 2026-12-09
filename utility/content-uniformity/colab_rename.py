# Vaultscapes Drive renamer, to be run in Google Colab.
#
# Renames and moves Drive files by FILE ID, following the Proposed Folder Path /
# Proposed Name columns that propose.py adds to a semester CSV. Drive keeps a file's
# ID through renames and moves, so every link on GitBook keeps working.
#
# How to use
#   1. Open https://colab.research.google.com, create a notebook, paste this whole
#      file into one cell.
#   2. Set CSV_PATH and SEMESTER_FOLDER_ID below. The ID is the last part of the
#      semester folder's URL (drive.google.com/drive/folders/<ID>), e.g. the Y1S1 folder.
#   3. Run with DRY_RUN = True. Read the printed plan and the log CSV.
#   4. Set DRY_RUN = False and run again. An undo CSV is written next to the log;
#      run with UNDO_CSV set to it to reverse the batch.
#
# Order of work: (a) rename folders whose files all move to one new folder name
# (e.g. XASSIGNMENTS-Y1S1 -> ASSIGNMENTS-Y1S1), (b) create any new folders
# (e.g. PYQ-Y1S1/ENDSEM-PYQ-Y1S1), (c) move each file whose folder changed,
# (d) rename each file, keeping its own extension. Nothing is ever deleted;
# folders left empty are listed at the end. Undo restores file names and
# locations; folder renames from step (a) are not reverted.

CSV_PATH = '/content/drive/MyDrive/Y1S1-BTECH-CSE+IT-DATASTORE.csv'
SEMESTER_FOLDER_ID = 'PASTE-THE-YxSy-FOLDER-ID'
DRY_RUN = True
UNDO_CSV = ''          # set to an undo CSV path to reverse an earlier run

import csv, datetime, os, re, time

from google.colab import auth, drive
auth.authenticate_user()
drive.mount('/content/drive')

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

svc = build('drive', 'v3')
FOLDER = 'application/vnd.google-apps.folder'
KW = dict(supportsAllDrives=True)


def call(req, tries=5):
    for n in range(tries):
        try:
            return req.execute()
        except HttpError as e:
            if e.resp.status in (403, 429, 500, 503) and n < tries - 1:
                time.sleep(2 ** n)
                continue
            raise


def file_id(row):
    for col in ('Downloadable Link', 'Original Link'):
        m = re.search(r'(?:id=|/d/)([\w-]{20,})', row.get(col, ''))
        if m:
            return m.group(1)
    return None


def meta(fid):
    return call(svc.files().get(fileId=fid, fields='id,name,mimeType,parents', **KW))


def children_folders(parent):
    q = f"'{parent}' in parents and mimeType='{FOLDER}' and trashed=false"
    out, tok = {}, None
    while True:
        r = call(svc.files().list(q=q, fields='nextPageToken,files(id,name)', pageToken=tok,
                                  includeItemsFromAllDrives=True, **KW))
        for f in r['files']:
            out.setdefault(f['name'], f['id'])
        tok = r.get('nextPageToken')
        if not tok:
            return out


_cache = {}


def folder_at(path, create):
    """ID of SEMESTER_FOLDER_ID/<path>; create missing parts if create."""
    cur = SEMESTER_FOLDER_ID
    if not path:
        return cur
    if path.startswith('../'):                       # another semester: ../Y2S3/NOTES-Y2S3
        cur = meta(SEMESTER_FOLDER_ID)['parents'][0]
        path = path[3:]
    walked = ''
    for part in path.split('/'):
        walked = f'{walked}/{part}' if walked else part
        if walked in _cache:
            cur = _cache[walked]
            continue
        kids = children_folders(cur)
        if part in kids:
            cur = kids[part]
        elif create and not DRY_RUN:
            cur = call(svc.files().create(body={'name': part, 'mimeType': FOLDER, 'parents': [cur]},
                                          fields='id', **KW))['id']
            print('  created folder', walked)
        elif create:
            print('  would create folder', walked)
            cur = f'<new:{walked}>'
        else:
            return None
        _cache[walked] = cur
    return cur


def ext_of(name, mime):
    if mime.startswith('application/vnd.google-apps'):
        return ''
    base, ext = os.path.splitext(name)
    while base.lower().endswith(ext.lower()) and ext:   # "x.pdf.pdf" -> ".pdf"
        base = base[:-len(ext)]
    return ext


stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
logdir = os.path.dirname(CSV_PATH) or '.'
log_rows, undo_rows = [], []

if UNDO_CSV:
    plan = list(csv.DictReader(open(UNDO_CSV, encoding='utf-8')))
    print(f'Undo: {len(plan)} files')
    for r in plan:
        m = meta(r['File ID'])
        body = {'name': r['Old Name']}
        req = svc.files().update(fileId=r['File ID'], body=body, fields='id', **KW,
                                 **({'addParents': r['Old Parent'], 'removeParents': ','.join(m['parents'])}
                                    if r['Old Parent'] not in m['parents'] else {}))
        print(('would restore ' if DRY_RUN else 'restored ') + r['Old Name'])
        if not DRY_RUN:
            call(req)
    raise SystemExit

rows = [r for r in csv.DictReader(open(CSV_PATH, encoding='utf-8')) if r.get('Proposed Name')]
print(f'{len(rows)} rows with a proposed name; DRY_RUN={DRY_RUN}')

# (a) folder renames: an old folder whose files all go to one new path of the same depth
groups = {}
for r in rows:
    if r.get('Action', 'rename') == 'keep':
        continue
    groups.setdefault(r['Folder Path'], set()).add(r['Proposed Folder Path'])
renames = {}
for old, news in sorted(groups.items(), key=lambda kv: kv[0].count('/')):
    if not old or len(news) != 1 or next(iter(news)).startswith('../'):
        continue
    new = next(iter(news))
    if new == old or new.count('/') != old.count('/'):
        continue
    renames[old] = new
for old, new in renames.items():
    # apply parent renames already done in this pass
    cur_old = old
    for o, n in renames.items():
        if o != old and old.startswith(o + '/'):
            cur_old = n + old[len(o):]
    if cur_old.rsplit('/', 1)[-1] == new.rsplit('/', 1)[-1]:
        continue
    fid = folder_at(cur_old if not DRY_RUN else old, create=False)
    if not fid:
        print('  folder not found, files will be moved instead:', old)
        continue
    print(f'folder: {old}  ->  {new.rsplit("/", 1)[-1]}')
    if not DRY_RUN:
        call(svc.files().update(fileId=fid, body={'name': new.rsplit('/', 1)[-1]}, fields='id', **KW))
        _cache.clear()

# (b-d) files
moved_from = set()
for r in rows:
    fid = file_id(r)
    if not fid or r.get('Action', 'rename') == 'keep':
        continue
    m = meta(fid)
    new_name = r['Proposed Name'] + ext_of(m['name'], m['mimeType'])
    target = folder_at(r['Proposed Folder Path'], create=True)
    parents = m.get('parents', [])
    move = target not in parents
    if new_name == m['name'] and not move:
        continue
    log_rows.append({'File ID': fid, 'Old Name': m['name'], 'New Name': new_name,
                     'Old Folder': r['Folder Path'], 'New Folder': r['Proposed Folder Path'],
                     'Moved': 'yes' if move else 'no'})
    undo_rows.append({'File ID': fid, 'Old Name': m['name'], 'Old Parent': parents[0] if parents else ''})
    print(f"{'move+rename' if move else 'rename':11} {m['name']}  ->  {r['Proposed Folder Path']}/{new_name}")
    if DRY_RUN:
        continue
    kw = {'addParents': target, 'removeParents': ','.join(parents)} if move else {}
    call(svc.files().update(fileId=fid, body={'name': new_name}, fields='id', **KW, **kw))
    if move:
        moved_from.update(parents)


def write(name, data):
    if not data:
        return
    p = os.path.join(logdir, f'{name}-{stamp}.csv')
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    print('wrote', p)


write('rename-log' + ('-DRYRUN' if DRY_RUN else ''), log_rows)
if not DRY_RUN:
    write('rename-undo', undo_rows)
    for pid in moved_from:
        left = call(svc.files().list(q=f"'{pid}' in parents and trashed=false", fields='files(id)',
                                     includeItemsFromAllDrives=True, **KW))['files']
        if not left:
            print('now empty (not deleted):', call(svc.files().get(fileId=pid, fields='name', **KW))['name'])
print(f'{len(log_rows)} files {"would change" if DRY_RUN else "changed"}')
