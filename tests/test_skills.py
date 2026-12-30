import pathlib, re, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
sys.path.insert(0, str(SKILLS / "youtube-shorts-captions" / "scripts"))
sys.path.insert(0, str(SKILLS / "thumbnail-qc" / "scripts"))
sys.path.insert(0, str(SKILLS / "hindi-tts-script-prep" / "scripts"))
sys.path.insert(0, str(SKILLS / "skill-pack-qc" / "scripts"))
sys.path.insert(0, str(SKILLS / "tts-script-chunker" / "scripts"))
import srt_check, thumbnail_check, normalize as tts, skill_lint, chunk

class SkillPackTest(unittest.TestCase):
    def test_six_skills_with_valid_frontmatter(self):
        folders = sorted(p for p in SKILLS.iterdir() if p.is_dir())
        self.assertEqual(len(folders), 6)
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

    def test_skill_lint_clean_on_own_pack(self):
        self.assertEqual(skill_lint.lint_pack(ROOT), [])

    def test_skill_lint_flags_broken_skill(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            bad = pathlib.Path(td) / "skills" / "bad-skill"
            bad.mkdir(parents=True)
            (bad / "SKILL.md").write_text(
                "---\nname: wrong-name\ndescription: short\n---\n"
                "# Bad\nRun scripts/missing.py from /home/someone/x. TODO fix.\n"
                + "padding text to pass the body length check. " * 3,
                encoding="utf-8")
            problems = skill_lint.lint_pack(td)
        joined = " ".join(problems)
        self.assertIn("!= folder name", joined)
        self.assertIn("too short", joined)
        self.assertIn("missing file 'scripts/missing.py'", joined)
        self.assertIn("absolute local path", joined)
        self.assertIn("placeholder", joined)

    def test_chunker_respects_limit_and_sentences(self):
        text = ("Dr. Sharma ne kaha ki keemat 3.5 lakh hai. "
                "Yeh pehla vakya hai\u0964 Dusra vakya bhi hai! "
                "Kya teesra hai? Haan... bilkul hai.")
        chunks = chunk.chunk_text(text, limit=60, wpm=140)
        self.assertTrue(all(c["chars"] <= 60 for c in chunks))
        # Abbreviation, decimal, danda and ellipsis are not cut points.
        self.assertIn("Dr. Sharma", chunks[0]["text"])
        self.assertIn("3.5 lakh", chunks[0]["text"])
        joined = " ".join(c["text"] for c in chunks)
        self.assertEqual(joined, text)
        self.assertTrue(all(c["est_seconds"] > 0 for c in chunks))

    def test_chunker_cuts_overlong_sentence_at_clause(self):
        text = "word " * 30 + "end, " + "more " * 30 + "done."
        chunks = chunk.chunk_text(text.strip(), limit=80)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(c["chars"] <= 80 for c in chunks))

    def test_chunker_rejects_tiny_limit(self):
        with self.assertRaises(ValueError):
            chunk.chunk_text("hello world.", limit=5)

if __name__ == "__main__":
    unittest.main()
