"""Leitura do delta MM4DELTA1 do aplicador R32, com cancelamento."""
from hashlib import sha256
from struct import unpack

BLOCK = 1 << 20
MAGIC = b'MM4DELTA1\0'


def read_exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError('Arquivo ou delta truncado.')
    return data


def stream_hash(stream, check, consume=lambda _: None):
    digest = sha256()
    for data in iter(lambda: stream.read(BLOCK), b''):
        check()
        digest.update(data)
        consume(len(data))
    return digest.hexdigest()


def apply_delta(delta, source, expected_size, output, check, consume):
    if read_exact(delta, len(MAGIC)) != MAGIC:
        raise ValueError('Formato de delta desconhecido.')
    source_size = source.seek(0, 2)
    result = sha256()
    written = 0
    while operation := delta.read(1):
        check()
        length, = unpack('<Q', read_exact(delta, 8))
        if not 0 < length <= expected_size - written:
            raise ValueError('Tamanho de bloco inválido.')
        if operation == b'\x00':
            offset, = unpack('<Q', read_exact(delta, 8))
            if offset + length > source_size:
                raise ValueError('Cópia excede o arquivo de origem.')
            source.seek(offset)
            stream = source
        elif operation == b'\x01':
            stream = delta
        else:
            raise ValueError('Operação de delta desconhecida.')
        written += length
        while length:
            check()
            block = read_exact(stream, min(length, BLOCK))
            result.update(block)
            output.write(block)
            consume(len(block))
            length -= len(block)
    if written != expected_size:
        raise ValueError('Tamanho resultante divergente.')
    return result.hexdigest()
