#!/usr/bin/env python3
"""Page script of a jelk package (jelk package layout 2, section 5).

Reads the page ../assets/index.html next to the folder of this script and prints one JSON object.
Python 3 standard library only. The same file is in each jelk package.

Use:
  python3 page_check.py [--server-sha256 HEX] [--page-tag NAME@VERSION] [--copy-to DIR]

Output keys: package, version, sha256, bytes; with options also file, page, copy.
Exit code 0 on success, 1 on an error (the JSON object then has the key "error").
"""
import argparse
import hashlib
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

    if args.server_sha256 is not None:
        value = args.server_sha256.strip().lower()
        if not SHA256_RE.match(value):
            fail('--server-sha256 is not a SHA-256 value')
        out['file'] = 'same' if value == digest else 'different'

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
