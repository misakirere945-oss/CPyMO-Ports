"""Use the same release number in the native UI, log, SIS and payload audit."""
from pathlib import Path
import re

_header = Path(__file__).resolve().parents[1] / 'source/cpymo/cpymo_s60_version.h'
_versions = re.findall(r'^#define CPYMO_S60_VERSION "([0-9]+\.[0-9]+\.[0-9]+)"$',
                       _header.read_text(encoding='ascii'), re.MULTILINE)
if len(_versions) != 1:
    raise RuntimeError(f'Expected one release version in {_header}')
VERSION = _versions[0]
PACKAGE_NAME = 'CPyMO_S60v3_' + VERSION


def verify_exe_version(exe):
    for label in (f'S60v3  {VERSION}', f'[App] CPyMO S60v3 {VERSION} startup.\n'):
        if label.encode('ascii') + b'\0' not in exe:
            raise RuntimeError(f'Missing release label {label!r} in linked EXE; rebuild all objects.')
