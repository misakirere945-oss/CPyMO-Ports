#!/usr/bin/env python3
"""Exercise the actual GCCE archive checks without modifying the SDK."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'scripts'))
from sdl_link import check_archive

toolchain = Path(os.environ['CPYMO_R1_ROOT']) / 'toolchain'
bin_dir = toolchain / 'gcce-2005q1c/bin'
stock = toolchain / 'sdk-s60-fp1/epoc32/release/armv5/urel/ESDL.lib'
rebuilt = root / 'sdl_exit_fix/ESDL_cpymo.lib'


def reject(path):
    try:
        check_archive(path, bin_dir)
    except RuntimeError as error:
        if 'unset CPYMO_SDL_LIBRARY' not in str(error):
            raise
        print('PASS: rejected', path.name)
        return
    raise AssertionError(f'Unexpectedly accepted {path}')


rebuilt_hash = check_archive(rebuilt, bin_dir)
print('PASS: rebuilt ESDL_cpymo.lib', rebuilt_hash)
reject(stock)
for legacy in sys.argv[1:]:
    reject(Path(legacy).resolve())
with TemporaryDirectory() as work:
    folder = Path(work)
    unusual = folder / '-override with spaces;($).lib'
    shutil.copyfile(rebuilt, unusual)
    if check_archive(unusual, bin_dir) != rebuilt_hash:
        raise AssertionError('Custom library path was not treated as one operand')
    print('PASS: literal override path')
    stale = folder / 'renamed.lib'
    shutil.copyfile(stock, stale)
    reject(stale)
    # A reference from an unrelated object is insufficient.
    src = folder / 'unrelated.c'
    src.write_text('extern void cpymo_s60_input_focus(int);\n'
                   'void unrelated(void) { cpymo_s60_input_focus(1); }\n')
    obj = src.with_suffix('.o')
    subprocess.run([bin_dir / 'arm-none-symbianelf-gcc', '-marm', '-march=armv5t',
                    '-c', src, '-o', obj], check=True)
    decoy = folder / 'decoy.lib'
    stale.rename(decoy)
    ar = bin_dir / 'arm-none-symbianelf-ar'
    subprocess.run([ar, 'rs', decoy, obj], check=True)
    reject(decoy)
    duplicate = folder / 'duplicate.lib'
    shutil.copyfile(rebuilt, duplicate)
    subprocess.run([ar, 'x', stock, 'EBasicApp.o'], cwd=folder, check=True)
    subprocess.run([ar, 'q', duplicate, 'EBasicApp.o'], cwd=folder, check=True)
    reject(duplicate)
