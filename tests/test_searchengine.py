import math
import os
import random
import tempfile
import unittest

from psse import SearchEngine, tokenize

DOCS = {
    "angelou": "When I look back, I am so impressed again with the life-giving power of literature.",
    "walters": "It wasn't until I started reading and found books they wouldn't let us read in school.",
    "eudora": "Both reading and writing are experiences – lifelong – in the course of which we encounter words",
    "test": "A reader lives a thousand lives before he dies... The man who never reads lives only one",
}


def reference_bm25(docs, query, k1=1.5, b=0.75):
    """Textbook BM25, written for clarity, not speed."""
    toks = {d: tokenize(c) for d, c in docs.items()}
    n_docs, avgdl = len(toks), sum(map(len, toks.values())) / len(toks)
    scores = {}
    for q in tokenize(query):
        n = sum(q in t for t in toks.values())
        idf = math.log(1 + (n_docs - n + 0.5) / (n + 0.5))
        for d, t in toks.items():
            tf = t.count(q)
            if tf:
                s = idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(t) / avgdl))
                scores[d] = scores.get(d, 0.0) + s
    return scores


class SearchEngineTest(unittest.TestCase):
    def setUp(self):
        self.engine = SearchEngine()
        self.engine.bulk_index(DOCS)

    def test_matches_reference_bm25(self):
        rng = random.Random(0)
        vocab = [f"w{i}" for i in range(30)]
        docs = {str(i): " ".join(rng.choices(vocab, k=rng.randint(1, 40))) for i in range(50)}
        engine = SearchEngine()
        engine.bulk_index(list(docs.items())[:25])
        engine.search("w1")  # warm the norm cache, then make sure growing the corpus invalidates it
        engine.bulk_index(list(docs.items())[25:])
        for _ in range(20):
            query = " ".join(rng.choices(vocab, k=3))
            got, want = engine.search(query), reference_bm25(docs, query)
            self.assertEqual(got.keys(), want.keys())
            for d in want:
                self.assertAlmostEqual(got[d], want[d])
            self.assertEqual(list(got.values()), sorted(got.values(), reverse=True))

    def test_ranking_and_limit(self):
        results = self.engine.search("reading books")
        self.assertEqual(list(results)[0], "walters")
        self.assertEqual(list(self.engine.search("reading books", limit=1)), ["walters"])

    def test_unicode_punctuation_and_case(self):
        self.assertEqual(tokenize("Lifelong – LIFE-giving, café!"), ["lifelong", "life", "giving", "café"])

    def test_reindex_replaces_and_remove_cleans_up(self):
        before = self.engine.search("literature")
        self.engine.index("angelou", DOCS["angelou"])
        self.assertEqual(self.engine.search("literature"), before)
        self.engine.index("angelou", "nothing here")
        self.assertEqual(self.engine.search("literature"), {})
        self.engine.remove("angelou")
        self.assertNotIn("angelou", self.engine)
        self.assertEqual(len(self.engine), 3)
        self.assertNotIn("nothing", self.engine._index)
        with self.assertRaises(KeyError):
            self.engine.remove("angelou")
        with self.assertRaises(TypeError):
            self.engine.index("walters", None)
        self.assertIn("walters", self.engine.search("books"))
        with self.assertRaises(TypeError):
            self.engine.documents["x"] = "read-only"

    def test_edge_cases(self):
        self.assertEqual(SearchEngine().search("anything"), {})
        self.assertEqual(self.engine.search(""), {})
        self.assertEqual(self.engine.search("unknownword"), {})
        self.assertNotIn("unknownword", self.engine._index)
        empty = SearchEngine()
        empty.index("blank", "")
        self.assertEqual(empty.search("x"), {})

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "index.json")
            self.engine.save(path)
            loaded = SearchEngine.load(path)
        self.assertEqual(loaded.search("reading lives"), self.engine.search("reading lives"))

    def test_custom_tokenizer(self):
        engine = SearchEngine(tokenizer=lambda s: [w for w in tokenize(s) if w != "the"])
        engine.bulk_index({"a": "the the the cat", "b": "the dog"})
        self.assertEqual(engine.search("the"), {})
        self.assertEqual(list(engine.search("cat")), ["a"])


if __name__ == "__main__":
    unittest.main()
