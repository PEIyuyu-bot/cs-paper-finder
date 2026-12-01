import importlib.util
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("search", ROOT / "scripts/search_papers.py")
search = importlib.util.module_from_spec(spec)
spec.loader.exec_module(search)

FEED = '''<feed xmlns="http://www.w3.org/2005/Atom"
 xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
 <opensearch:totalResults>123</opensearch:totalResults>
 <entry><id>http://arxiv.org/abs/2611.00001v2</id><title>Test paper</title>
 <published>2026-11-30T00:00:00Z</published><updated>2026-12-01T00:00:00Z</updated>
 <summary>A sample abstract.</summary><author><name>Test Author</name></author>
 <category term="cs.AI"/><category term="cs.CL"/></entry></feed>'''


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.config = search.load_config(ROOT / "config.json")
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)

    def test_atom_and_version_deduplication(self):
        fresh, total = search.parse_feed(FEED)
        self.assertEqual(total, 123)
        self.assertEqual(fresh[0]["id"], "2611.00001")
        old = dict(fresh[0], updated="2026-11-30T00:00:00Z", title="Old")
        merged = search.merge_papers([old], fresh, self.config, self.now)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["title"], "Test paper")
        self.assertEqual(search.merge_papers(merged, [old], self.config, self.now), merged)

    def test_expired_papers_and_cross_listing(self):
        papers, _ = search.parse_feed(FEED)
        expired = dict(papers[0], id="old", published="2025-01-01T00:00:00Z")
        merged = search.merge_papers([expired], papers, self.config, self.now)
        self.assertEqual(len(merged), 1)
        result = search.render(merged, self.config, self.now, 1, 123)
        self.assertEqual(result.count("### [Test paper]"), 2)
        self.assertIn("可能遗漏", result)

    def test_api_error_does_not_look_like_empty_results(self):
        with self.assertRaises(ValueError):
            search.parse_feed('<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
                              '<id>http://arxiv.org/api/errors#bad</id></entry></feed>')

    def test_query_and_untrusted_markdown(self):
        self.config["keywords"] = ["large language model", "AI agent"]
        query = search.build_query(self.config, self.now)
        self.assertIn('ti:"large language model"', query)
        self.assertIn("submittedDate:[202611240000 TO 202612010000]", query)
        safe = search.md('<script>alert(1)</script> [click](bad)')
        self.assertNotIn("<script>", safe)
        self.assertIn(r"\[click\]", safe)


if __name__ == "__main__":
    unittest.main()
