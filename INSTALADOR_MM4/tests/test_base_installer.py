from io import BytesIO
import unittest

from mm4_bcci_patch import Writer
from mm4_installer.base_setup import cart_blocks, corrected_blocks


class BaseProjectionTests(unittest.TestCase):
    def project(self, actions):
        patch = BytesIO()
        rows = {'bcci_jp': {'bytes': 540}, 'bcci_ptbr': {'bytes': 540}}
        writer = Writer(patch, 540, 540)
        writer.copy(0, 512)
        actions(writer)
        writer.finish(0, 0)
        patch.seek(0)
        return list(cart_blocks(patch, BytesIO(b'abcdefghij'), rows, 10))

    def test_copies_only_the_cartridge_and_applies_a_cross_chunk_edit(self):
        def actions(writer):
            writer.copy(516, 4)
            writer.literal(BytesIO(b'XY'), 2)
            writer.copy(512, 4)
            writer.copy(522, 18)

        blocks = self.project(actions)
        change = {'offset': 3, 'antes': b'hXYa'.hex(), 'depois': b'0123'.hex()}
        self.assertEqual(b''.join(corrected_blocks(blocks, [change])), b'efg0123bcd')

    def test_rejects_source_copy_into_update(self):
        with self.assertRaisesRegex(ValueError, 'fora do cartucho'):
            self.project(lambda writer: writer.copy(522, 10))

    def test_rejects_operation_covering_cart_and_update(self):
        with self.assertRaisesRegex(ValueError, 'operação incompatível'):
            self.project(lambda writer: writer.copy(512, 11))

    def test_rejects_unexpected_input_to_correction(self):
        change = {'offset': 0, 'antes': b'X'.hex(), 'depois': b'Y'.hex()}
        with self.assertRaisesRegex(ValueError, 'diverge'):
            list(corrected_blocks([(0, b'a')], [change]))
