"""Run with python -B studio/feature/test_transcode.py. No Blender or FFmpeg jobs."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import transcode as tx


class TranscodeTests(unittest.TestCase):
    def test_web_budget_and_chapter_offsets(self):
        kb = tx.WEB_AUDIO * tx.SECONDS
        for cut in tx.CUTS:
            args = tx._output(cut, "web", "out.mp4", 3, "medium", 16)
            rate = int(args[args.index("-maxrate")+1].removesuffix("k"))
            buffer = int(args[args.index("-bufsize")+1].removesuffix("k"))
            kb += (cut.end-cut.start)*rate + buffer
            offsets = args[args.index("-force_key_frames")+1].split(",")
            self.assertEqual([cut.start + float(t) for t in offsets],
                             [cut.start] + [t for t,_ in tx.CHAPTERS if cut.start < t < cut.end])
        self.assertLess(kb * 125 + 1024**2, tx.WEB_LIMIT)

    def test_one_composite_before_burn_in(self):
        cut = tx.CUTS[1]
        writers = [MagicMock(returncode=0) for _ in range(2)]
        for writer in writers:
            writer.__enter__.return_value = writer
            writer.stdin = io.BytesIO()
        f = MagicMock()

        def compose(*args, **kwargs):
            f.pixels.return_value = b"C"
            return f

        def draw(image, *args, **kwargs):
            image.pixels.return_value = b"H"

        with patch.object(tx, "frame", side_effect=compose) as frame, \
                patch.object(tx, "caption", side_effect=draw), \
                patch.object(tx.subprocess, "Popen", side_effect=writers) as popen:
            tx._encode(Path("."), cut, Path("."), 3, "medium", 16)
        self.assertEqual(frame.call_count, cut.count)
        self.assertEqual(frame.call_args_list[0].args[1], cut.start*tx.FPS)
        self.assertEqual(frame.call_args_list[-1].args[1], cut.end*tx.FPS-1)
        self.assertEqual(writers[0].stdin.getvalue(), b"C"*cut.count)
        self.assertEqual(writers[1].stdin.getvalue(), b"H"*cut.count)
        self.assertEqual(popen.call_args_list[0].args[0].count("libx264"), 2)

    def test_resume_rejects_corruption_and_preserves_previous_cut(self):
        def render(art, cut, tmp, *args):
            for v in tx.VARIANTS:
                (tmp/f"{v}.mp4").write_bytes(v.encode())

        with tempfile.TemporaryDirectory() as td, patch.object(tx, "_source", return_value="a") as source, \
                patch.object(tx, "_encode", side_effect=render) as encode, \
                patch.object(tx, "_probe"), patch.object(tx, "_video") as video:
            art = Path(td)
            name = tx.CUTS[0].name
            folder = art/"feature/edit/segments"/name
            tx.segments(art, [name])
            tx.segments(art, [name])
            self.assertEqual(encode.call_count, 1)
            (folder/"web.mp4").write_bytes(b"bad")
            tx.segments(art, [name])
            self.assertEqual(encode.call_count, 2)
            self.assertTrue(tx._cached(folder, "a", tx.VARIANTS))
            source.return_value = "b"
            video.side_effect = ValueError("truncated")
            with self.assertRaisesRegex(ValueError, "truncated"):
                tx.segments(art, [name])
            self.assertTrue(tx._cached(folder, "a", tx.VARIANTS))
            self.assertFalse(tx._cached(folder, "b", tx.VARIANTS))

    def test_join_uses_stream_copy_and_validates_before_replacing(self):
        def mux(args, check):
            listing = Path(args[args.index("-i")+1]).read_text().splitlines()
            self.assertEqual(listing[::2], [f"file {c.name}/clean.mp4" for c in tx.CUTS])
            self.assertEqual(args[args.index("-c:v")+1], "copy")
            self.assertEqual(args.count("-map"), 5)
            args[-1].write_bytes(b"new")

        with tempfile.TemporaryDirectory() as td, patch.object(tx, "_source"), \
                patch.object(tx, "_cached", return_value=True), \
                patch.object(tx.subprocess, "run", side_effect=mux), \
                patch.object(tx, "verify", side_effect=ValueError("missing captions")):
            art = Path(td)
            (art/"feature/edit/segments").mkdir(parents=True)
            path = art/"master.mp4"
            path.write_bytes(b"previous")
            with self.assertRaisesRegex(ValueError, "missing captions"):
                tx.assemble(art, "clean", path)
            self.assertEqual(path.read_bytes(), b"previous")


if __name__ == "__main__":
    unittest.main()
