# Sieve CLAUDE.md

- `~/git/tradedss` is sieve's frozen predecessor, kept as reference: when a task needs a formula, a rule, a hand-computed test value or a past decision, read it there (rules in `docs/design/`, decisions in `docs/current-decisions.md`, worked values in `tests/reference/`) and rewrite it at sieve's simplicity, with no import of or dependency on it. Read only its tracked files (`git -C ~/git/tradedss ls-files`); its env files, `.local/` and `artifacts/` hold secrets and real data and stay closed, and tradedss itself stays unchanged.
