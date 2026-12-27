"""Fail closed on old Symbian SDL binaries, including custom LGPL relinks."""
import hashlib
import re
import subprocess

# GCCE 3.4.3/ARMV5 disassembly. Do not accept a string, a symbol in a different
# member, or a hook called only from the application's SDL_ACTIVEEVENT path.
_HOOKS = (
    ('HandleForegroundEventL', 'cpymo_s60_input_focus'),
    ('HandleWsEventL', 'cpymo_s60_input_consumed_release'),
)


def _handler(dump, method):
    return re.findall(
        rf'^\w+ <CEBasicAppUi::{method}\([^\n>]*\)>:\n((?:[^\n]+\n)+)', dump, re.M)


def _relocation(handler, symbol):
    return re.search(
        rf'^\s*([0-9a-f]+):[^\n]*\bblx?\s+[0-9a-f]+ <{symbol}>\n'
        rf'\s*\1: R_ARM_(?:PC24|CALL|THM_CALL)\s+{symbol}$', handler, re.M)


def _defined(dump, symbol):
    return re.search(rf'^\w+ <{symbol}>:$', dump, re.M)


_REBUILD = ('Rebuild ESDL_cpymo.lib with sdl_exit_fix/build_sdl_exit_fix.py '
            'or unset CPYMO_SDL_LIBRARY.')


def _dump(bin_dir, flags, path):
    # The override is only an input file. Pin the tool to GCCE and pass the
    # resolved path as one operand after the option terminator, without a shell.
    result = subprocess.run(
        ['./arm-none-symbianelf-objdump', flags, '--', path.resolve()],
        cwd=bin_dir, shell=False, check=True, stdout=subprocess.PIPE, timeout=90)
    return result.stdout.decode('latin-1')


def check_archive(path, bin_dir):
    data = path.read_bytes()
    if not data.startswith(b'!<arch>\n'):
        raise RuntimeError(f'{path}: expected a self-contained ARM archive. {_REBUILD}')
    try:
        dump = _dump(bin_dir, '-drC', path)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f'{path}: unable to inspect SDL archive. {_REBUILD}') from exc
    # Split on member headers so that a second copy cannot mask a stale one.
    parts = re.split(r'^(.+?):\s+file format \S+\s*$', dump, flags=re.M)
    members = [body for name, body in zip(parts[1::2], parts[2::2]) if name == 'EBasicApp.o']
    if len(members) != 1:
        raise RuntimeError(f'{path}: expected exactly one EBasicApp.o. {_REBUILD}')
    for method, symbol in _HOOKS:
        handlers = _handler(dump, method)
        # The implementation belongs to the input backend, never to SDL.
        if (len(handlers) != 1 or _defined(dump, symbol) or
                _handler(members[0], method) != handlers or not _relocation(handlers[0], symbol)):
            raise RuntimeError(f'{path}: missing or ambiguous {method} call to {symbol}. {_REBUILD}')
    return hashlib.sha256(data).hexdigest()


def check_link(archive, expected_sha256, bin_dir, elf, link_map):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != expected_sha256:
        raise RuntimeError('SDK SDL archive changed during the build.')
    member = f'{archive}(EBasicApp.o)'
    backend = archive.parent / 'cpymo_font_trial_backend.lib'
    lines = link_map.read_text(encoding='latin-1').splitlines()
    for required in (member, f'{backend}(backend_cpymo_backend_input.o)'):
        if required not in lines:
            raise RuntimeError(f'Link map does not select {required}.')
    dump = _dump(bin_dir, '-dC', elf)
    for method, symbol in _HOOKS:
        handlers = _handler(dump, method)
        call = rf'\bblx?\s+[0-9a-f]+ <(?:{symbol}|__{symbol}_from_arm)>'
        if (len(handlers) != 1 or not re.search(call, handlers[0]) or
                not _defined(dump, symbol)):
            raise RuntimeError(f'Missing {method} call to {symbol} in the linked ARM ELF.')
    return {'archive_sha256': expected_sha256, 'member': 'EBasicApp.o',
            'native_focus_call': True, 'native_consumed_release_call': True,
            'elf_sha256': hashlib.sha256(elf.read_bytes()).hexdigest(),
            'map_sha256': hashlib.sha256(link_map.read_bytes()).hexdigest()}
