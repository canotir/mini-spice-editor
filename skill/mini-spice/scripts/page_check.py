#!/usr/bin/env python3
"""Page script of a jelk package (jelk package layout 2, section 5).

Reads the page ../assets/index.html next to the folder of this script and prints one JSON object.
Python 3 standard library only. The same file is in each jelk package.

Use:
  python3 page_check.py [--server-sha256 HEX] [--title-file FILE] [--page-tag NAME@VERSION] [--copy-to DIR]

Output keys: package, version, sha256, bytes; with options also file, title_sha256, title_unsure, page, copy.

The server writes the artifact title into the <title> element of a published page. So the file on the
server has a different SHA-256 if the artifact title differs from the <title> of the page. --title-file
gives the artifact title (a UTF-8 text file, written with a file tool, because titles are free text).
The script then compares the server hash with the page after the same title change.
Exit code 0 on success, 1 on an error (the JSON object then has the key "error").
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import sys

# Number of lines at the top of the page that must hold the version tag (jelk package layout 2, section 3).
TAG_LINES = 15
TAG_RE = re.compile(r'<meta name="jelk-package" content="([a-z][a-z0-9-]{1,39})@([^"]{1,60})">')
VERSION_RE = re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]{1,40}))?$')
PAGE_TAG_RE = re.compile(r'^([a-z][a-z0-9-]{1,39})@(.{1,60})$')
SHA256_RE = re.compile(r'^[0-9a-f]{64}$')
TITLE_RE = re.compile(rb'<title>[^<]*</title>')
TITLE_MAX_CHARS = 500


def fail(message):
    print(json.dumps({'error': message}))
    sys.exit(1)


def version_key(text):
    """Sort key for a version. A version with a suffix is older than the same version without it."""
    m = VERSION_RE.match(text)
    if not m:
        return None
    major, minor, patch, suffix = m.groups()
    return (int(major), int(minor), int(patch), 0 if suffix else 1, suffix or '')


def main():
    ap = argparse.ArgumentParser(description='Check the page of this jelk package.')
    ap.add_argument('--server-sha256', help='sha256 of the page file on the server (from list_files)')
    ap.add_argument('--title-file', help='file that holds the artifact title, to compare with --server-sha256')
    ap.add_argument('--page-tag', help='version tag of a published page, NAME@VERSION')
    ap.add_argument('--copy-to', help='folder to copy the page into, for the publish tool')
    args = ap.parse_args()

    page = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'index.html')
    try:
        with open(page, 'rb') as f:
            data = f.read()
    except OSError as e:
        fail('cannot read the page: ' + e.strerror)

    head = data.decode('utf-8', 'replace').splitlines()[:TAG_LINES]
    tags = [m.groups() for m in (TAG_RE.search(line) for line in head) if m]
    if len(tags) != 1 or version_key(tags[0][1]) is None:
        fail('the page has no valid jelk-package tag in the first %d lines' % TAG_LINES)
    name, version = tags[0]
    digest = hashlib.sha256(data).hexdigest()
    out = {'package': name, 'version': version, 'sha256': digest, 'bytes': len(data)}

    expected = digest
    if args.title_file is not None:
        try:
            with open(args.title_file, encoding='utf-8') as f:
                title = f.read().strip()
        except (OSError, UnicodeDecodeError):
            fail('cannot read --title-file')
        if not title or len(title) > TITLE_MAX_CHARS:
            fail('the title is empty or too long')
        titled = TITLE_RE.sub(b'<title>' + html.escape(title, quote=False).encode('utf-8') + b'</title>', data, count=1)
        expected = hashlib.sha256(titled).hexdigest()
        out['title_sha256'] = expected
        # The escape rules of the server for these characters are not known.
        out['title_unsure'] = any(c in title for c in '&<>"\'')

    if args.server_sha256 is not None:
        value = args.server_sha256.strip().lower()
        if not SHA256_RE.match(value):
            fail('--server-sha256 is not a SHA-256 value')
        out['file'] = 'same' if value in (digest, expected) else 'different'

    if args.page_tag is not None:
        m = PAGE_TAG_RE.match(args.page_tag.strip())
        if not m or version_key(m.group(2)) is None:
            fail('--page-tag is not NAME@VERSION')
        if m.group(1) != name:
            out['page'] = 'other package'
        else:
            a, b = version_key(m.group(2)), version_key(version)
            out['page'] = 'older' if a < b else 'newer' if a > b else 'same'

    if args.copy_to is not None:
        folder = os.path.abspath(args.copy_to)
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, 'index.html')
        shutil.copyfile(page, target)
        with open(target, 'rb') as f:
            if hashlib.sha256(f.read()).hexdigest() != digest:
                fail('the copy differs from the page')
        out['copy'] = target

    print(json.dumps(out))


if __name__ == '__main__':
    main()
