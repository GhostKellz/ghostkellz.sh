#!/usr/bin/env python3
"""Package the checked static build; no source or credentials enter the release."""
import hashlib
import json
import os
from pathlib import Path
import shutil

source = Path('dist')
target = Path('.release/site')
if not (source / 'index.html').is_file():
    raise SystemExit('Missing built homepage')
if any(p.is_symlink() for p in source.rglob('*')):
    raise SystemExit('Symlinks are not allowed in a static release')
target.mkdir(parents=True, exist_ok=False)
shutil.copytree(source, target, dirs_exist_ok=True)
files = {p.relative_to(target).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
         for p in sorted(target.rglob('*')) if p.is_file()}
Path('.release/manifest.json').write_text(json.dumps({
    'source': os.environ['GITHUB_SHA'], 'files': files,
}, sort_keys=True) + '\n')
