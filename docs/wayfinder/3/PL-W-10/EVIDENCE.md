# PL-W-10 — E2E: unauthenticated write returns 401; secret prompt appears only on edit

Command:

```bash
python -m pytest tests/test_prompt_library_proof.py -q -k PLW10
```

Result: 6 passed.

What is proven:

- Every write route (create, patch, restore, delete, metadata toggle) returns
  401 without `X-Admin-Secret`, and no response echoes the secret.
- The page has exactly one editor secret field, inside the edit dialog. The
  only other password input is the explicitly-labeled Settings → T3 field.
- The secret is never accepted from the query string (covered in
  `tests/test_prompt_library_e2e.py::TestSecretGatedWrites`).
