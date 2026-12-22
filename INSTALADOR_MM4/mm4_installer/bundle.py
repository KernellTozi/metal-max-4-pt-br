"""Empacotamento BCCI conforme a especificação do Azahar PR 2369."""
from contextlib import closing
from pathlib import Path
from tarfile import TarInfo, USTAR_FORMAT, open as tar_open
from tempfile import TemporaryDirectory

from .patch import stream_hash

BCCI_NAME = 'Metal Max 4 PT-BR.bcci'
MEMBER_NAMES = ('Metal Max 4 PT-BR.cci', 'Update 1.1 PT-BR.cia', 'DLC PT-BR.cia')


class CheckedReader:
    def __init__(self, source, check):
        self.source = source
        self.check = check

    def read(self, size):
        self.check()
        return self.source.read(size)


def create_bcci(target, rom, update_cia, dlc_cia, hashes, check):
    """Agrupa o cartucho e os CIAs opcionais previamente verificados."""
    inputs = {name: path for name, path in zip(MEMBER_NAMES, (rom, update_cia, dlc_cia))
              if path is not None}
    for name,path in inputs.items():
        allowed = {'.3ds','.cci'} if name.endswith('.cci') else {'.cia'}
        if Path(path).suffix.lower() not in allowed:
            raise ValueError('O bundle exige um CCI e aceita somente CIAs compatíveis como adicionais.')
        with path.open('rb') as stream:
            if stream_hash(stream,check)!=hashes[name]:
                raise ValueError(f'Entrada do bundle divergente: {name}')
    with TemporaryDirectory(dir=target.parent,prefix='.mm4-bcci-') as scratch:
        pending=Path(scratch)/target.name
        with pending.open('xb') as file, tar_open(fileobj=file,mode='w',format=USTAR_FORMAT) as archive:
            for name,path in inputs.items():
                header=TarInfo(name)
                header.size=path.stat().st_size
                with path.open('rb') as stream:
                    archive.addfile(header,CheckedReader(stream,check))
        with tar_open(pending,'r:') as archive:
            if archive.getnames()!=list(inputs):
                raise ValueError('Índice BCCI divergente.')
            for name in inputs:
                with closing(archive.extractfile(name)) as file:
                    if stream_hash(file,check)!=hashes[name]:
                        raise ValueError(f'Entrada alterada no bundle: {name}')
        check()
        if target.exists():
            raise ValueError('O bundle de destino já existe.')
        pending.rename(target)
