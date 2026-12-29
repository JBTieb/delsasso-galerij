"""Builds "Delsasso Galerij (los bestand).html".

That file is the whole gallery in one piece: every photo from the folder "afbeeldingen" is embedded in the page
itself, and so are the 3D library and the fonts (folder "vendor"). It can be copied to any computer and
opened with a double click - no web server and no internet needed.

Angela's own titles and stories: in the gallery she presses Esc -> "Titels en verhalen aanpassen", types, and
presses "Stuur de lijst op" (or "Bewaar als bestand"). python titels_toevoegen.py <message> puts it in titels.json; this script then puts
her titles in the standalone file, so everyone who opens it sees them.

Run this again after every change to index.html, the photos or titels.json:

    python build_standalone.py
"""
import base64
import io
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MIME = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}
MARKER = '<script type="module">'
TARGET = 'Delsasso Galerij (los bestand).html'
SHARED = 'Delsasso Galerij.html'   # name of the copy in OneDrive\Delsasso Galerij


def data_url(path, mime):
    with open(path, 'rb') as f:
        return 'data:%s;base64,%s' % (mime, base64.b64encode(f.read()).decode('ascii'))


def embed_vendor(html):
    """Puts Three.js and the fonts (folder vendor) inside the page too, so the file needs no internet at all."""
    vendor = os.path.join(HERE, 'vendor')
    old_map = ('    "three": "./vendor/three/three.module.min.js",\n'
               '    "three/addons/": "./vendor/three/addons/"')
    assert html.count(old_map) == 1, 'import map in index.html changed'
    modules = {'three': 'three/three.module.min.js'}
    for addon in ('environments/RoomEnvironment.js', 'geometries/RoundedBoxGeometry.js', 'objects/Reflector.js'):
        modules['three/addons/' + addon] = 'three/addons/' + addon
    new_map = ',\n'.join('    %s: %s' % (json.dumps(k), json.dumps(data_url(os.path.join(vendor, v), 'text/javascript'))) for k, v in modules.items())
    html = html.replace(old_map, new_map)
    css = io.open(os.path.join(vendor, 'fonts', 'fonts.css'), encoding='utf-8').read()
    for name in sorted(set(re.findall(r'url\(([\w-]+\.woff2)\)', css))):
        css = css.replace('url(%s)' % name, 'url(%s)' % data_url(os.path.join(vendor, 'fonts', name), 'font/woff2'))
    link = '<link href="vendor/fonts/fonts.css" rel="stylesheet">'
    assert html.count(link) == 1, 'font link in index.html changed'
    return html.replace(link, '<style>\n' + css + '</style>')


def main():
    html = io.open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
    assert html.count(MARKER) == 1, 'index.html should contain exactly one module script'
    # the sizes of the works and their places on the overview sheets (made by tools/build_photos.py)
    sheets = io.open(os.path.join(HERE, 'zalen.js'), encoding='utf-8').read()
    link = '<script src="zalen.js"></script>'
    assert html.count(link) == 1, 'the line that loads zalen.js in index.html changed'
    used = set(re.findall(r"'([\w-]+)'", html)) | set(re.findall(r'"([\w-]+)"', sheets))   # every work is named in one of the two
    images = {}
    folder = os.path.join(HERE, 'afbeeldingen')
    for name in sorted(os.listdir(folder)):
        ext = os.path.splitext(name)[1].lower()
        if ext not in MIME:
            continue
        stem = name.rsplit('.', 1)[0]
        if stem not in used and name not in html and name not in sheets and not stem.startswith('fietsbel-'):
            continue  # a photo the gallery does not use
        with open(os.path.join(folder, name), 'rb') as f:
            images['afbeeldingen/' + name] = 'data:%s;base64,%s' % (MIME[ext], base64.b64encode(f.read()).decode('ascii'))
    # the people on the market: their shapes, their looks and how they walk
    folder = os.path.join(HERE, 'assets', 'people')
    for name in sorted(os.listdir(folder)):
        images['assets/people/' + name] = data_url(os.path.join(folder, name), MIME.get(os.path.splitext(name)[1].lower(), 'application/octet-stream'))
    titles = {}
    titles_file = os.path.join(HERE, 'titels.json')
    if os.path.exists(titles_file):
        titles = json.load(io.open(titles_file, encoding='utf-8-sig')) or {}
    script = ('<script>window.GALLERY_IMAGES = ' + json.dumps(images) + ';\n'
              'window.GALLERY_TITLES = ' + json.dumps(titles, ensure_ascii=False) + ';</script>\n')
    out = html.replace(link, '<script>\n' + sheets + '</script>').replace(MARKER, script + MARKER)
    out = embed_vendor(out)
    # a phone shows this file without running it, so the page itself has to say where to go
    wait = 'De galerij wordt geladen…</div>'
    assert out.count(wait) == 1, 'loading text in index.html changed'
    out = out.replace(wait, 'De galerij wordt geladen… Blijft dit staan? Open het bestand dan op een laptop of pc: sla het op en dubbelklik erop. Op een telefoon of tablet kijk je op jbtieb.github.io/delsasso-galerij.</div>')
    # the visitor counter is only for the online version
    counter = '<script data-goatcounter="https://jbtieb.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>\n'
    assert out.count(counter) == 1, 'visitor counter line in index.html changed'
    out = out.replace(counter, '')
    with io.open(os.path.join(HERE, TARGET), 'w', encoding='utf-8', newline='\n') as f:
        f.write(out)
    print('%s: %d files and %d own titles embedded, %.1f MB' % (TARGET, len(images), len(titles), len(out.encode('utf-8')) / 1e6))
    # keep the copy in OneDrive (the one shared with Angela) up to date
    onedrive = os.environ.get('OneDrive') or os.path.join(os.path.expanduser('~'), 'OneDrive')
    if os.path.isdir(onedrive):
        folder = os.path.join(onedrive, 'Delsasso Galerij')
        os.makedirs(folder, exist_ok=True)
        shutil.copyfile(os.path.join(HERE, TARGET), os.path.join(folder, SHARED))
        print('Copied to', os.path.join(folder, SHARED))


if __name__ == '__main__':
    main()
