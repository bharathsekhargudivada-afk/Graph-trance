import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

import numpy as np

FILENAME_RE = re.compile(r'^(?P<user_id>[0-9a-f]{8})_(?P<date>\d{8})\.csv$', re.IGNORECASE)


@dataclass
class ParsedFilename:
    user_id: str
    session_date: date


def parse_filename(filename: str) -> ParsedFilename:
    match = FILENAME_RE.match(Path(filename).name)
    if not match:
        raise ValueError(f'Invalid CSV filename format: {filename}')
    user_id = match.group('user_id').lower()
    date_str = match.group('date')
    session_date = datetime.strptime(date_str, '%Y%m%d').date()
    return ParsedFilename(user_id=user_id, session_date=session_date)


def parse_csv_file(file_path: str | Path) -> Iterator[np.ndarray]:
    """Yield 32x32 int arrays from a sensor CSV file."""
    path = Path(file_path)
    buffer: list[list[int]] = []

    with path.open('r', encoding='utf-8') as handle:
        for line_no, line in enumerate(handle, start=1):
            parts = line.strip().split(',')
            if len(parts) != 32:
                raise ValueError(f'{path.name} line {line_no}: expected 32 columns, got {len(parts)}')
            row = [int(x) for x in parts]
            buffer.append(row)
            if len(buffer) == 32:
                yield np.array(buffer, dtype=np.int32)
                buffer = []

    if buffer:
        raise ValueError(f'{path.name}: incomplete frame at end of file ({len(buffer)} rows)')
