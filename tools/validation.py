"""Content digests ignore ZIP timestamps so validation identifies actual payloads."""

import hashlib
import zipfile


def pack_digest(path):
    digest = hashlib.sha256()
    with zipfile.ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith('/'):
                digest.update(name.encode('utf-8') + b'\0' + archive.read(name))
    return digest.hexdigest()
