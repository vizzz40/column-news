# Publisher Type Classifier
Source classification for UNFAKE. CT0671 Software Engineering, Ca’ Foscari.

## Publisher type classifier

This offline prototype labels a source as `Legacy Media`, `Digital Native`, `Creator & Community`, or `Unknown`. It checks the article URL's normalized domain first, then tries the publisher name and aliases. Google News URLs use the publisher-name fallback.

`Institutional / Government` entries stay in the supplied catalogue, but the classifier returns `Unknown` for them. This keeps the output within the three publisher categories used by the project.

### Install

Requires Python 3.9 or later. From this folder run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, activate with `.venv\Scripts\activate`.

### Run the demo

```bash
python -m media_classifier.demo
```

The demo loads `Catalogue.csv` into `data/outlets.db` and prints examples for a known domain, a Google News publisher alias, YouTube's short domain, and an unknown outlet. `python CN2-CN3.py` runs the same demo.

### Run the automated tests

```bash
python -m unittest discover -s tests -v
```

The tests use temporary in-memory SQLite databases and do not modify the demo database.

### Evaluate an article sample

To reproduce the Sprint 2 coverage check, run:

```bash
python -m media_classifier.evaluate_sample "/path/to/articles with urls.json"
```

This reads the supplied JSON sample and reports category counts without saving the sample or creating a persistent database. With the 111-article sample used for this review, the current catalogue returns 98 categorized articles and 13 as `Unknown`.

### Fetch adapter

`media_classifier.fetch_adapter.classify_article(article, connection)` returns a copy of the article fields plus `source_type`. The UNFAKE fetch application is outside this repository, so its fetch code still needs to call this adapter at the agreed integration point. The adapter accepts mappings or dataclass-style objects and reads `url` plus either `source` or `source_name`.
