"""Run the source, asset and layout regressions and save a reviewable result."""

import io
import json
import unittest

from catalog import ROOT, read_json, write_json
from validation import pack_digest


def main():
    stream = io.StringIO()
    tests = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(tests)
    (ROOT / 'reports/unit-tests.log').write_text(stream.getvalue(), encoding='utf-8')
    version = read_json(ROOT / 'project.json')['version']
    report = {'status': 'passed' if result.wasSuccessful() else 'failed', 'checks': result.testsRun,
              'failures': len(result.failures), 'errors': len(result.errors),
              'data_pack_content_sha256': pack_digest(ROOT / f'dist/Farmstead-Feast-{version}-Data-Pack.zip'),
              'resource_pack_content_sha256': pack_digest(ROOT / f'dist/Farmstead-Feast-{version}-Resource-Pack.zip')}
    write_json(ROOT / 'reports/unit-tests.json', report)
    print(json.dumps(report))
    if not result.wasSuccessful():
        print(stream.getvalue())
        raise SystemExit(1)


if __name__ == '__main__':
    main()
