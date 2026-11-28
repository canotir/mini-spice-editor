"""Package checks: jelk.json, versions, skill file (jelk plan v3, sections 4.2 to 4.4).

Run: python3 tests/test_package.py   (Python standard library only)
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_MAX_BYTES = 20 * 1024            # jelk plan v3, section 4.4
META_TAG_MAX_LINE = 15                 # jelk plan v3, section 4.3
DESCRIPTION_MAX_CHARS = 200            # jelk plan v3, section 4.2
CAPABILITIES = {'db': {'rules': [{'path': '', 'read': 'view', 'write': 'owner'}]}, 'user': {}}
results = []


def check(name, cond, info=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{info}]' if info and not cond else ''))


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as fh:
        return fh.read()


def main():
    man = json.loads(read('jelk.json'))
    ver = man.get('version', '')
    check('manifest schema 1 and name', man.get('jelk') == 1 and re.fullmatch(r'[a-z][a-z0-9-]{1,39}', man.get('name', '')) and man['name'] == 'mini-spice')
    check('manifest version is SemVer', re.fullmatch(r'\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?', ver), ver)
    d = man.get('description', '')
    check('description: short, printable, no links, no markdown', len(d) <= DESCRIPTION_MAX_CHARS and d.isprintable() and 'http' not in d and not re.search(r'[*_`\[\]#]', d), d)
    check('license MIT', man.get('license') == 'MIT')
    art = man['parts']['artifact']
    paths = [art['entry'], *art['files'], *art.get('claudeDocs', []), art['dataNotes'], man['parts']['skill']['path']]
    missing = [p for p in paths if not os.path.isfile(os.path.join(ROOT, p))]
    check('every path in the manifest exists', not missing, missing)
    check('entry is listed in files', art['entry'] in art['files'])
    check('capabilities as in the spec', art.get('capabilities') == CAPABILITIES, art.get('capabilities'))
    check('no connectors, only the parts artifact and skill', art.get('connectors') == [] and sorted(man['parts']) == ['artifact', 'skill'])

    page = read(art['entry'])
    head = page.split('\n')[:META_TAG_MAX_LINE]
    tag = [l for l in head if 'name="jelk-package"' in l]
    check('meta tag within the first 15 lines', len(tag) == 1)
    m = re.search(r'content="mini-spice@([^"]+)"', tag[0]) if tag else None
    check('meta tag version equals manifest version', m and m.group(1) == ver, m and m.group(1))
    m = re.search(r"const VERSION = '([^']+)';", page)
    check('page VERSION equals manifest version', m and m.group(1) == ver, m and m.group(1))

    skill = read(man['parts']['skill']['path'])
    size = len(skill.encode('utf-8'))
    check('skill file is at most 20 KB', size <= SKILL_MAX_BYTES, size)
    check('skill name equals package name', re.search(r'^name: "mini-spice"$', skill, re.M) is not None)
    check('skill has the Jelk-package line', f'Jelk-package: mini-spice@{ver}' in skill)
    check('skill version equals manifest version', f'Skill version: {ver}' in skill)
    check('skill names the repository', 'https://github.com/canotir/mini-spice-editor' in skill)

    integ = read('claude/integration.md')
    check('integration doc version equals manifest version', f'Version: {ver}.' in integ)
    check('changelog has an entry for the version', re.search(r'^## ' + re.escape(ver) + r' ', read('CHANGELOG.md'), re.M) is not None)
    check('data notes have an entry for the version', f'## {ver}' in read(art['dataNotes']))

    n = sum(r for _, r in results)
    print(f'{n}/{len(results)} passed')
    return 0 if n == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
