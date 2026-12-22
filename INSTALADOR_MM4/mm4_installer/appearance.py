"""Paleta e área de trabalho das interfaces do instalador."""

import ctypes
from ctypes.wintypes import RECT
import os

WHITE, BG, PANEL = '#FFFFFF', '#EEF3F7', '#F6F8FB'
NAVY, BLUE, TEAL, PURPLE = '#142A42', '#1C5191', '#006C6A', '#6342A4'
MUTED, BORDER = '#475B70', '#B3C2D0'
OK, ERROR, WARNING = '#146B3C', '#AD2635', '#914B15'


def work_area(root):
    if os.name == 'nt':
        rect = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(rect), 0):
            return rect.left, rect.top, rect.right, rect.bottom
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()
