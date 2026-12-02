import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from frontpanel import (
    checksum,
    discover_disks,
    frame,
    parse_bay_map,
    resolve_devname,
    status_line,
    DiskState,
    TrueNASClient,
)


class FrontPanelTests(unittest.TestCase):
    def test_lcd_frame_checksum(self):
        packet = frame(0x13, b"\x01")
        self.assertEqual(packet, bytes.fromhex("f0 01 13 01 05"))
        self.assertEqual(checksum(packet[:-1]), packet[-1])

    def test_bay_map(self):
        result = parse_bay_map("1=/host-dev/sda, 5=/host-dev/sde")
        self.assertEqual(str(result[1]), "/host-dev/sda")
        self.assertEqual(str(result[5]), "/host-dev/sde")

    def test_alert_matching_is_recursive(self):
        alert = {"formatted": "Disk sda SMART failure", "args": {"dev": "sda"}}
        self.assertTrue(TrueNASClient._contains(alert, {"sda"}))
        self.assertFalse(TrueNASClient._contains(alert, {"sdb"}))

    def test_status_line_reports_faulty_bay(self):
        states = [
            DiskState(1, Path("/dev/sda"), False, "ok"),
            DiskState(2, Path("/dev/sdb"), True, "error log"),
        ]
        self.assertEqual(status_line(states), "SMART ERR D2")

    def test_status_line_truncates_cleanly(self):
        states = [
            DiskState(1, Path("/dev/sda"), True, "alert"),
            DiskState(2, Path("/dev/sdb"), True, "alert"),
            DiskState(3, Path("/dev/sdc"), True, "alert"),
        ]
        self.assertEqual(status_line(states), "SMART ERR D1,D2")

    def test_discover_disks_uses_by_path_order(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            by_path = root / "disk" / "by-path"
            by_path.mkdir(parents=True)
            (root / "sde").touch()
            (root / "sdc").touch()
            (by_path / "pci-0000:0a:00.0-ata-1").symlink_to("../../sde")
            (by_path / "pci-0000:09:00.0-ata-1").symlink_to("../../sdc")

            discovered = discover_disks(root)
            self.assertEqual(sorted(discovered.keys()), [2, 9])
            self.assertEqual(resolve_devname(discovered[2]), "sde")
            self.assertEqual(resolve_devname(discovered[9]), "sdc")

    def test_resolve_devname_missing_symlink(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            by_path = Path(tmp) / "disk" / "by-path"
            by_path.mkdir(parents=True)
            missing = by_path / "pci-0000:0a:00.0-ata-2"
            missing.symlink_to("../../sdf")
            self.assertIsNone(resolve_devname(missing))
