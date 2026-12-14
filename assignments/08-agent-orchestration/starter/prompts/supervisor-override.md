SUPERVISOR FEEDBACK (overrides the critic's ACCEPT):
1. BLOCKING, correctness, confirmed by running the code: with factor 2, `2 lb 4 oz beef` gives
   `4 lb 4 oz beef`, `1 cup 2 tbsp milk` gives `2 cup 2 tbsp milk`, `1 tbsp 1 tsp oil` gives
   `2 tbsp 1 tsp oil`. Half-scaled text is a wrong recipe. Scale these fully or leave them unchanged.
2. BLOCKING, clarity (rubric 3): the parser is about 100 lines of dense regex for a task that says
   "assume ingredients like 200 g flour". Simplify it substantially: read a small set of forms
   (integers, decimals, fractions, mixed numbers, simple ranges) and leave everything else unchanged.
   Dropping exotic forms is fine as long as they come back unchanged, never half-scaled.
   `2 400 g cans` may also come back unchanged.
3. BLOCKING, tests: remove the wall-clock timing test and the OpenAPI test, keep the rest meaningful.
Do not read the prompts/ directory.
