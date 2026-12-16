# Publisher Type Classifier

## Run the offline prototype

Use Python 3.10 or later. Once dependencies are installed, the demo and tests run offline.

```sh
python -m pip install -r requirements.txt
python demo.py
python -m unittest discover -s tests -v
```

The demo loads the team’s `Catalogue.csv` and uses synthetic article examples. To run it with your own JSON records containing `source` and `url`, run `python demo.py path/to/articles.json`.

## CN-4 and CN-5

- `CachedClassifier` reuses catalogue results for equivalent publisher domains and source aliases. The default lifetime is five minutes and the default capacity is 256 results per classifier instance. The tests cover hits, expiry, capacity, and distinct sources sharing a Google News wrapper.
- `classify_fetched_articles` yields each original article alongside its `publisher_type`. An offline test mirrors UNFAKE’s frozen `Article` model. The live UNFAKE call site and downstream output format still need stakeholder agreement.

The prototype uses Dilara Ince’s catalogue and the domain → alias → `Unknown` lookup order from her CN-2/CN-3 draft. The local SQLite loader connects the existing CSV to that lookup order.
