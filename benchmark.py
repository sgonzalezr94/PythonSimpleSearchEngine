"""Synthetic benchmark: python benchmark.py [num_docs]  (200 Zipf-distributed words per doc)."""
import random
import sys
import time

from psse.searchengine import SearchEngine
rng = random.Random(42)
vocab = [f"word{i}" for i in range(50_000)]
weights = [1 / (i + 1) for i in range(len(vocab))]  # Zipf-ish, like real text
docs = [(f"doc{i}", " ".join(rng.choices(vocab, weights, k=200))) for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 10_000)]
queries = [" ".join(rng.choices(vocab, weights, k=3)) for _ in range(200)]
e = SearchEngine()
t = time.perf_counter()
e.bulk_index(docs)
ti = time.perf_counter() - t
t = time.perf_counter()
for q in queries:
    e.search(q, limit=10)
tq = (time.perf_counter() - t) / len(queries)
print(f"{len(docs):>7} docs: index {ti:.2f}s ({len(docs)/ti:,.0f} docs/s), query {tq*1000:.2f} ms")
