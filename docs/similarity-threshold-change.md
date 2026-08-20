# Similarity Threshold / No-Good-Match Filtering

## 1. Problem

The test inventory currently indexed by the system (`data/metadata.json`,
built from the `inventory/` folder) contains roughly 250 marble images, and
almost all of them are white/light-colored slabs. Only about one black
marble slab exists in that inventory.

The search endpoint (`POST /api/search`) always returns the Top-K nearest
neighbors from FAISS, regardless of how similar those neighbors actually
are. FAISS's `IndexFlatIP.search` has no concept of "good enough" — it just
returns the K closest vectors that exist in the index, even if all of them
are far from the query.

Because of this, uploading a black marble query image forces the system to
return 5 results even though none of the ~250 indexed images are visually
close to it. In practice this surfaces as 5 unrelated white marble results
being presented as if they were meaningful matches, which is misleading for
a small/unbalanced test inventory like this one.

## 2. Existing Flow (unchanged)

1. `EmbeddingService.embed_image` runs the query image through DINOv2
   (`facebook/dinov2-small`) and L2-normalizes the resulting vector
   ([embedding_service.py](../backend/services/embedding_service.py)).
2. `VectorService.search` queries a FAISS `IndexFlatIP` (inner product on
   L2-normalized vectors = cosine similarity) and returns the Top-K
   `(score, id)` pairs, already sorted by similarity, descending
   ([vector_service.py](../backend/services/vector_service.py)).
3. `POST /api/search` looks up each returned id in `metadata.json` and
   returns the Top-K candidates to the frontend
   ([search.py](../backend/api/search.py)).

None of this changed. DINOv2 embedding generation, the FAISS index, the
cosine-similarity calculation, and the Top-K retrieval are all untouched.

## 3. Changes Made

Only one file was modified: [backend/api/search.py](../backend/api/search.py).

- Added `_get_similarity_threshold()`, which reads the `SIMILARITY_THRESHOLD`
  environment variable (falling back to `DEFAULT_SIMILARITY_THRESHOLD = 0.65`
  if it's unset or not a valid float).
- The existing loop that turns FAISS `(score, id)` pairs into result dicts
  is unchanged in behavior — it still builds a list (`candidates`) with the
  same fields, in the same order, from the same Top-K retrieval.
- After that list is built, a single filter step is applied:
  ```python
  results = [c for c in candidates if c["similarity"] >= threshold]
  ```
  This is the only place the threshold is introduced — it runs strictly
  *after* Top-K retrieval and similarity scoring, so it can only remove
  candidates, never add, reorder, or rescore them.
- If `results` ends up empty, the endpoint returns
  `{"results": [], "message": "No sufficiently similar marble found in the current inventory."}`
  instead of an empty/misleading result set.
- Added `logger.info(...)` right before that check, logging the raw
  candidate scores, the configured threshold, how many candidates passed,
  and whether the "no match" response was triggered.

No other files were changed. `embedding_service.py`, `vector_service.py`,
`image_service.py`, the frontend, and the FAISS index/metadata format are
all untouched.

## 4. Why These Changes Were Made

FAISS always returns K results if K vectors exist in the index — it has no
built-in "reject if nothing is close enough" behavior. For a small,
color-imbalanced test inventory (250 mostly-white images, ~1 black image),
that means a black-marble query is guaranteed to get back white-marble
results, all of which happen to have a low similarity score. Filtering by a
minimum similarity score after retrieval is the simplest way to stop
presenting those as if they were real matches, without touching how
similarity is computed or how Top-K is selected.

This is purely a post-hoc filter on the existing cosine similarity scores.
It does **not** change the DINOv2 embedding, the FAISS index, the distance
metric, or the ranking order of whichever candidates do pass the threshold.

## 5. Behaviour Before vs After

**Before:**
```
Query (black marble) → FAISS Top-5 → always 5 results shown
  1. White marble (score 0.55)
  2. White marble (score 0.53)
  3. White marble (score 0.51)
  4. White marble (score 0.48)
  5. White marble (score 0.46)
```

**After** (with `SIMILARITY_THRESHOLD=0.65`):
```
Query (black marble) → FAISS Top-5 → threshold filter (>= 0.65) → 0 pass
  {"results": [], "message": "No sufficiently similar marble found in the current inventory."}
```

**After**, with a genuine match in the inventory (only qualifying
candidates are returned, no padding to fill Top-K):
```
Query → FAISS Top-5 → threshold filter → 2 of 5 pass
  1. Slab A (score 0.92)
  2. Slab B (score 0.88)
  (candidates 3-5, scoring 0.65-0.85 threshold, are dropped)
```

## 6. Configuration

Set the `SIMILARITY_THRESHOLD` environment variable before starting the
API (value is a cosine similarity between 0 and 1):

```bash
SIMILARITY_THRESHOLD=0.7 uvicorn backend.main:app --reload
```

If unset, or set to something that isn't a valid float, it falls back to
`DEFAULT_SIMILARITY_THRESHOLD = 0.65` defined at the top of
[backend/api/search.py](../backend/api/search.py). To change the default
itself, edit that constant.

There's no `.env` loading in the backend today, so on Windows/PowerShell
you'd instead do:

```powershell
$env:SIMILARITY_THRESHOLD = "0.7"
uvicorn backend.main:app --reload
```

## 7. Testing

Tested manually against the real, already-built index
(`data/faiss_index/marble_inventory.index`, `data/metadata.json`) and real
query images from `test_queries/`, by starting the API with different
`SIMILARITY_THRESHOLD` values and calling `POST /api/search` directly.

Reference scores for `test_queries/_1792_1280_20210531_10554.jpg` (Top-5):
`0.9226, 0.8785, 0.8704, 0.8466, 0.8460`.

| Case | `SIMILARITY_THRESHOLD` | Expected | Actual |
|---|---|---|---|
| Strong match | `0.65` (default) | All 5 Top-K candidates returned, unchanged scores/order | `{"results": [5 items]}` — matched exactly |
| Partial match | `0.88` | Only candidates scoring ≥ 0.88 returned (1 of 5, since only 0.9226 clears the bar) | `{"results": [1 item]}` |
| No match | `0.95` | Empty results with the "no sufficiently similar" message | `{"results": [], "message": "No sufficiently similar marble found in the current inventory."}` |

The debug log line was also confirmed to appear for each request, e.g.:
```
2026-08-19 14:28:39 backend.api.search INFO: search: scores=[0.9226, 0.8785, 0.8704, 0.8466, 0.846] threshold=0.8800 candidates_above_threshold=1 no_match=False
```

The `0.65` default was chosen by inspecting `data/evaluation.stdout.log`
(output of `backend/scripts/evaluate.py` against the current inventory):
genuine same-slab/similar-slab matches in this inventory typically score in
the 0.65-0.95 range, while unrelated slabs for a query with no good match
fall into roughly 0.35-0.55, with a visible drop-off between the true match
and the rest. `0.65` sits in the gap between those two clusters, but it is
a starting point for this specific inventory and is meant to be tuned via
`SIMILARITY_THRESHOLD` as more marble types (like black marble) are added.

## 8. Scope / Limitations

This is a temporary, minimal improvement for the current ~250-image test
inventory. It does **not** implement:

- Color-aware matching or color classification
- Vein analysis
- Texture analysis
- Reranking
- DINOv2 fine-tuning
- Any additional ML models

It does not solve general marble matching — it only prevents obviously
poor Top-K matches from being presented as if they were meaningful when
nothing in the inventory is actually close to the query.

Known limitation: the frontend (`frontend/app/page.tsx`) was intentionally
left unchanged per scope. It currently treats an empty `results` array as
a generic error ("No results found. Index your inventory and try again.")
rather than rendering the new `message` field. The API-level "no
sufficiently similar match" signal is correct and available to any client
that reads the `message` field; wiring the frontend to display it is a
frontend change and was out of scope for this task.

## 9. Future Improvement

A future marble-specific ranking system could incorporate Color → Veins →
Texture (per the project's longer-term direction) to make retrieval itself
color-aware, rather than relying on a single global similarity cutoff. That
work is out of scope here and was not implemented as part of this change.
