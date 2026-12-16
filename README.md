# PSSE: Python Simple Search Engine

[![CI](https://github.com/sgonzalezr94/PythonSimpleSearchEngine/actions/workflows/ci.yml/badge.svg)](https://github.com/sgonzalezr94/PythonSimpleSearchEngine/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/psse)](https://pypi.org/project/psse/)
[![Python](https://img.shields.io/pypi/pyversions/psse)](https://pypi.org/project/psse/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Full-text search for your Python app in one `pip install`, with no server, no dependencies and no setup.**

PSSE ranks documents with [Okapi BM25](https://en.wikipedia.org/wiki/Okapi_BM25), the same ranking function behind Elasticsearch and Lucene, using an in-memory inverted index. The whole engine is about 150 lines of readable Python you can audit in five minutes.

![psse searching the Python standard library's docstrings in a REPL](https://raw.githubusercontent.com/sgonzalezr94/PythonSimpleSearchEngine/master/.github/media/demo.gif)

- 🪶 **Zero dependencies**: pure standard library, Python 3.10+
- ⚡ **Fast**: about 2 ms per query over 10k documents ([benchmark](#performance))
- ✅ **Correct**: tested against a textbook BM25 reference implementation
- 🌍 **Unicode-aware**: accents (`café`, `naïve`) and smart punctuation (`–`, `’`) handled out of the box
- ✏️ **Mutable**: add, replace and remove documents at any time
- 💾 **Persistent**: save to and load from plain JSON (never pickle)
- 🔌 **Pluggable**: bring your own tokenizer for stemming, stopwords or n-grams
- 🏷️ **Typed**: ships `py.typed`

Good fit for docs search, CLI tools, notebooks, chatbots and RAG prototypes, small web apps, tests, and anything where Elasticsearch is overkill.

## Installation

With [uv](https://docs.astral.sh/uv/) (recommended):

```bash
uv add psse
```

Or with pip:

```bash
pip install psse
```

Just want to try it? This needs no project or virtualenv:

```bash
uvx --with psse python -c "from psse import SearchEngine; print(SearchEngine)"
```

## Quickstart

```python
from psse import SearchEngine

engine = SearchEngine()
engine.bulk_index({
    "angelou": "When I look back, I am so impressed again with the life-giving power of literature.",
    "walters": "It wasn't until I started reading and found books they wouldn't let us read in school...",
    "eudora":  "Both reading and writing are experiences – lifelong – in the course of which...",
})

engine.search("reading books")
# {'walters': 1.35, 'eudora': 0.52}   best match first

engine.search("reading books", limit=1)   # top-k only
```

## API

| Call | What it does |
|---|---|
| `SearchEngine(k1=1.5, b=0.75, tokenizer=tokenize)` | Create an engine. `k1` and `b` are the standard BM25 knobs. |
| `engine.index(doc_id, content)` | Add a document, or replace it if `doc_id` already exists. |
| `engine.bulk_index(docs)` | Index a `{id: content}` dict or any iterable of `(id, content)` pairs. |
| `engine.remove(doc_id)` | Remove a document (`KeyError` if missing). |
| `engine.search(query, limit=None)` | Return `{doc_id: score}` sorted best first. |
| `engine.save(path)` / `SearchEngine.load(path)` | Persist to JSON and restore. |
| `len(engine)`, `doc_id in engine`, `engine.documents` | Inspect what's indexed. |

### Custom tokenizer

Any `str -> list[str]` callable works. For example, to drop stopwords:

```python
from psse import SearchEngine, tokenize

STOP = {"the", "a", "an", "and", "of"}
engine = SearchEngine(tokenizer=lambda text: [w for w in tokenize(text) if w not in STOP])
```

Plug in a stemmer such as `nltk.stem.PorterStemmer().stem` the same way.

## Performance

Run it yourself with `uv run benchmark.py [num_docs]`. Each document has 200 words drawn from a Zipf-distributed vocabulary of 50k words, and each query is 3 words with top-10 results. Measured on a Ryzen 5 5600X running CPython 3.12:

| Documents | Indexing | Query (top-10) |
|---:|---:|---:|
| 10,000 | ~11k docs/s | ~2.3 ms |
| 100,000 | ~8k docs/s | ~33 ms |

PSSE keeps everything in memory. For millions of documents, use a dedicated engine (Tantivy, Meilisearch, Elasticsearch).

## Development

PSSE uses [uv](https://docs.astral.sh/uv/) for development. uv creates the virtualenv and installs the right Python on first run, so there is no setup step.

```bash
git clone https://github.com/sgonzalezr94/PythonSimpleSearchEngine.git
cd PythonSimpleSearchEngine
uv run python -m unittest discover -s tests       # run the tests
uv run --python 3.10 python -m unittest discover -s tests   # on a specific Python
uv run benchmark.py                               # run the benchmark
uv build                                          # build the sdist and wheel
```

Plain `python -m unittest discover -s tests` also works, since PSSE has no dependencies.

### Releasing

Bump `__version__` in `psse/__init__.py`, merge, then publish a GitHub release. The *Publish to PyPI* workflow tests, builds and uploads with `uv publish` through PyPI Trusted Publishing, so no API token is stored in the repo.

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change, and please update the tests along with your change.

## License

[MIT](LICENSE)

## Contact

For any type of contact please email me at sebastiang1493@gmail.com
