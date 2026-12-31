## Summary

<!-- What changed and why? Link the issue if one exists. -->

## Tests and gates

<!-- Check each command you ran; paste failures or skip reasons. -->

- [ ] `ruff check .`
- [ ] `pytest -q`
- [ ] `python -m pytest -q tests/e2e` (if applicable)
- [ ] `npm --prefix packages/swapgate-js test`
- [ ] `npm --prefix packages/swapgate-js run typecheck`
- [ ] `npm --prefix packages/swapgate-js run build` (if SDK changed)
- [ ] `swapgate manifest --check`
- [ ] New/updated tests included (failing test first for bug fixes)

## Checklist

- [ ] Core remains stdlib-only (`tests/test_diet.py` passes)
- [ ] No real traces, PII, secrets, or API keys added
- [ ] Docs / CHANGELOG updated for user-visible changes
- [ ] Breaking changes include a migration note
- [ ] Commits carry no co-author or AI attribution trailers
