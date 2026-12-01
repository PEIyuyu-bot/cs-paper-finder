import importlib.util
import unittest
from unittest.mock import patch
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
        self.config["topics"] = {"AI": ["cs.AI"], "NLP": ["cs.CL"]}
        self.config["topic_keyword_groups"] = {}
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


class TopicTests(unittest.TestCase):
    def setUp(self):
        self.config = search.load_config(ROOT / "config.json")
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.paper = search.parse_feed(FEED)[0][0]

    def test_intersection_requires_both_groups(self):
        topic = "大模型与网络安全"
        paper = dict(self.paper, title="LLMs for network security", summary="")
        self.assertTrue(search.matches_topic(paper, self.config, topic))
        self.assertFalse(search.matches_topic(dict(paper, title="LLM reasoning"), self.config, topic))
        self.assertFalse(search.matches_topic(dict(paper, title="network security"), self.config, topic))
        self.assertFalse(search.matches_topic(dict(paper, categories=["cs.DB"]), self.config, topic))

    def test_phrase_boundaries_and_hyphens(self):
        self.assertTrue(search.contains_phrase("Continual-learning methods", "continual learning"))
        self.assertTrue(search.contains_phrase("An LLM for analysis", "LLM"))
        self.assertFalse(search.contains_phrase("shellmapping", "LLM"))
        self.assertFalse(search.contains_phrase("decoding methods", "code"))

    def test_six_topics_and_specialized_classification(self):
        self.assertEqual(list(self.config["topics"]), ["人工智能与机器学习", "大模型与网络安全", "持续学习", "强化学习", "深度学习", "代码安全与漏洞检测"])
        cases = [("持续学习", "Continual learning without catastrophic forgetting"),
                 ("强化学习", "Reinforcement learning for robot control"),
                 ("深度学习", "Deep neural networks for prediction"),
                 ("代码安全与漏洞检测", "Source code vulnerability detection")]
        for topic, title in cases:
            with self.subTest(topic=topic):
                self.assertTrue(search.matches_topic(dict(self.paper, title=title), self.config, topic))
        self.assertFalse(search.matches_topic(dict(self.paper, title="Fast code generation"), self.config, "代码安全与漏洞检测"))

    def test_topic_query_has_and_groups_and_scoped_categories(self):
        topic = "大模型与网络安全"
        query = search.build_topic_query(self.config, topic, self.now)
        groups = self.config["topic_keyword_groups"][topic]
        self.assertIn(" AND " + search.keyword_clause(groups[0]) + " AND " + search.keyword_clause(groups[1]), query)
        self.assertNotIn("cat:cs.CV", query)
        continual = search.build_topic_query(self.config, "持续学习", self.now)
        self.assertIn('ti:"continual learning"', continual)
        self.assertNotIn('ti:"network security"', continual)

    def test_independent_queries_deduplicate_shared_papers(self):
        config = dict(self.config, topics={"A": ["cs.AI"], "B": ["cs.CL"]}, topic_keyword_groups={})
        with patch.object(search, "fetch_feed", return_value=FEED) as fetch, patch.object(search.time, "sleep"):
            papers, stats = search.collect_topics(config, self.now)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(len(papers), 1)
        self.assertEqual(set(stats), {"A", "B"})
        result = search.render(papers, config, self.now, 1, 246, stats)
        self.assertIn("本主题仅读取最新", result)


if __name__ == "__main__":
    unittest.main()
