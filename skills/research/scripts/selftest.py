"""Offline regression checks. Run with python3 -B scripts/selftest.py."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import scholar


class ScholarshipTests(unittest.TestCase):
    def test_graph_direction_and_pagination(self):
        with patch.object(scholar, "alex", return_value={"meta": {"count": 0}, "results": []}) as get:
            scholar.lookup("citations", "https://openalex.org/W123", 2)
            get.assert_called_with(filter="cites:W123", page=2, per_page=10)
            scholar.lookup("references", "w123")
            get.assert_called_with(filter="cited_by:W123", page=1, per_page=10)

    def test_crossref_preserves_updates(self):
        update = [{"DOI": "10.1234/notice", "type": "retraction"}]
        with patch.object(scholar, "fetch", return_value={"message": {"updated-by": update}}) as get:
            result = scholar.lookup("check", "https://doi.org/10.1234/example")
            get.assert_called_once_with("https://api.crossref.org/works/10.1234/example")
            self.assertEqual(result["updated-by"], update)
            with self.assertRaises(ValueError):
                scholar.lookup("check", "https://example.org/")

    def test_versioned_arxiv_record(self):
        feed = ElementTree.fromstring("""
        <feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <id>https://arxiv.org/abs/2312.07559v2</id><title>PaperQA</title>
        </entry></feed>""")
        with TemporaryDirectory() as home, patch.object(Path, "home", return_value=Path(home)), \
                patch.object(scholar, "fetch", return_value=feed) as get:
            result = scholar.lookup("arxiv", "2312.07559v2")
            self.assertEqual(get.call_args.kwargs["id_list"], "2312.07559v2")
            self.assertTrue(result["works"][0]["id"].endswith("v2"))


class LibraryTests(unittest.TestCase):
    def test_read_only_and_concurrent_writes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "Research"

            def run(*args, body=""):
                return subprocess.run(
                    [sys.executable, Path(__file__).with_name("library.py"), *args],
                    env=dict(os.environ, RESEARCH_HOME=str(root)), input=body, text=True,
                    capture_output=True, check=True,
                ).stdout.splitlines()

            self.assertEqual(run("find", "unknown"), [])
            self.assertFalse(root.exists())
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda i: run("save", "papers", "Same title", body=f"Paper {i}"), range(6)))
            files = run("find", "same", "PAPER")
            self.assertEqual(len(files), 6)
            self.assertEqual(len(run("find", "paper 4")), 1)
            index = (root / "index.md").read_text()
            for filename in files:
                self.assertIn(Path(filename).name, index)
                self.assertEqual(Path(filename).stat().st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
