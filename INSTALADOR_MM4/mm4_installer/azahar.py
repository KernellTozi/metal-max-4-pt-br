"""Download oficial e montagem de um diretório portátil novo."""
import json
import re
import shutil
import stat
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import ZipFile

from .bundle import BCCI_NAME
from .patch import BLOCK

API = 'https://api.github.com/repos/azahar-emu/azahar/releases'
ASSETS = 'https://github.com/azahar-emu/azahar/releases/download/'
REFERENCE_TAG = '2127.1.1'
STABLE = re.compile(r'\d+\.\d+(?:\.\d+)?')
PUBLIC_TAG = '2127.0.1'
PUBLIC_SHA256 = 'b88fbd1ed4265e9e56da8dd1f46b815bb5d569f1ee1955d853635389f6be0680'
TRUSTED_HOSTS = {'github.com','api.github.com','release-assets.githubusercontent.com',
                 'objects.githubusercontent.com'}


def official_url(url):
    parts=urlsplit(url)
    return parts.scheme=='https' and parts.netloc.lower() in TRUSTED_HOSTS and not parts.username


class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not official_url(newurl):
            raise ValueError('Redirecionamento fora da infraestrutura oficial do GitHub.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def request(url):
    if not official_url(url):
        raise ValueError('Endereço fora da infraestrutura oficial do GitHub.')
    opener=build_opener(OfficialRedirect())
    return opener.open(Request(url,headers={'User-Agent':'MetalMax4-PTBR-Installer/1.0'}),timeout=25)


def windows_asset(release, variant='msvc'):
    tag=release.get('tag_name','')
    if release.get('prerelease') or release.get('draft') or not STABLE.fullmatch(tag):
        raise ValueError('A resposta não corresponde a uma versão estável do Azahar.')
    if tuple(map(int,tag.split('.'))) < (2127,0):
        raise ValueError('A versão é anterior ao suporte de ROM Bundles.')
    filename=f'azahar-windows-{variant}-{tag}.zip'
    matches=[a for a in release.get('assets',[]) if a.get('name')==filename]
    if len(matches)!=1 or matches[0].get('browser_download_url')!=ASSETS+tag+'/'+filename:
        raise ValueError('Pacote oficial portátil Windows x64 não encontrado.')
    asset=matches[0]
    if not 0 < asset.get('size',0) <= 512*BLOCK:
        raise ValueError('Tamanho inesperado no pacote do Azahar.')
    checksum=asset.get('digest')
    if checksum is not None and not re.fullmatch(r'sha256:[0-9a-f]{64}',checksum):
        raise ValueError('SHA-256 do Azahar em formato desconhecido.')
    return tag,asset


def extract_windows(package, target, check):
    with ZipFile(package) as archive:
        files=set()
        total=0
        for row in archive.infolist():
            check()
            path=PurePosixPath(row.filename)
            if (not path.parts or path.is_absolute() or '\\' in row.filename or ':' in row.filename or
                    any(p in ('.','..') or p.endswith(('.', ' ')) or
                        re.fullmatch(r'(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])',p.split('.')[0])
                        for p in path.parts) or stat.S_ISLNK(row.external_attr>>16)):
                raise ValueError('Arquivo inseguro no pacote do Azahar.')
            key='/'.join(path.parts).casefold()
            if key in files:
                raise ValueError('Nomes duplicados no pacote do Azahar.')
            files.add(key)
            total+=row.file_size
            if total>2*1024*BLOCK:
                raise ValueError('Tamanho descompactado excessivo.')
            output=target.joinpath(*path.parts)
            if row.is_dir():
                output.mkdir(parents=True,exist_ok=True)
            else:
                output.parent.mkdir(parents=True,exist_ok=True)
                with archive.open(row) as source, output.open('xb') as dest:
                    for data in iter(lambda: source.read(BLOCK),b''):
                        check()
                        dest.write(data)
    matches=list(target.rglob('azahar.exe'))
    if len(matches)!=1:
        raise ValueError('Executável portátil do Azahar não encontrado.')
    exe=matches[0]
    user=exe.parent/'user'
    user.mkdir(exist_ok=False)
    ini=user/'config/qt-config.ini'
    ini.parent.mkdir()
    ini.write_text('[Miscellaneous]\ncheck_for_update_on_start=false\n'
                   'check_for_update_on_start\\default=false\n',encoding='utf-8')
    return exe


def fetch_portable(destination, stable, check, progress, emit=lambda *_: None, *,
                   pinned_tag=None, pinned_digest=None, variant='msvc', profile_source=None):
    """Baixa o executável oficial e prepara apenas um perfil novo."""
    if destination.exists():
        raise ValueError('O destino do Azahar já existe.')
    try:
        endpoint='/tags/'+pinned_tag if pinned_tag else ('/latest' if stable else '/tags/'+REFERENCE_TAG)
        with request(API+endpoint) as response:
            release=json.loads(response.read(2*BLOCK+1))
        tag,asset=windows_asset(release, variant)
        if pinned_tag and (tag != pinned_tag or asset.get('digest') != 'sha256:'+pinned_digest):
            raise ValueError('O pacote do Azahar diverge do SHA-256 oficial da versão de referência.')
        with TemporaryDirectory(dir=destination.parent,prefix='.mm4-azahar-') as scratch:
            stage=Path(scratch)
            package,digest=stage/'azahar.zip',sha256()
            received=0
            emit('indeterminate', 'Baixando o Azahar...')
            with request(asset['browser_download_url']) as response, package.open('xb') as out:
                for chunk in iter(lambda:response.read(BLOCK),b''):
                    check()
                    received+=len(chunk)
                    if received>asset['size']:
                        raise ValueError('O download excedeu o tamanho anunciado.')
                    out.write(chunk)
                    digest.update(chunk)
                    progress(received,asset['size'])
            emit('indeterminate', 'Verificando a integridade dos arquivos do Azahar...')
            if received!=asset['size'] or (asset.get('digest') and asset['digest']!='sha256:'+digest.hexdigest()):
                raise ValueError('Download incompleto ou SHA-256 divergente.')
            emit('indeterminate', 'Configurando o emulador...')
            exe=extract_windows(package,stage/'portable',check)
            if profile_source is not None:
                shutil.copytree(profile_source, exe.parent/'user', dirs_exist_ok=True)
            relative=exe.relative_to(stage/'portable')
            check()
            (stage/'portable').rename(destination)
        return destination/relative,tag
    except (URLError, HTTPException, TimeoutError) as exc:
        raise ValueError(f'Falha de conexão com o GitHub oficial: {exc}') from exc


def prepare_azahar(destination, stable, bundle, check, progress, emit=lambda *_: None):
    """Configuração para uso pelo instalador após validar o bundle."""
    if not bundle.is_file() or bundle.suffix.lower()!='.bcci':
        raise ValueError('A configuração automática requer um bundle BCCI validado.')
    return fetch_portable(destination,stable,check,progress,emit)


def write_launcher(stage, exe):
    relative = exe.relative_to(stage)
    if any(not re.fullmatch(r'[a-zA-Z0-9_. -]+', part) for part in relative.parts):
        raise ValueError('Caminho inesperado para o executável oficial do Azahar.')
    (stage / 'Jogar_Metal_Max_4.cmd').write_text(
        f'@echo off\nstart "" /D "%~dp0{relative.parent}" "%~dp0{relative}" -w "%~dp0{BCCI_NAME}"\n',
        encoding='ascii',
    )
