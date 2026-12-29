"""Extrai somente o cartucho do delta BCCI e aplica a correção BASE validada."""

from hashlib import sha256
import json
from pathlib import Path

from mm4_bcci_patch import CHUNK, exact, fingerprint, read_number


GAME = 'Metal Max 4 PT-BR.3ds'
FOLDER = 'Metal Max 4 PT-BR - Base'
LINK = 'Metal Max 4 - PT-BR (Base).lnk'
ASSETS = Path(__file__).with_name('assets')
ROM_START = 512


def cart_blocks(patch, rom, manifest, size):
    bcci_size = manifest['bcci_jp']['bytes']
    if (exact(patch, 4) != b'BPS1' or read_number(patch) != bcci_size
            or read_number(patch) != manifest['bcci_ptbr']['bytes'] or read_number(patch)):
        raise ValueError('Cabeçalho BPS incompatível com o instalador.')
    if read_number(patch) != (ROM_START - 1) << 2:
        raise ValueError('O delta não começa com o cabeçalho original do cartucho.')
    position, copied = ROM_START, 0
    end = ROM_START + size
    while position < end:
        action = read_number(patch)
        mode, length = action & 3, (action >> 2) + 1
        if length > end - position or mode == 3:
            raise ValueError('O delta do cartucho usa uma operação incompatível.')
        stream = patch
        if mode != 1:
            offset = position
            if mode == 2:
                shift = read_number(patch)
                copied += -(shift >> 1) if shift & 1 else shift >> 1
                offset = copied
                copied += length
            if not ROM_START <= offset <= end - length:
                raise ValueError('O delta BASE aponta para fora do cartucho japonês.')
            rom.seek(offset - ROM_START)
            stream = rom
        while length:
            chunk = exact(stream, min(length, CHUNK))
            yield position - ROM_START, chunk
            position += len(chunk)
            length -= len(chunk)


def corrected_blocks(blocks, adjustments):
    edits = [(row['offset'], bytes.fromhex(row['antes']), bytes.fromhex(row['depois'])) for row in adjustments]
    for start, raw in blocks:
        end = start + len(raw)
        for offset, before, after in edits:
            left, right = max(start, offset), min(end, offset + len(before))
            if left >= right:
                continue
            if raw[left - start:right - start] != before[left - offset:right - offset]:
                raise ValueError('A correção BASE diverge do cartucho traduzido de referência.')
            raw = raw[:left - start] + after[left - offset:right - offset] + raw[right - start:]
        yield raw


def specification():
    return json.loads((ASSETS / 'base.json').read_text(encoding='utf-8'))


def apply_rom(package, rom, output, manifest, check, emit, progress):
    base = specification()
    source, target = base['origem'], base['saida']
    patch_path = package / manifest['patch']['nome']
    with rom.open('rb') as cartridge, patch_path.open('rb') as patch:
        emit('Verificando a ROM japonesa original...')
        if (rom.suffix.lower() not in ('.3ds', '.cci') or rom.stat().st_size != source['bytes']
                or fingerprint(cartridge, check=check, progress=lambda n: progress(n, source['bytes']))
                != (source['sha256'], int(source['crc32'], 16))):
            raise ValueError('A ROM japonesa selecionada difere da versão compatível.')
        emit('Verificando a integridade do pacote de tradução...')
        patch_size = patch_path.stat().st_size
        if fingerprint(patch, check=check, progress=lambda n: progress(n, patch_size))[0] != manifest['patch']['sha256']:
            raise ValueError('O pacote de tradução diverge da versão esperada. Baixe de novo o instalador.')
        patch.seek(0)
        emit('Aplicando a tradução ao jogo base...')
        result, size = sha256(), 0
        with output.open('xb') as file:
            for chunk in corrected_blocks(cart_blocks(patch, cartridge, manifest, source['bytes']), base['ajustes_r32']):
                check()
                result.update(chunk)
                file.write(chunk)
                size += len(chunk)
                progress(size, target['bytes'])
    if size != target['bytes'] or result.hexdigest() != target['sha256']:
        raise ValueError('O cartucho produzido diverge do SHA-256 da edição BASE.')
