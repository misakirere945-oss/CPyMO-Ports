"""Fail closed on old Symbian SDL binaries, including custom LGPL relinks."""
import hashlib
import re
import subprocess

# GCCE 3.4.3/ARMV5 disassembly. Do not accept a string, a symbol in a different
# member, or a hook called only from the application's SDL_ACTIVEEVENT path.
_HANDLER = re.compile(
    r'^\w+ <CEBasicAppUi::HandleForegroundEventL\(int\)>:\n((?:[^\n]+\n)+)', re.M)
_CALL = re.compile(
    r'^\s*([0-9a-f]+):[^\n]*\bbl[x]?\s+[0-9a-f]+ <cpymo_s60_input_focus>\n'
    r'\s*\1: R_ARM_(?:PC24|CALL|THM_CALL)\s+cpymo_s60_input_focus$', re.M)
_LINKED = re.compile(r'\bblx?\s+[0-9a-f]+ <(?:cpymo_s60_input_focus|__cpymo_s60_input_focus_from_arm)>')
_FOCUS = re.compile(r'^\w+ <cpymo_s60_input_focus>:$', re.M)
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
    handlers = _HANDLER.findall(dump)
    # The implementation belongs to the input backend, never to SDL.
    if (len(members) != 1 or len(handlers) != 1 or _FOCUS.search(dump) or
            _HANDLER.findall(members[0]) != handlers or not _CALL.search(handlers[0])):
        raise RuntimeError(f'{path}: missing or ambiguous native foreground input call. {_REBUILD}')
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
    handlers = _HANDLER.findall(dump)
    if (len(handlers) != 1 or not _LINKED.search(handlers[0]) or
            not _FOCUS.search(dump)):
        raise RuntimeError('Missing native focus call in the linked ARM ELF.')
    return {'archive_sha256': expected_sha256, 'member': 'EBasicApp.o',
            'native_focus_call': True, 'elf_sha256': hashlib.sha256(elf.read_bytes()).hexdigest(),
            'map_sha256': hashlib.sha256(link_map.read_bytes()).hexdigest()}
