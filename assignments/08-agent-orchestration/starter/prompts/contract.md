CONTRACT (set by the supervisor after round 6; replaces open-ended "correctness" for parsing)
- Scale only a quantity at the start of the ingredient: integer, decimal, a/b, mixed "1 1/2",
  one of the characters ½ ¼ ¾ ⅓ ⅔ alone or after an integer ("1½", "1 ½"), or a range of two such quantities
  joined by "-", "–" or "to". Units may be attached ("200g") or spaced.
- Leave the whole ingredient unchanged if there is no leading quantity, if the quantity is followed
  by "%", or by a hyphen and a letter ("7-grain"), or if any other digit or one of those fraction
  characters appears later in the text ("2 lb 4 oz", "2 cups 2% milk", "200g-300g").
- Words are never interpreted as numbers: "2 eggs and one yolk" becomes "4 eggs and one yolk".
  This limit is stated in the docstring. No word lists.
- Commas or slashes inside numbers other than a/b ("1,000", "1/2/3") and zero denominators: unchanged.
- factor: a decimal, 0 < factor <= 1000; anything else 422. Unknown id, including ids beyond
  SQLite's range: 404. Results are exact, rounded to at most 3 decimals (small nonzero results
  must not become 0), with no exponent notation.
- The whole feature is at most 60 added lines in main.py. Tests go through the API; no timing tests.
