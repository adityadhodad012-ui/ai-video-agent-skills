import pathlib, re, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
sys.path.insert(0, str(SKILLS / "youtube-shorts-captions" / "scripts"))
sys.path.insert(0, str(SKILLS / "thumbnail-qc" / "scripts"))
sys.path.insert(0, str(SKILLS / "hindi-tts-script-prep" / "scripts"))
import srt_check, thumbnail_check, normalize as tts

class SkillPackTest(unittest.TestCase):
    def test_four_skills_with_valid_frontmatter(self):
        folders = sorted(p for p in SKILLS.iterdir() if p.is_dir())
        self.assertEqual(len(folders), 4)
        for folder in folders:
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---", text)
            self.assertIsNotNone(m, folder.name)
            self.assertEqual(m.group(1).strip(), folder.name)
            self.assertGreater(len(m.group(2)), 40)

    def test_srt_check_flags_long_line_and_overlap(self):
        srt = ("1\n00:00:00,000 --> 00:00:02,000\n"
               "this line is far too long for a phone screen\n\n"
               "2\n00:00:01,500 --> 00:00:03,000\nsecond\n")
        problems = srt_check.check(srt)
        self.assertTrue(any("chars" in p for p in problems))
        self.assertTrue(any("overlaps" in p for p in problems))

    def test_srt_check_clean(self):
        srt = "1\n00:00:00,000 --> 00:00:02,000\nshort line\n"
        self.assertEqual(srt_check.check(srt), [])

    def test_thumbnail_png_dimensions(self):
        import struct, tempfile, os
        ihdr = struct.pack(">IIBBBBB", 1280, 720, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + ihdr + b"\x00\x00\x00\x00"
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(png); path = f.name
        try:
            self.assertEqual(thumbnail_check.check(path), [])
        finally:
            os.unlink(path)

    def test_tts_normalize(self):
        out = tts.normalize("कीमत 500 रुपये है, छूट 10% मिली।")
        self.assertIn("पाँच सौ", out)
        self.assertIn("प्रतिशत", out)

if __name__ == "__main__":
    unittest.main()
