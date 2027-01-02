import pathlib, re, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
sys.path.insert(0, str(SKILLS / "youtube-shorts-captions" / "scripts"))
sys.path.insert(0, str(SKILLS / "thumbnail-qc" / "scripts"))
sys.path.insert(0, str(SKILLS / "hindi-tts-script-prep" / "scripts"))
sys.path.insert(0, str(SKILLS / "skill-pack-qc" / "scripts"))
sys.path.insert(0, str(SKILLS / "tts-script-chunker" / "scripts"))
sys.path.insert(0, str(SKILLS / "audio-loudness-qc" / "scripts"))
sys.path.insert(0, str(SKILLS / "mixed-script-audit" / "scripts"))
sys.path.insert(0, str(SKILLS / "mcp-server-smoke-test" / "scripts"))
import srt_check, thumbnail_check, normalize as tts, skill_lint, chunk, loudness, script_audit, mcp_smoke

class SkillPackTest(unittest.TestCase):
    def test_nine_skills_with_valid_frontmatter(self):
        folders = sorted(p for p in SKILLS.iterdir() if p.is_dir())
        self.assertEqual(len(folders), 9)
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

    def test_loudness_gain_limit_and_ok(self):
        quiet = {"input_i": "-24.0", "input_tp": "-12.0", "input_lra": "6"}
        hot = {"input_i": "-24.0", "input_tp": "-2.0", "input_lra": "6"}
        fine = {"input_i": "-14.3", "input_tp": "-1.5", "input_lra": "5"}
        self.assertEqual(loudness.assess("a", quiet)["action"], "gain")
        self.assertEqual(loudness.assess("a", quiet)["gain_db"], 10.0)
        limited = loudness.assess("b", hot)
        self.assertEqual(limited["action"], "limit")
        self.assertTrue(any("true peak" in p for p in limited["problems"]))
        self.assertEqual(loudness.assess("c", fine)["action"], "ok")

    def test_loudness_spread_and_log_parse(self):
        log = ("ffmpeg version ...\n[Parsed_loudnorm_0] \n"
               '{\n\t"input_i" : "-20.50",\n\t"input_tp" : "-3.10",'
               '\n\t"input_lra" : "7.20",\n\t"input_thresh" : "-31.00",'
               '\n\t"target_offset" : "0.10"\n}\n')
        data = loudness.parse_measurement(log)
        self.assertEqual(data["input_i"], "-20.50")
        rep = loudness.report([("a", data),
                               ("b", {"input_i": "-13.0",
                                      "input_tp": "-1.2"})])
        self.assertEqual(rep["spread_lu"], 7.5)
        self.assertFalse(rep["ok"])
        self.assertTrue(any("spread" in w for w in rep["warnings"]))
        filt = loudness.two_pass_command("a", data)
        self.assertIn("measured_I=-20.50", filt)
        self.assertIn("linear=true", filt)
        with self.assertRaises(ValueError):
            loudness.parse_measurement("no json here")

    def test_script_audit_flags_mixed_and_zero_width(self):
        text = ("यह पूरी तरह हिंदी पंक्ति है।\n"
                "यह line mixed है video के साथ।\n"
                "साफ़ पंक्ति\u200b यहाँ है।\n"
                "This line is fully English.")
        rep = script_audit.analyze(text)
        kinds = {f["line"]: f["kind"] for f in rep["flagged_lines"]}
        self.assertEqual(kinds.get(2), "mixed")
        self.assertNotIn(1, kinds)
        self.assertNotIn(4, kinds)
        self.assertEqual(rep["zero_width_lines"], [3])
        self.assertIn("video", rep["latin_tokens_in_devanagari_lines"])
        self.assertFalse(rep["ok"])
        self.assertGreater(rep["devanagari_ratio"], 0.5)

    def test_script_audit_clean_and_stray(self):
        clean = script_audit.analyze("यह साफ़ हिंदी है।\nदूसरी पंक्ति भी।")
        self.assertTrue(clean["ok"])
        self.assertEqual(clean["latin_ratio"], 0.0)
        stray = script_audit.analyze("यह एक लंबी हिंदी पंक्ति है x।")
        self.assertEqual(stray["flagged_lines"][0]["kind"], "stray")
        with self.assertRaises(ValueError):
            script_audit.analyze("x", minority=0.9)

    def test_mcp_validate_tools_flags_schema_problems(self):
        good = [{"name": "probe", "description": "Probe a media file fully.",
                 "inputSchema": {"type": "object",
                                 "properties": {"input": {"type": "string"}},
                                 "required": ["input"]}}]
        self.assertEqual(mcp_smoke.validate_tools(good), [])
        bad = [{"name": "bad name!", "description": "x",
                "inputSchema": {"type": "object", "properties": {},
                                "required": ["missing"]}},
               {"name": "dup", "description": "First copy of the tool.",
                "inputSchema": {"type": "object", "properties": {}}},
               {"name": "dup", "description": "Second copy of the tool.",
                "inputSchema": {"type": "string"}}]
        joined = " ".join(mcp_smoke.validate_tools(bad))
        self.assertIn("invalid tool name", joined)
        self.assertIn("duplicate tool name: dup", joined)
        self.assertIn("inputSchema must be an object schema", joined)
        self.assertEqual(mcp_smoke.validate_tools([]),
                         ["tools/list returned no tools"])

    def test_mcp_smoke_against_fake_server_and_pollution(self):
        import tempfile, textwrap
        server = textwrap.dedent("""
            import json, sys
            POLLUTE = len(sys.argv) > 1
            if POLLUTE:
                print("starting up...", flush=True)
            for line in sys.stdin:
                req = json.loads(line)
                if req.get("id") is None:
                    continue
                m = req["method"]
                if m == "initialize":
                    result = {"protocolVersion": "2024-11-05",
                              "capabilities": {"tools": {}},
                              "serverInfo": {"name": "fake", "version": "0.1"}}
                elif m == "tools/list":
                    result = {"tools": [{"name": "echo",
                        "description": "Echo the given text back.",
                        "inputSchema": {"type": "object",
                            "properties": {"text": {"type": "string"}},
                            "required": ["text"]}}]}
                else:
                    result = {"content": [{"type": "text",
                        "text": req["params"]["arguments"]["text"]}],
                        "isError": False}
                print(json.dumps({"jsonrpc": "2.0", "id": req["id"],
                                  "result": result}), flush=True)
        """)
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "fake.py"
            path.write_text(server)
            ok = mcp_smoke.smoke_test([sys.executable, str(path)],
                                      expect_tools=["echo"], call="echo",
                                      call_args={"text": "hi"})
            self.assertTrue(ok["ok"], ok["problems"])
            self.assertEqual(ok["call_text"], "hi")
            dirty = mcp_smoke.smoke_test([sys.executable, str(path), "x"])
            self.assertFalse(dirty["ok"])
            self.assertTrue(any("stdout pollution" in p
                                for p in dirty["problems"]))
            missing = mcp_smoke.smoke_test(["/nonexistent/mcp-server-xyz"])
            self.assertFalse(missing["ok"])

if __name__ == "__main__":
    unittest.main()
