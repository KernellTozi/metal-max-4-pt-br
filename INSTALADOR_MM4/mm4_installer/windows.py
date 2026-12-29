"""Ícone local do cartucho e atalho nativo do Windows."""

import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path
from struct import pack, unpack_from
from subprocess import Popen, list2cmdline
import sys
from tempfile import TemporaryDirectory
from uuid import UUID


LINK_NAME = 'Metal Max 4 — PT-BR.lnk'


def rom_icon(rom):
    with rom.open('rb') as file:
        header = file.read(512)
        if header[0x100:0x104] != b'NCSD':
            raise ValueError('Cabeçalho do cartucho não reconhecido.')
        partition, sectors = unpack_from('<II', header, 0x120)
        file.seek(partition * 512)
        header = file.read(512)
        if header[0x100:0x104] != b'NCCH':
            raise ValueError('Partição do cartucho não reconhecida.')
        offset, size = unpack_from('<II', header, 0x1A0)
        if offset + size > sectors or size < 2:
            raise ValueError('Limites inválidos nos metadados do cartucho.')
        exefs = (partition + offset) * 512
        file.seek(exefs)
        table = file.read(512)
        for name, start, length in (unpack_from('<8sII', table, i) for i in range(0, 160, 16)):
            if name.rstrip(b'\0') == b'icon' and 0x36C0 <= length <= size * 512 - start - 512:
                file.seek(exefs + 512 + start)
                data = file.read(0x36C0)
                if data[:4] == b'SMDH' and len(data) == 0x36C0:
                    return encode_icon(data)
    raise ValueError('Ícone legível não encontrado nos metadados.')


def encode_icon(smdh):
    images = []
    for side, start in ((24, 0x2040), (48, 0x24C0)):
        pixels = bytearray()
        for y in reversed(range(side)):
            for x in range(side):
                tile = (y // 8) * (side // 8) + x // 8
                within = sum(((x >> i) & 1) << (2 * i) | ((y >> i) & 1) << (2 * i + 1) for i in range(3))
                value = unpack_from('<H', smdh, start + 2 * (64 * tile + within))[0]
                pixels.extend(((value & 31) * 255 // 31, ((value >> 5) & 63) * 255 // 63,
                               (value >> 11) * 255 // 31, 255))
        mask = bytes(4 * ((side + 31) // 32) * side)
        bitmap = pack('<IiiHHIIiiII', 40, side, 2 * side, 1, 32, 0, len(pixels), 0, 0, 0, 0)
        images.append((side, bitmap + pixels + mask))
    offset, entries = 6 + 16 * len(images), []
    for side, data in images:
        entries.append(pack('<BBBBHHII', side, side, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    return pack('<HHH', 0, 1, len(images)) + b''.join(entries) + b''.join(data for _, data in images)


def desktop_path():
    buffer = ct.create_unicode_buffer(260)
    result = ct.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buffer)
    if result != 0:
        raise OSError('Não foi possível localizar a área de trabalho deste usuário.')
    return Path(buffer.value)


def guid(value):
    return (ct.c_char * 16).from_buffer_copy(UUID(value).bytes_le)


def method(pointer, index, result, *types):
    table = ct.cast(pointer, ct.POINTER(ct.POINTER(ct.c_void_p))).contents
    return ct.WINFUNCTYPE(result, ct.c_void_p, *types)(table[index])


def write_shortcut(desktop, executable, bundle, icon, *, name=LINK_NAME):
    if not desktop.is_dir():
        raise ValueError('A pasta da área de trabalho não está disponível.')
    target = desktop / name
    ole = ct.OleDLL('ole32')
    ole.CoInitializeEx(None, 2)
    link, persist = ct.c_void_p(), ct.c_void_p()
    try:
        clsid = guid('00021401-0000-0000-C000-000000000046')
        shell_link = guid('000214F9-0000-0000-C000-000000000046')
        persist_file = guid('0000010B-0000-0000-C000-000000000046')
        ole.CoCreateInstance(ct.byref(clsid), None, 1, ct.byref(shell_link), ct.byref(link))
        method(link, 0, ct.HRESULT, ct.c_void_p, ct.c_void_p)(
            link, ct.byref(persist_file), ct.byref(persist))
        if target.exists():
            method(persist, 5, ct.HRESULT, wt.LPCWSTR, wt.DWORD)(persist, str(target), 0)
            current = ct.create_unicode_buffer(32768)
            method(link, 3, ct.HRESULT, wt.LPWSTR, ct.c_int, ct.c_void_p, wt.DWORD)(
                link, current, len(current), None, 4)
            args = ct.create_unicode_buffer(32768)
            method(link, 10, ct.HRESULT, wt.LPWSTR, ct.c_int)(link, args, len(args))
            if Path(current.value) == executable and args.value == list2cmdline(['-w', str(bundle)]):
                return target
            raise ValueError('Já existe um atalho com esse nome na área de trabalho. Mova ou renomeie o atalho anterior para continuar.')
        for slot, value in ((20, str(executable)), (9, str(executable.parent)),
                            (11, list2cmdline(['-w', str(bundle)])), (7, 'Jogar Metal Max 4 em português')):
            method(link, slot, ct.HRESULT, wt.LPCWSTR)(link, value)
        method(link, 17, ct.HRESULT, wt.LPCWSTR, ct.c_int)(link, str(icon), 0)
        with TemporaryDirectory(dir=desktop, prefix='.mm4-atalho-') as temp:
            stage = Path(temp) / name
            method(persist, 6, ct.HRESULT, wt.LPCWSTR, wt.BOOL)(persist, str(stage), False)
            stage.rename(target)
        return target
    finally:
        for pointer in (persist, link):
            if pointer:
                method(pointer, 2, wt.ULONG)(pointer)
        ole.CoUninitialize()


def launch(executable, bundle):
    dll_search = ct.windll.kernel32.SetDllDirectoryW
    dll_search.argtypes = [wt.LPCWSTR]
    dll_search(None)
    try:
        return Popen([str(executable), '-w', str(bundle)], cwd=executable.parent)
    finally:
        if getattr(sys, 'frozen', False):
            dll_search(sys._MEIPASS)
