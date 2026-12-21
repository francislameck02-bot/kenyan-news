import unittest

from news.routes import plan


class TestRoutes(unittest.TestCase):
    def test_pivot_shared_and_hidden(self):
        result = plan(["kam", "dug", "kam"])
        self.assertEqual(result["requested"], ["kam", "dug"])
        self.assertEqual([s["target"] for s in result["steps"]], ["swh", "kam", "dug"])
        self.assertEqual(result["steps"][-1]["mode"], "human_required")

    def test_direct_only(self):
        result = plan(["som", "luo"])
        self.assertEqual(len(result["steps"]), 2)
        self.assertTrue(all(s["source"] == "eng" for s in result["steps"]))

    def test_reject_invalid_requests(self):
        for targets in ([], ["xyz"], ["kam", "xyz"]):
            with self.assertRaises(ValueError):
                plan(targets)
