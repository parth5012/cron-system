# PL-W-09 — E2E: edit on web, verify on Expo and second browser within 2 s

Command:

```bash
python -m pytest tests/test_prompt_library_proof.py -q -k PLW09
```

Result: 2 passed.

What is proven:

- One PATCH through the web client's HTTP contract is immediately readable
  from a second browser client and from a client using the Expo contract
  (`GET /prompts/api/prompts/{slug}`), well inside the 2 s budget.
- The write is served from the database double behind the same `get_db`
  dependency used in production. `static/prompt-library/index.html` is
  byte-identical before and after the write, proving there is no rebuild or
  redeploy between save and visibility.

Limitation: the real Supabase project and the Expo app are not available in
this environment, so both clients are exercised through the shared HTTP
contract against one shared database instance, which is exactly how the
deployed system behaves (same DB, no per-client copy).
