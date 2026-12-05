import tempfile
import unittest
from pathlib import Path

from inspect_drive import SENSORS, inspect_drive, timestamp_ns


class DriveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.date = Path(temp.name)
        self.drive = self.date / '2011_09_26_drive_0005_sync'
        self.date.joinpath('calib_cam_to_cam.txt').write_text(
            'R_rect_00: ' + ' '.join(['1'] * 9) + '\n' + ''.join(
                f'P_rect_{i:02}: ' + ' '.join(['1'] * 12) + '\n' for i in range(4)))
        for name in ('calib_velo_to_cam.txt', 'calib_imu_to_velo.txt'):
            self.date.joinpath(name).write_text('R: ' + ' '.join(['1'] * 9) + '\nT: 0 0 0\n')
        for name, suffix in SENSORS.items():
            data = self.drive / name / 'data'
            data.mkdir(parents=True)
            (data.parent / 'timestamps.txt').write_text(
                '2011-09-26 13:02:45.000000001\n2011-09-26 13:02:45.100000001\n')
            for i in range(2):
                content = {'.png': b'\x89PNG\r\n\x1a\n', '.bin': bytes(16), '.txt': b'0 ' * 30}[suffix]
                (data / f'{i:010}{suffix}').write_bytes(content)

    def test_nanosecond_timestamp(self):
        self.assertEqual(timestamp_ns('2011-09-26 13:02:45.000000002') -
                         timestamp_ns('2011-09-26 13:02:45.000000001'), 1)

    def test_complete_recording(self):
        report = inspect_drive(self.drive)
        self.assertEqual(report['frames'], 2)
        self.assertEqual(report['sensors']['oxts']['median_period_ms'], 100.0)
        self.assertEqual(report['sensors']['velodyne_points']['max_absolute_offset_to_image_02_ms'], 0.0)

    def test_truncated_cloud(self):
        (self.drive / 'velodyne_points/data/0000000000.bin').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'reflectance'):
            inspect_drive(self.drive)

    def test_missing_frame(self):
        (self.drive / 'image_00/data/0000000001.png').unlink()
        with self.assertRaisesRegex(ValueError, 'count mismatch'):
            inspect_drive(self.drive)

    def test_nonmonotonic_timestamps(self):
        path = self.drive / 'oxts/timestamps.txt'
        path.write_text('2011-09-26 13:02:45.000000002\n2011-09-26 13:02:45.000000001\n')
        with self.assertRaisesRegex(ValueError, 'strictly'):
            inspect_drive(self.drive)

    def test_missing_calibration_field(self):
        self.date.joinpath('calib_imu_to_velo.txt').write_text('T: 0 0 0\n')
        with self.assertRaisesRegex(ValueError, 'calib_imu_to_velo.txt:R'):
            inspect_drive(self.drive)


if __name__ == '__main__':
    unittest.main()
