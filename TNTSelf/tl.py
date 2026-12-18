"""Small stand-ins for the few Telethon ``types`` that plugins still use as plain data.

``compat.send_file`` understands the attribute classes below, so plugin code that builds
``attributes=[DocumentAttributeVideo(...)]`` keeps working on Kurigram.
"""
from __future__ import annotations


class _Data:
    def __init__(self, *args, **kwargs):
        names = getattr(self, "_fields", ())
        for name, value in zip(names, args):
            setattr(self, name, value)
        for name in names:
            if not hasattr(self, name):
                setattr(self, name, None)
        for name, value in kwargs.items():
            setattr(self, name, value)


class DocumentAttributeVideo(_Data):
    _fields = ("duration", "w", "h", "round_message", "supports_streaming")


class DocumentAttributeAudio(_Data):
    _fields = ("duration", "voice", "title", "performer", "waveform")


class DocumentAttributeFilename(_Data):
    _fields = ("file_name",)


class DocumentAttributeAnimated(_Data):
    _fields = ()


class InputMediaDice(_Data):
    _fields = ("emoji",)
