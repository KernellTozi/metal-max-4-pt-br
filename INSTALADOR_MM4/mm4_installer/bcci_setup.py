"""Montagem local do jogo e instalação opcional do Azahar oficial."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from shutil import copytree, disk_usage
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json

from mm4_aplicar_bcci_ptbr import layer_path, layers
from mm4_bcci_patch import Bundle, MEMBERS, apply, fingerprint

from .azahar import PUBLIC_SHA256, PUBLIC_TAG, fetch_portable
from . import base_setup
from .windows import desktop_path, rom_icon, write_shortcut


PUBLIC_VERSION = '1.1.0'
ARCHIVE = 'MetalMax4_BCCI_R32_Camadas_v1.0.1.zip'
ARCHIVE_SHA256 = '6c90f4a82b6546addf08cdf408a11a97240d1e185bde1b1208e97e08ff7cf6d2'
CODE_LAYER = 'load/mods/00040000000AFD00/exefs/code.bps'
CODE_SHA256_V1 = '2d85b2ad9342a320d9759664f76d56896dae66059cd966098c205102c3309b89'
GAME = 'Metal Max 4 PT-BR.bcci'
ICON = 'Metal Max 4.ico'
ASSETS = Path(__file__).with_name('assets')
APP_ICON = ASSETS / 'metal_max_4.ico'
SIZES = (1073741824, 3160320, 41312960)
LABELS = ('ROM japonesa original', 'Update 1.1', 'DLC japonesa')
EXTENSIONS = (('.3ds', '.cci'), ('.cia',), ('.cia',))
ZIPERTO_SIZE = 45211200
ZIPERTO_SHA256 = '820502a6f804c4bec89a9c0955cb10f890ff7203610fe518acbbda4e86849925'
AZAHAR_EXE = f'Azahar/azahar-windows-mxe-{PUBLIC_TAG}/azahar.exe'
AZAHAR_EXE_SHA256 = 'cef3010e3e0e4c35037a7eed3954d7f08deb381a4be8711550f4b316a1a7b22a'


class Cancelled(Exception):
    pass


class KnownDLC(ValueError):
    pass


def noop(*_):
    pass


def checksum(path, check=noop, progress=noop):
    with path.open('rb') as file:
        return fingerprint(file, check=check, progress=progress)[0]


def validate_file(index, path, manifest, check=noop, progress=noop):
    try:
        size = path.stat().st_size
        if index == 2 and size == ZIPERTO_SIZE:
            if checksum(path, check, progress) == ZIPERTO_SHA256:
                raise KnownDLC('Esta versão possui problemas nos conteúdos adicionais e não é recomendada para utilização com nossa tradução.')
        if path.suffix.lower() not in EXTENSIONS[index]:
            raise ValueError(f'Selecione um arquivo no formato {" ou ".join(EXTENSIONS[index])}.')
        if size == SIZES[index] and checksum(path, check, progress) == manifest['originais'][MEMBERS[index]]:
            return
    except OSError as exc:
        raise ValueError('Não foi possível ler o arquivo. Confira se ele existe e se pode ser aberto.') from exc
    raise ValueError((
        'Use o cartucho original japonês de Metal Max 4, antes de aplicar qualquer tradução.',
        'Use o CIA original da atualização japonesa 1.1. O arquivo selecionado difere da edição compatível.',
        'Use o CIA da DLC japonesa Archive de 532 conteúdos. O arquivo selecionado difere da edição compatível.',
    )[index])


def read_package(package_dir):
    package = package_dir / ARCHIVE
    if not package.is_file() or package.stat().st_size > 8 << 20:
        raise ValueError('Os recursos da tradução estão ausentes. Obtenha novamente o instalador completo.')
    data = package.read_bytes()
    if sha256(data).hexdigest() != ARCHIVE_SHA256:
        raise ValueError('Os recursos da tradução estão incompletos ou foram modificados. Obtenha novamente o instalador.')
    with ZipFile(BytesIO(data)) as archive:
        return json.loads(archive.read('manifesto.json')), data


def extract_package(data, manifest, output, check):
    with ZipFile(BytesIO(data)) as archive:
        names = list(manifest['camadas']) + [row['delta'] for row in manifest['update_recursos'].values()]
        for name in names:
            check()
            path = output.joinpath(*layer_path(name))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as file:
                file.write(archive.read(name))


def check_output(destination, manifest, check, progress):
    game = destination / GAME
    expected = manifest['bcci_ptbr']
    if not game.is_file() or game.stat().st_size != expected['bytes'] or checksum(game, check, progress) != expected['sha256']:
        raise ValueError('Não foi encontrado um jogo traduzido compatível nessa pasta. Escolha um novo destino.')
    profile = destination / 'user'
    translations = {profile.joinpath(*layer_path(name)): digest for name, digest in manifest['camadas'].items()}
    romfs = profile / 'load/mods/00040000000AFD00/romfs'
    translations.update({romfs.joinpath(*layer_path(name)): row['destino']
                         for name, row in manifest['update_recursos'].items()})
    code = profile / CODE_LAYER
    code_digest = translations.pop(code)
    if any(not path.is_file() or checksum(path, check) != digest for path, digest in translations.items()):
        raise ValueError('A pasta existente não contém todos os recursos de tradução esperados. Escolha um novo destino.')
    code_paths = [code]
    portable = destination / AZAHAR_EXE
    if (destination / 'Azahar').exists():
        if not portable.is_file() or checksum(portable, check) != AZAHAR_EXE_SHA256:
            raise ValueError('O Azahar existente difere da instalação portátil compatível.')
        code_paths.append(portable.parent / 'user' / CODE_LAYER)
    pending = []
    for path in code_paths:
        if not path.is_file() or path.resolve() != path:
            raise ValueError('A camada de código esperada não está disponível no perfil selecionado.')
        digest = checksum(path, check)
        if digest == CODE_SHA256_V1:
            pending.append(path)
        elif digest != code_digest:
            raise ValueError('A camada de código do perfil foi modificada. Use uma instalação oficial em uma pasta nova.')
    return pending


def update_code_layers(paths, data, expected, check, emit):
    if not paths:
        return
    emit('Atualizando a camada de mensagens...')
    with ZipFile(BytesIO(data)) as archive:
        replacement = archive.read(CODE_LAYER)
    if sha256(replacement).hexdigest() != expected:
        raise ValueError('A correção das mensagens diverge do pacote esperado.')
    for path in paths:
        with TemporaryDirectory(dir=path.parent, prefix='.mm4-') as directory:
            staged = Path(directory) / path.name
            staged.write_bytes(replacement)
            digest = checksum(path, check)
            if digest == CODE_SHA256_V1:
                staged.replace(path)
            elif digest != expected:
                raise ValueError('A camada de código mudou durante a atualização. Confira o perfil.')


def prepare_profile(stage):
    profile = stage / 'user'
    config = profile / 'config'
    config.mkdir(parents=True)
    (config / 'qt-config.ini').write_text(
        '[UI]\ncheck_for_update_on_start=false\ncheck_for_update_on_start\\default=false\n'
        '[Miscellaneous]\nlog_filter=*:Info Service.AM:Debug Service.FS:Debug Loader:Debug\n'
        'log_filter\\default=false\n', encoding='ascii')
    return profile


def prepare_delivery(stage, package_dir, rom, *, base=False):
    try:
        icon = rom_icon(rom)
    except (OSError, ValueError):
        icon = APP_ICON.read_bytes()
    (stage / ICON).write_bytes(icon)
    write_instructions(stage, base=base)
    if (notices := package_dir / 'licencas').is_dir():
        copytree(notices, stage / 'licencas')


def build_game(package_dir, files, destination, manifest, data, check, emit, progress):
    patch = package_dir / manifest['patch']['nome']
    if not patch.is_file():
        raise ValueError('O instalador está incompleto. Obtenha novamente o pacote da tradução.')
    source, translated = manifest['bcci_jp'], manifest['bcci_ptbr']
    if disk_usage(destination.parent).free < translated['bytes'] + (512 << 20):
        raise ValueError('Espaço insuficiente no destino. Libere pelo menos 1,6 GB para o jogo e seus recursos.')
    with TemporaryDirectory(dir=destination.parent, prefix='.mm4-bcci-') as temp:
        scratch = Path(temp)
        package = scratch / 'patches'
        extract_package(data, manifest, package, check)
        stage = scratch / 'resultado'
        stage.mkdir()
        emit('Verificando arquivos originais...')
        total, done = sum(SIZES), 0
        for i, (path, size) in enumerate(zip(files, SIZES, strict=True)):
            validate_file(i, path, manifest, check, lambda n: progress(done + n, total))
            done += size
        emit('Montando os componentes do jogo...')
        with Bundle(files) as original, patch.open('rb') as delta:
            if fingerprint(original, check=check, progress=lambda n: progress(n, source['bytes'])) != (
                    source['sha256'], source['crc32']):
                raise ValueError('A montagem do jogo japonês divergiu da base esperada. Confira os três arquivos originais.')
            emit('Verificando a integridade do pacote de tradução...')
            patch_size = patch.stat().st_size
            if fingerprint(delta, check=check, progress=lambda n: progress(n, patch_size))[0] != manifest['patch']['sha256']:
                raise ValueError('O pacote de tradução diverge da versão esperada. Obtenha novamente o instalador.')
            emit('Aplicando a tradução...')
            delta.seek(0)
            with (stage / GAME).open('xb') as output:
                result = apply(delta, original, source['bytes'], source['crc32'], output, translated['bytes'],
                               check=check, progress=lambda n: progress(n, translated['bytes']))
            emit('Verificando a integridade do jogo traduzido...')
            if result != translated['sha256'] or checksum(
                    stage / GAME, check, lambda n: progress(n, translated['bytes'])) != translated['sha256']:
                raise ValueError('O jogo traduzido diverge do SHA-256 esperado.')
            profile = prepare_profile(stage)
            layers(manifest, profile, original, package, check=check)
        prepare_delivery(stage, package_dir, files[0])
        check()
        stage.rename(destination)


def verify_base(destination, check, progress):
    game = destination / base_setup.GAME
    expected = base_setup.specification()['saida']
    if (not game.is_file() or game.stat().st_size != expected['bytes']
            or checksum(game, check, lambda n: progress(n, expected['bytes'])) != expected['sha256']):
        raise ValueError('Não foi encontrado o jogo base traduzido nessa pasta.')


def build_base(package_dir, rom, destination, manifest, check, emit, progress):
    needed = base_setup.specification()['saida']['bytes']
    if disk_usage(destination.parent).free < needed + (32 << 20):
        raise ValueError('Espaço insuficiente. Libere pelo menos 1,1 GB para o jogo base.')
    with TemporaryDirectory(dir=destination.parent, prefix='.mm4-base-') as temp:
        stage = Path(temp) / 'resultado'
        stage.mkdir()
        base_setup.apply_rom(package_dir, rom, stage / base_setup.GAME, manifest, check, emit, progress)
        emit('Verificando a integridade do jogo traduzido...')
        verify_base(stage, check, progress)
        prepare_profile(stage)
        prepare_delivery(stage, package_dir, rom, base=True)
        check()
        stage.rename(destination)


def write_instructions(folder, *, base=False):
    if base:
        (folder / 'LEIA-ME.txt').write_text(
            f'Metal Max 4 - PT-BR v{PUBLIC_VERSION} | Jogo base\n\n'
            f'Abra {base_setup.GAME} no Azahar em um perfil sem Update 1.1 e DLC do Metal Max 4.\n'
            'Se você escolheu instalar o Azahar com o jogo, use o atalho Metal Max 4 - PT-BR (Base).\n'
            'Os saves desse perfil portátil ficam na pasta user ao lado de azahar.exe, dentro de Azahar.\n',
            encoding='utf-8')
        return
    loads = 'A tradução do Update e da DLC está em user/load/mods. Copie essas duas pastas de Title ID para load/mods na pasta de dados do Azahar da plataforma, mantendo romfs, exefs e romfs_ext. Preserve seus mods existentes e confira conflitos.\n'
    (folder / 'LEIA-ME.txt').write_text(
        f'Metal Max 4 - PT-BR v{PUBLIC_VERSION}\n\n'
        f'Jogo: {GAME}\n'
        'Requisito: Azahar 2127.0 ou superior com suporte a BCCI. No Windows, foi validado com o Azahar 2127.0.1.\n\n'
        'Windows, instalação completa: abra o atalho Metal Max 4 — PT-BR na área de trabalho. '
        'O perfil e os saves ficam na pasta user ao lado do azahar.exe dentro de Azahar.\n\n'
        'Windows, modo portátil manual: coloque os arquivos de uma distribuição portátil do Azahar nesta pasta, '
        f'ao lado da pasta user, e abra {GAME} pelo menu Arquivo.\n\n'
        f'Azahar existente ou outra plataforma: transfira o BCCI e os recursos de tradução. {loads}'
        'A instalação e o carregamento das camadas em outras plataformas ainda dependem de validação.\n',
        encoding='utf-8')


def install(package_dir, files, destination, *, base=False, full=False, resume=False, desktop=None, emit=noop,
            progress=noop, cancelled=lambda: False):
    def check():
        if cancelled():
            raise Cancelled('Operação cancelada.')

    destination = destination.resolve()
    check()
    manifest, data = read_package(package_dir)
    if resume:
        emit('Verificando o jogo traduzido já gerado...')
        if base:
            verify_base(destination, check, progress)
        else:
            pending = check_output(destination, manifest, check, lambda n: progress(n, manifest['bcci_ptbr']['bytes']))
            update_code_layers(pending, data, manifest['camadas'][CODE_LAYER], check, emit)
    else:
        if destination.exists() or not destination.parent.is_dir():
            raise ValueError('Escolha uma pasta nova dentro de um local existente.')
        if base:
            if len(files) != 1:
                raise ValueError('Selecione somente a ROM japonesa para o jogo base.')
            build_base(package_dir, files[0], destination, manifest, check, emit, progress)
        else:
            if len(files) != 3:
                raise ValueError('Selecione os três arquivos originais.')
            build_game(package_dir, files, destination, manifest, data, check, emit, progress)
    if not full:
        return destination, None, None
    check()
    if not (destination / 'Azahar').exists():
        if disk_usage(destination).free < 350 << 20:
            raise ValueError('O jogo foi salvo. Libere 350 MB no destino para baixar e extrair o Azahar.')
        emit('Consultando a versão oficial do Azahar...')
        fetch_portable(destination / 'Azahar', False, check, progress,
                       lambda _, message: emit(message), pinned_tag=PUBLIC_TAG,
                       pinned_digest=PUBLIC_SHA256, variant='mxe', profile_source=destination / 'user')
    executable = destination / AZAHAR_EXE
    if not executable.is_file() or checksum(executable, check) != AZAHAR_EXE_SHA256:
        raise ValueError('A pasta Azahar existente difere da versão oficial esperada. Preserve seus saves e utilize uma nova pasta.')
    check()
    emit('Criando o atalho...')
    icon = destination / ICON
    if not icon.is_file():
        icon.write_bytes(APP_ICON.read_bytes())
    desktop = desktop if desktop is not None else desktop_path()
    if base:
        shortcut = write_shortcut(desktop, executable, destination / base_setup.GAME, icon, name=base_setup.LINK)
    else:
        shortcut = write_shortcut(desktop, executable, destination / GAME, icon)
    return destination, executable, shortcut
