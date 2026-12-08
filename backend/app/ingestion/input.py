"""Read-only access to the primary XML in an expanded Apple Health export."""

import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO


# shortcut: 2 GiB ceiling from the current export scale, revisit after the T002 benchmark.
MAX_XML_BYTES = 2 * 1024**3


class ExportInputError(ValueError):
    """The selected input does not meet the export contract."""


def _signature(info: os.stat_result) -> tuple[int, int, int, int]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


@contextmanager
def open_export_xml(inbox: Path, folder: Path) -> Iterator[BinaryIO]:
    """Yield the primary XML and check that the open file and path stay stable."""
    inbox = inbox.resolve(strict=True)
    selected = folder.resolve(strict=True)
    if selected == inbox or not selected.is_relative_to(inbox):
        raise ExportInputError("Choose an export folder inside the Apple Health inbox.")

    path = selected / "export.xml"
    if path.resolve(strict=True) != path:
        raise ExportInputError("The primary XML must be directly inside the selected folder.")
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_XML_BYTES:
        raise ExportInputError("The primary XML must be a nonempty regular file of at most 2 GiB.")

    original = _signature(info)
    with path.open("rb") as source:
        if _signature(os.fstat(source.fileno())) != original:
            raise ExportInputError("The primary XML changed before reading.")
        yield source
        if (
            _signature(os.fstat(source.fileno())) != original
            or folder.resolve(strict=True) != selected
            or path.resolve(strict=True) != path
            or _signature(path.stat()) != original
        ):
            raise ExportInputError("The primary XML changed during reading.")
