import argparse
import json
import math
import re
import statistics
from datetime import datetime
from pathlib import Path


SENSORS = {
    'image_00': '.png', 'image_01': '.png', 'image_02': '.png', 'image_03': '.png',
    'velodyne_points': '.bin', 'oxts': '.txt',
}
STAMP = re.compile(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\.(\d{1,9})')
EPOCH = datetime(1970, 1, 1)


def timestamp_ns(value: str) -> int:
    match = STAMP.fullmatch(value.strip())
    if match is None:
        raise ValueError(f'Invalid KITTI timestamp: {value!r}')
    dt = datetime.strptime(match[1], '%Y-%m-%d %H:%M:%S') - EPOCH
    return (dt.days * 86400 + dt.seconds) * 1_000_000_000 + int(match[2].ljust(9, '0'))


def finite_fields(values: list[str], count: int, name: str) -> None:
    if len(values) != count or not all(math.isfinite(float(x)) for x in values):
        raise ValueError(f'{name}: expected {count} finite numeric values')


def check_calibration(directory: Path) -> None:
    required = {
        'calib_cam_to_cam.txt': {'R_rect_00': 9, **{f'P_rect_{i:02}': 12 for i in range(4)}},
        'calib_velo_to_cam.txt': {'R': 9, 'T': 3},
        'calib_imu_to_velo.txt': {'R': 9, 'T': 3},
    }
    for filename, fields in required.items():
        source = directory / filename
        entries = {}
        for line in source.read_text(encoding='ascii').splitlines():
            if ':' in line:
                key, value = line.split(':', 1)
                if key in fields:
                    if key in entries:
                        raise ValueError(f'{filename}: duplicate {key}')
                    entries[key] = value.split()
        for key, count in fields.items():
            finite_fields(entries.get(key, []), count, f'{filename}:{key}')


def check_record(path: Path, suffix: str) -> None:
    if suffix == '.bin':
        size = path.stat().st_size
        if size == 0 or size % 16:
            raise ValueError(f'{path}: expected nonempty float32 x/y/z/reflectance records')
    elif suffix == '.png':
        with path.open('rb') as stream:
            if stream.read(8) != b'\x89PNG\r\n\x1a\n':
                raise ValueError(f'{path}: invalid PNG signature')
    else:
        finite_fields(path.read_text(encoding='ascii').split(), 30, str(path))


def read_stream(drive: Path, name: str, suffix: str) -> tuple[list[int], list[int]]:
    sensor = drive / name
    times = [timestamp_ns(line) for line in (sensor / 'timestamps.txt').read_text(encoding='ascii').splitlines()]
    files = sorted((sensor / 'data').glob(f'*{suffix}'))
    indices = []
    for path in files:
        if not re.fullmatch(r'\d{10}', path.stem) or not path.is_file():
            raise ValueError(f'Unexpected frame name: {path}')
        indices.append(int(path.stem))
        check_record(path, suffix)
    if not times or len(times) != len(indices) or indices != list(range(len(indices))):
        raise ValueError(f'{name}: frame numbering or timestamp count mismatch')
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError(f'{name}: timestamps must increase strictly')
    return indices, times


def inspect_drive(drive: Path, calibration: Path | None = None) -> dict:
    if not re.fullmatch(r'\d{4}_\d{2}_\d{2}_drive_\d{4}_sync', drive.name):
        raise ValueError('Expected a synchronized KITTI raw drive directory ending in _sync')
    check_calibration(calibration if calibration is not None else drive.parent)
    streams = {name: read_stream(drive, name, suffix) for name, suffix in SENSORS.items()}
    reference_indices, reference = streams['image_02']
    report = {}
    for name, (indices, times) in streams.items():
        if indices != reference_indices:
            raise ValueError(f'{name}: frame indices differ from image_02')
        intervals = [(b - a) / 1e6 for a, b in zip(times, times[1:])]
        offsets = [(t - r) / 1e6 for t, r in zip(times, reference)]
        report[name] = {
            'frames': len(times), 'median_period_ms': statistics.median(intervals) if intervals else None,
            'median_offset_to_image_02_ms': statistics.median(offsets),
            'max_absolute_offset_to_image_02_ms': max(abs(x) for x in offsets),
        }
    return {'drive': drive.name, 'frames': len(reference), 'reference': 'image_02', 'sensors': report}


def main() -> None:
    parser = argparse.ArgumentParser(description='Inspect a complete synchronized KITTI raw recording before use.')
    parser.add_argument('drive', type=Path)
    parser.add_argument('--calibration-dir', type=Path)
    args = parser.parse_args()
    try:
        report = inspect_drive(args.drive, args.calibration_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
