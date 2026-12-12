import gzip
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import premiere_downgrade as pd  # noqa: E402

PROJ = "62ad66dd-0dcd-42da-a660-6d8fbde94876"
MEDIA = "7a5c103e-f3ac-4391-b6b4-7cc3d2f9a7ff"
VS = "a36e4719-3ec6-4a0c-ab11-8b4aab377aa5"
MARKER = "a45508e0-3ff7-4d04-90a7-2e0dfff4c910"


def project(pv, mv, cv, vv, marker=False):
    m = (
        f'\t<Marker ObjectID="9" ClassID="{MARKER}" Version="3">\n\t\t<DVAMarker>{{}}</DVAMarker>\n\t</Marker>\n'
        if marker
        else ""
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" ?>\n<PremiereData Version="3">\n'
        '\t<Project ObjectRef="1"/>\n'
        f'\t<Project ObjectID="1" ClassID="{PROJ}" Version="{pv}">\n\t\t<Node Version="1"/>\n\t</Project>\n'
        f'\t<Media ObjectUID="abc" ClassID="{MEDIA}" Version="{mv}">\n\t\t<Title>Version="99" in text</Title>\n\t</Media>\n'
        f'\t<Clip Version="{cv}">\n\t</Clip>\n'
        f'\t<VideoStream ObjectID="5" ClassID="{VS}" Version="{vv}">\n\t</VideoStream>\n'
        f"{m}</PremiereData>\n"
    ).encode()


NEW = project(46, 31, 19, 24, marker=True)
OLD = project(45, 30, 18, 22)


class DowngradeTests(unittest.TestCase):
    def test_lowers_every_newer_version(self):
        out, rep = pd.downgrade(NEW, OLD)
        self.assertIn(f'ClassID="{PROJ}" Version="45"'.encode(), out)
        self.assertIn(f'ClassID="{MEDIA}" Version="30"'.encode(), out)
        self.assertIn(b'<Clip Version="18">', out)
        self.assertIn(f'ClassID="{VS}" Version="22"'.encode(), out)
        self.assertEqual(rep.source_version, 46)
        self.assertEqual(rep.target_version, 45)

    def test_changes_nothing_else(self):
        out, _ = pd.downgrade(NEW, OLD)
        expected = (
            NEW.replace(b'Version="46"', b'Version="45"')
            .replace(b'Version="31"', b'Version="30"')
            .replace(b'<Clip Version="19">', b'<Clip Version="18">')
            .replace(b'Version="24"', b'Version="22"')
        )
        self.assertEqual(out, expected)

    def test_text_content_is_untouched(self):
        out, _ = pd.downgrade(NEW, OLD)
        self.assertIn(b'Version="99" in text', out)

    def test_unknown_items_are_kept_and_reported(self):
        out, rep = pd.downgrade(NEW, OLD)
        self.assertIn(f'ClassID="{MARKER}" Version="3"'.encode(), out)
        self.assertTrue(any(k.startswith("Marker") for k in rep.unknown))

    def test_refuses_when_reference_is_not_older(self):
        with self.assertRaises(pd.DowngradeError):
            pd.downgrade(OLD, NEW)


class FileTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.new = self.dir / "Edit 2027.prproj"
        self.old = self.dir / "Blank 2026.prproj"
        self.new.write_bytes(gzip.compress(NEW))
        self.old.write_bytes(gzip.compress(OLD))

    def test_either_order_and_originals_untouched(self):
        before = self.new.read_bytes(), self.old.read_bytes()
        out, rep = pd.convert(self.old, self.new)  # reversed on purpose
        self.assertEqual(out.name, "Edit 2027_v45.prproj")
        self.assertEqual(gzip.decompress(out.read_bytes()), pd.downgrade(NEW, OLD)[0])
        self.assertEqual((self.new.read_bytes(), self.old.read_bytes()), before)

    def test_never_overwrites_existing_output(self):
        first, _ = pd.convert(self.new, self.old)
        second, _ = pd.convert(self.new, self.old)
        self.assertNotEqual(first, second)
        self.assertEqual(second.name, "Edit 2027_v45 2.prproj")

    def test_same_version_is_an_error(self):
        with self.assertRaises(pd.DowngradeError):
            pd.convert(self.old, self.old)

    def test_not_a_premiere_file(self):
        bad = self.dir / "notes.prproj"
        bad.write_text("hello")
        with self.assertRaises(pd.DowngradeError):
            pd.convert(bad, self.old)


if __name__ == "__main__":
    unittest.main()
