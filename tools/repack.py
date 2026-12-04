"""Package an existing build for fast runtime checks after a resource-only fix."""

import zipfile
from catalog import ROOT, read_json


def main():
    version = read_json(ROOT / 'project.json')['version']
    for folder, label in [('data-pack', 'Data-Pack'), ('resource-pack', 'Resource-Pack')]:
        directory = ROOT / 'build' / folder
        with zipfile.ZipFile(ROOT / f'dist/Farmstead-Feast-{version}-{label}.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(directory.rglob('*')):
                if path.is_file():
                    archive.write(path, path.relative_to(directory))
    print('Repacked ' + version)


if __name__ == '__main__':
    main()
