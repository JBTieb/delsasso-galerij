"""Puts the titles Angela sent into titels.json, so every visitor sees them.

In the gallery she presses "Stuur de lijst op" in "Titels en verhalen aanpassen". That sends a message like:

    Titels en verhalen voor de 3D-galerij – 2 aangepaste werken

    #kind-018 (Kindertekeningen)
    Titel: Huis met geel dak
    Verhaal: Een blauw huis met een geel dak.

Save that message as a text file (or the file from "Bewaar als bestand") and run:

    python titels_toevoegen.py bericht.txt
    python build_standalone.py

then commit and push titels.json (the second command rebuilds the double-click file).
Without a file name it reads the message from the keyboard / a pipe.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, 'titels.json')


def read_message(text):
    text = text.strip().lstrip('\ufeff')
    if text.startswith('{'):
        return {k: {'title': str(v.get('title', '')), 'desc': str(v.get('desc', ''))} for k, v in json.loads(text).items()}
    found = {}
    # every work starts with "#id"; the story may run over several lines, up to the next work
    for block in re.split(r'\n(?=#[\w-]+)', '\n' + text.replace('\r\n', '\n')):
        m = re.match(r'#([\w-]+)[^\n]*\n(.*)', block.strip(), re.S)
        if not m:
            continue
        body = m.group(2)
        title = re.search(r'^Titel:[ \t]*(.*)$', body, re.M)
        desc = re.search(r'^Verhaal:[ \t]*(.*)', body, re.M | re.S)
        found[m.group(1)] = {'title': title.group(1).strip() if title else '', 'desc': desc.group(1).strip() if desc else ''}
    return found


def known_ids():
    with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
        page = f.read()
    with open(os.path.join(HERE, 'zalen.js'), encoding='utf-8') as f:
        page += f.read()
    return page


def main():
    text = open(sys.argv[1], encoding='utf-8').read() if len(sys.argv) > 1 else sys.stdin.read()
    new = read_message(text)
    if not new:
        sys.exit('No works found in this message.')
    page = known_ids()
    unknown = [k for k in new if k not in page]
    if unknown:
        sys.exit('These works do not exist in the gallery: ' + ', '.join(unknown))
    with open(TARGET, encoding='utf-8') as f:
        old = json.load(f)
    for k, v in new.items():
        was = old.get(k)
        print(('changed ' if was and was != v else 'same    ' if was else 'new     ') + k + ': ' + v['title'])
        old[k] = v
    with open(TARGET, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(old, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(f'{len(new)} works in the message, {len(old)} in titels.json now. Next: python build_standalone.py, then commit and push.')


if __name__ == '__main__':
    main()
