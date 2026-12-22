"""BCCI USTAR determinístico e deltas BPS de tradução com validação por hash."""

from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
from struct import pack, unpack
from tarfile import BLOCKSIZE, RECORDSIZE, TarInfo, USTAR_FORMAT
from zlib import crc32


CHUNK = 1 << 20
MEMBERS = ('Metal_Max_4_JP.cci', 'Update_1.1_JP.cia', 'DLC_Archive_JP.cia')


class Bundle:
    """Visão de um TAR, sem gravar uma segunda cópia integral dos originais."""

    def __init__(self, paths):
        self.streams = []
        self.starts = []
        self.size = self.offset = 0
        try:
            for name, path in zip(MEMBERS, paths, strict=True):
                source = path.open('rb')
                length = source.seek(0, 2)
                header = TarInfo(name)
                header.size = length
                self.add(BytesIO(header.tobuf(USTAR_FORMAT)), BLOCKSIZE)
                self.add(source, length)
                self.padding(-length % BLOCKSIZE)
            self.padding(2 * BLOCKSIZE)
            self.padding(-self.size % RECORDSIZE)
        except BaseException:
            self.__exit__()
            raise

    def add(self, stream, length):
        self.starts.append(self.size)
        self.streams.append(stream)
        self.size += length

    def padding(self, length):
        if length:
            self.add(BytesIO(bytes(length)), length)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        for stream in self.streams:
            stream.close()

    def seek(self, offset):
        if not 0 <= offset <= self.size:
            raise ValueError('Posição fora do BCCI de origem.')
        self.offset = offset

    def read(self, length):
        end = min(self.offset + length, self.size)
        result = bytearray()
        while self.offset < end:
            section = bisect_right(self.starts, self.offset) - 1
            limit = self.starts[section + 1] if section + 1 < len(self.starts) else self.size
            stream = self.streams[section]
            stream.seek(self.offset - self.starts[section])
            amount = min(limit, end) - self.offset
            result.extend(exact(stream, amount))
            self.offset += amount
        return result


def exact(stream, length):
    data = stream.read(length)
    if len(data) != length:
        raise ValueError('Arquivo ou patch truncado.')
    return data


def fingerprint(stream, output=None, *, check=lambda: None, progress=lambda _: None):
    digest, crc = sha256(), 0
    processed = 0
    for data in iter(lambda: stream.read(CHUNK), b''):
        check()
        digest.update(data)
        crc = crc32(data, crc)
        if output is not None:
            output.write(data)
        processed += len(data)
        progress(processed)
    return digest.hexdigest(), crc


def number(value):
    result = bytearray()
    while value >= 128:
        result.append(value & 127)
        value = (value >> 7) - 1
    result.append(value | 128)
    return bytes(result)


def read_number(stream):
    result, shift = 0, 1
    for _ in range(10):
        byte = exact(stream, 1)[0]
        result += (byte & 127) * shift
        if byte & 128:
            return result
        shift <<= 7
        result += shift
    raise ValueError('Número BPS fora dos limites.')


class Writer:
    def __init__(self, output, source_size, target_size):
        self.output = output
        self.crc = self.copied = self.position = 0
        self.write(b'BPS1' + number(source_size) + number(target_size) + b'\x80')

    def write(self, data):
        self.output.write(data)
        self.crc = crc32(data, self.crc)

    def copy(self, offset, length):
        if not length:
            return
        if offset == self.position:
            self.write(number((length - 1) << 2))
        else:
            relative = offset - self.copied
            self.write(number(((length - 1) << 2) | 2))
            self.write(number((abs(relative) << 1) | int(relative < 0)))
            self.copied = offset + length
        self.position += length

    def literal(self, stream, length):
        if not length:
            return
        self.write(number(((length - 1) << 2) | 1))
        self.position += length
        while length:
            data = exact(stream, min(length, CHUNK))
            self.write(data)
            length -= len(data)

    def finish(self, source_crc, target_crc):
        self.write(pack('<II', source_crc, target_crc))
        self.output.write(pack('<I', self.crc))


def apply(patch, source, source_size, source_crc, output, expected_size, *,
          check=lambda: None, progress=lambda _: None):
    """Aplica os tipos SourceRead, TargetRead e SourceCopy emitidos pelo gerador."""
    if exact(patch, 4) != b'BPS1' or read_number(patch) != source_size or read_number(patch) != expected_size:
        raise ValueError('Cabeçalho BPS incompatível.')
    if read_number(patch):
        raise ValueError('Metadados BPS inesperados no patch do projeto.')
    digest, target_crc, written, copied = sha256(), 0, 0, 0
    while written < expected_size:
        action = read_number(patch)
        mode, length = action & 3, (action >> 2) + 1
        if length > expected_size - written or mode == 3:
            raise ValueError('Operação BPS fora dos limites.')
        stream = patch
        if mode != 1:
            offset = written
            if mode == 2:
                delta = read_number(patch)
                copied += -(delta >> 1) if delta & 1 else delta >> 1
                offset = copied
                copied += length
            if not 0 <= offset <= source_size - length:
                raise ValueError('Cópia BPS fora da origem.')
            source.seek(offset)
            stream = source
        written += length
        while length:
            check()
            data = exact(stream, min(length, CHUNK))
            digest.update(data)
            target_crc = crc32(data, target_crc)
            output.write(data)
            length -= len(data)
            progress(written - length)
    a, b, _ = unpack('<III', exact(patch, 12))
    if patch.read(1) or a != source_crc or b != target_crc:
        raise ValueError('Checksums BPS da origem ou da saída divergentes.')
    return digest.hexdigest()
