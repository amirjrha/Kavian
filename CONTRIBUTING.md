# Contributing to Kavian

Keep the runtime independent. Make small changes on a separate branch, document compatibility decisions and include regression tests. Use only generated test data.

## Local verification

From the repository root in an isolated Python 3.13 or 3.14 environment, with Node.js 24 and a compatible browser available, run

```sh
python3 -m pip install -r requirements.txt
python3 -m pip check
export PYTHONPATH="$PWD"
python3 -B tools/check.py
python3 -B -m unittest discover -s tests -p 'test_*.py' -v
npm install --no-save --ignore-scripts --package-lock=false playwright@1.62.1
./node_modules/.bin/playwright install chromium
python3 -B tests/browser.py
python3 -B tests/load.py
```

Set `CHROME` to a local Chrome executable to use an existing browser. The browser test launches a fresh headless context and a temporary application server. Set `QA_DIR` to an existing empty directory outside this checkout for screenshots. Do not use any production database URL, account or profile.

To repeat against PostgreSQL, set `TEST_PG` to a **disposable local database** with permission to create schemas and test databases, rerun the unit command and run `python3 -B tests/postgres_transfer.py`. Test cleanup drops only the randomly named schema or database created for that test. Use a throwaway instance. The CI host exercise is reserved for an ephemeral GitHub-hosted Ubuntu runner. Do not run it on your server.

## Review

- Update all three UI translations, keyboard behavior and narrow layouts together.
- Add a migration step and rollback plan for every persisted schema change.
- Verify API contracts, authorization boundaries and import failure paths.
- Keep test artifacts, credentials, connection strings and profiles out of Git.
- Report sensitive findings as described in [SECURITY.md](SECURITY.md).
