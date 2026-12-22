"""Monta o BCCI japonês ou aplica o pacote experimental PT-BR offline."""

from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from shutil import copy2
from tempfile import TemporaryDirectory
import json
import os
import sys

from mm4_bcci_patch import Bundle, MEMBERS, apply, exact, fingerprint


HERE = Path(__file__).resolve().parent
GAME = 'MetalMax4_BCCI_R32_PTBR.bcci'
FOLDERS = {'00040000000AFD00', '0004008C000AFD00'}


def expect(path, sha256):
    with path.open('rb') as stream:
        if fingerprint(stream)[0] != sha256:
            raise ValueError(f'O SHA-256 de {path.name} diverge do manifesto.')


def layer_path(filename):
    path = PurePosixPath(filename)
    if (path.is_absolute() or not path.parts or path.as_posix() != filename
            or any(x in ('.', '..') or x.endswith(('.', ' ')) or ':' in x or '\\' in x for x in path.parts)):
        raise ValueError(f'Caminho de camada inválido: {filename}')
    return path.parts


def layers(manifest, profile, source, package_dir=HERE, *, check=lambda: None):
    for filename, checksum in manifest['camadas'].items():
        check()
        parts = layer_path(filename)
        if (len(parts) < 5 or parts[:2] != ('load', 'mods') or parts[2] not in FOLDERS
                or parts[3] not in ('romfs_ext', 'exefs') or Path(parts[-1]).suffix not in ('.ips', '.bps')):
            raise ValueError(f'Caminho de camada inválido: {filename}')
        delta = package_dir.joinpath(*parts)
        expect(delta, checksum)
        target = profile.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(delta, target)
    for name, row in manifest['update_recursos'].items():
        check()
        parts = layer_path(name)
        delta = package_dir.joinpath(*layer_path(row['delta']))
        expect(delta, row['sha256_delta'])
        source.seek(manifest['update_offset_bcci'] + row['offset_no_cia'])
        original = exact(source, row['bytes_origem'])
        if sha256(original).hexdigest() != row['origem']:
            raise ValueError(f'O recurso original do Update diverge: {name}')
        target = (profile / 'load/mods/00040000000AFD00/romfs').joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with delta.open('rb') as patch, target.open('xb') as output:
            result = apply(patch, BytesIO(original), len(original), row['crc32'], output, row['bytes_saida'])
        if result != row['destino']:
            raise ValueError(f'A saída do recurso do Update diverge: {name}')


def portable(executable, folder, *, check=lambda: None):
    if executable.name.lower() != 'azahar.exe' or not executable.is_file():
        raise ValueError('Selecione o azahar.exe de uma distribuição portátil do Azahar.')
    source = executable.parent
    plugin = source / 'plugins'
    files = [executable, *source.glob('*.dll'), *(p for p in plugin.rglob('*') if p.is_file())]
    if len(files) == 1:
        raise ValueError('As bibliotecas da distribuição portátil do Azahar estão ausentes.')
    for path in files:
        check()
        target = folder / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(path, target)
        except OSError:
            copy2(path, target)
    (folder / 'ABRIR_BCCI_PTBR.cmd').write_text(
        f'@echo off\nstart "" /D "%~dp0." "%~dp0azahar.exe" -w "%~dp0{GAME}"\n', encoding='ascii')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('acao', choices=('montar-jp', 'aplicar', 'configurar'))
    parser.add_argument('--rom', type=Path)
    parser.add_argument('--update', type=Path)
    parser.add_argument('--dlc', type=Path)
    parser.add_argument('--bcci-jp', type=Path, help='BCCI japonês determinístico já montado')
    parser.add_argument('--bcci-ptbr', type=Path, help='BCCI PT-BR R32 verificado, para configurar o perfil')
    parser.add_argument('--patch', type=Path, help='BPS do BCCI. Por padrão, procura ao lado do script.')
    parser.add_argument('--azahar', type=Path, help='azahar.exe portátil para criar um atalho isolado')
    parser.add_argument('--saida', type=Path, required=True, help='arquivo .bcci novo ou pasta de teste nova')
    args = parser.parse_args()
    originals = args.rom, args.update, args.dlc
    if args.acao == 'configurar':
        if not args.bcci_ptbr or args.bcci_jp or args.patch or any(originals):
            parser.error('configurar recebe somente --bcci-ptbr como origem.')
    elif args.bcci_ptbr or not (all(originals) and args.bcci_jp is None or args.bcci_jp and not any(originals)):
        parser.error('Informe os três originais ou um BCCI japonês já montado.')
    if args.acao == 'montar-jp' and (args.bcci_jp or args.patch or args.azahar or args.saida.suffix.lower() != '.bcci'):
        parser.error('montar-jp recebe os três originais e gera um arquivo .bcci.')
    output = args.saida.resolve()
    try:
        if output.exists() or not output.parent.is_dir():
            raise ValueError('Escolha uma saída nova dentro de uma pasta existente.')
        manifest = json.loads((HERE / 'manifesto.json').read_text(encoding='utf-8'))
        source = manifest['bcci_jp']
        with ExitStack() as stack, TemporaryDirectory(dir=output.parent, prefix='.mm4-bcci-') as temporary:
            stage = Path(temporary) / 'resultado'
            if args.bcci_ptbr:
                expect(args.bcci_ptbr, manifest['bcci_ptbr']['sha256'])
                original = stack.enter_context(args.bcci_ptbr.open('rb'))
            elif args.bcci_jp:
                original = stack.enter_context(args.bcci_jp.open('rb'))
            else:
                for name, path in zip(MEMBERS, originals):
                    expect(path, manifest['originais'][name])
                original = stack.enter_context(Bundle(originals))
            if args.acao == 'montar-jp':
                with stage.open('xb') as bundle:
                    approval = fingerprint(original, bundle)
            elif args.acao != 'configurar':
                approval = fingerprint(original)
            if args.acao != 'configurar' and approval != (source['sha256'], source['crc32']):
                raise ValueError('A origem não reproduz o BCCI japonês de referência.')
            if args.acao != 'montar-jp':
                stage.mkdir()
                profile = stage / 'user'
                config = profile / 'config'
                config.mkdir(parents=True)
                (config / 'qt-config.ini').write_text(
                    '[UI]\ncheck_for_update_on_start=false\ncheck_for_update_on_start\\default=false\n'
                    '[Miscellaneous]\nlog_filter=*:Info Service.AM:Debug Service.FS:Debug Loader:Debug\n'
                    'log_filter\\default=false\n', encoding='ascii')
                if args.acao == 'configurar':
                    try:
                        os.link(args.bcci_ptbr, stage / GAME)
                    except OSError:
                        copy2(args.bcci_ptbr, stage / GAME)
                else:
                    patch = args.patch or HERE / manifest['patch']['nome']
                    expect(patch, manifest['patch']['sha256'])
                    with patch.open('rb') as data, (stage / GAME).open('xb') as bundle:
                        result = apply(data, original, source['bytes'], source['crc32'], bundle, manifest['bcci_ptbr']['bytes'])
                    if result != manifest['bcci_ptbr']['sha256']:
                        raise ValueError('O BCCI produzido diverge do SHA-256 esperado.')
                layers(manifest, profile, original)
                if args.azahar:
                    portable(args.azahar.resolve(), stage)
            if output.exists():
                raise ValueError('A saída foi ocupada durante a operação.')
            stage.rename(output)
    except (OSError, ValueError, KeyError) as exc:
        print(f'Erro: {exc}', file=sys.stderr)
        return 1
    print(f'Saída verificada: {output}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
