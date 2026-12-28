"""Write the git-safe copies of the translation: work/translation/en/*.en.json (English only, keys are
record numbers or hashes). Run it before committing; fails if Japanese script is found.

  python tools/strip_jp.py"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
import script

JP = re.compile('[\u3040-\u30fa\u30fc-\u30ff\u3400-\u9fff\uff66-\uff9f]')
EN = 'work/translation/en/'


def main():
    en = script.load_en()
    where = {}
    for n in ('lists', 'story', 'battle'):
        keys = re.findall(r'^@(\S+)', open(EN + n + '.txt', encoding='utf-8').read(), re.M)
        where[n] = {k: en[k] for k in keys}
    where['eboot'] = {'%x' % k: v for k, v in build.eboot_strings().items()}
    where['labels'] = json.load(open(EN + 'labels.json', encoding='utf-8'))
    bad = 0
    for n, d in where.items():
        s = json.dumps(d, ensure_ascii=False, indent=1)
        if JP.search(s):
            print('ERROR: Japanese script in', n)
            bad = 1
            continue
        open(EN + n + '.en.json', 'w', encoding='utf-8', newline='\n').write(s + '\n')
        print('wrote', n + '.en.json', len(d))
    sys.exit(bad)


if __name__ == '__main__':
    main()
