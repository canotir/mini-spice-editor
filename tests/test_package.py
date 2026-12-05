"""Package checks: skill folder, version tags, skill file (jelk package layout 2).

Run: python3 tests/test_package.py   (Python standard library only)
"""
import io
import json
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'mini-spice'
REPO = 'https://github.com/canotir/mini-spice-editor'
SKILL_DIR = os.path.join('skill', NAME)
META_TAG_MAX_LINE = 15                 # jelk package layout 2, section 3
DESCRIPTION_MAX_CHARS = 200            # jelk package layout 2, section 4.1 (limit of claude.ai)
CAPABILITIES = {'db': {'rules': [{'path': '', 'read': 'view', 'write': 'owner'}]}, 'user': {}}
# Files of the skill folder. The installer zips the full folder, so no other file is allowed.
SKILL_FILES = sorted(['SKILL.md', 'assets/index.html', 'references/data-notes.md', 'references/integration.md', 'scripts/netlist.py', 'scripts/page_check.py'])
# Other places in the page that hold the version: (description, regular expression with one group).
PAGE_VERSIONS = [('VERSION constant', r"const VERSION = '([^']+)';"), ('header comment', r'\n  mini-spice (\S+): a single-file')]
results = []


def check(name, cond, info=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{info}]' if info and not cond else ''))


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as fh:
        return fh.read()


def skill_files():
    found = []
    for base, dirs, files in os.walk(os.path.join(ROOT, SKILL_DIR)):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for f in files:
            found.append(os.path.relpath(os.path.join(base, f), os.path.join(ROOT, SKILL_DIR)).replace(os.sep, '/'))
    return sorted(found)


def main():
    files = skill_files()
    check('skill folder has exactly the expected files', files == SKILL_FILES, files)

    skill = read(os.path.join(SKILL_DIR, 'SKILL.md'))
    fm = re.match(r'^---\nname: (\S+)\ndescription: "([^"\n]*)"\n---\n', skill)
    check('frontmatter with name and description', fm is not None)
    check('skill name equals package name', fm and fm.group(1) == NAME, fm and fm.group(1))
    d = fm.group(2) if fm else ''
    check('description is at most 200 characters', len(d) <= DESCRIPTION_MAX_CHARS, len(d))
    m = re.search(r'^# ' + re.escape(NAME) + r'\n\nJelk-package: ' + re.escape(NAME) + r'@(\S+)\n', skill, re.M)
    check('Jelk-package line directly below the top heading', m is not None)
    ver = m.group(1) if m else ''
    check('version is SemVer', re.fullmatch(r'\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?', ver), ver)
    check('skill names the repository', REPO in skill)
    check('skill has no jelk commands', '/jelk' not in skill)
    check('skill declares the expected capabilities', json.dumps(CAPABILITIES) in skill)

    page = read(os.path.join(SKILL_DIR, 'assets', 'index.html'))
    head = page.split('\n')[:META_TAG_MAX_LINE]
    tag = [line for line in head if 'name="jelk-package"' in line]
    check('page meta tag within the first 15 lines', len(tag) == 1)
    t = re.search(r'content="' + re.escape(NAME) + r'@([^"]+)"', tag[0]) if tag else None
    check('page meta tag version equals skill version', t and t.group(1) == ver, t and t.group(1))
    for what, rx in PAGE_VERSIONS:
        v = re.search(rx, page)
        check(f'page {what} equals skill version', v and v.group(1) == ver, v and v.group(1))

    r = subprocess.run([sys.executable, os.path.join(ROOT, SKILL_DIR, 'scripts', 'page_check.py')], capture_output=True, text=True)
    out = json.loads(r.stdout) if r.returncode == 0 else {}
    check('page_check.py gives the package and the version', out.get('package') == NAME and out.get('version') == ver, r.stdout or r.stderr)

    integ = read(os.path.join(SKILL_DIR, 'references', 'integration.md'))
    iv = re.search(r'^Version: (\d+\.\d+\.\d+(?:-[0-9A-Za-z]+)?)\b', integ, re.M)
    check('integration doc version equals skill version', iv and iv.group(1) == ver, iv and iv.group(1))
    release = ver.split('-')[0]
    check('changelog has an entry for the version', re.search(r'^## ' + re.escape(ver) + r' ', read('CHANGELOG.md'), re.M) is not None)
    notes = read(os.path.join(SKILL_DIR, 'references', 'data-notes.md'))
    check('data notes name the release', re.search(r'(^## |\| )' + re.escape(release) + r'\b', notes, re.M) is not None)

    readme = read('README.md')
    check('README has the installer prompt for this package', f'Install or update the Claude skill {NAME} from {REPO}.' in readme)
    check('README has no jelk install or update command', not re.search(r'/jelk (install|update)(?! ' + re.escape(NAME) + r'`: do not)', readme))

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for f in files:
            z.write(os.path.join(ROOT, SKILL_DIR, f), f'{NAME}/{f}')
    names = zipfile.ZipFile(buf).namelist()
    check('skill package has the folder at the top level', f'{NAME}/SKILL.md' in names and all(n.startswith(NAME + '/') for n in names))

    n = sum(r for _, r in results)
    print(f'{n}/{len(results)} passed')
    return 0 if n == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
