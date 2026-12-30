#!/bin/bash
# Fresh GitHub-hosted Ubuntu runner. Do not execute this script on a production server.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test ! -e /opt/kavian
test ! -e /opt/kavian-v2
python3 -B tools/check.py
python3 -m venv "$RUNNER_TEMP/venv"
source "$RUNNER_TEMP/venv/bin/activate"
pip install --only-binary=:all: -r requirements.txt
pip check
export PYTHONPATH="$PWD"
python -B -m unittest discover -s tests -p 'test_*.py' -v
export PGTESTPW
PGTESTPW=$(python -c 'import secrets;print(secrets.token_urlsafe(27))')
echo "::add-mask::$PGTESTPW"
docker run -d --name kv-ci-db -e POSTGRES_PASSWORD="$PGTESTPW" -p 127.0.0.1:57327:5432 postgres:17-alpine
for i in {1..45}; do
  if docker exec kv-ci-db pg_isready -U postgres; then break; fi
  sleep 2
done
export TEST_PG="postgresql://postgres:$PGTESTPW@127.0.0.1:57327/postgres"
python -B -m unittest discover -s tests -p 'test_*.py' -v
python -B tests/postgres_transfer.py
unset TEST_PG PGTESTPW
npm install --prefix "$RUNNER_TEMP/browser" --no-save --ignore-scripts --no-audit playwright@1.62.1
export NODE_PATH="$RUNNER_TEMP/browser/node_modules"
"$NODE_PATH/.bin/playwright" install --with-deps chromium
python -B tests/browser.py
python -B tests/load.py
docker compose version
sudo python3 ops/host.py install --postgres
python -c 'import secrets;p=secrets.token_urlsafe(30);print(p);print(p)' | sudo /usr/local/bin/kavian admin create CITest
sudo /usr/local/bin/kavian doctor
sudo /usr/local/bin/kavian backup
sudo /usr/local/bin/kavian restart
sudo /usr/local/bin/kavian doctor
sudo /usr/local/bin/kavian update --source "$PWD"
sudo /usr/local/bin/kavian rollback --confirm
sudo /usr/local/bin/kavian doctor
pip install pip-audit
python -m pip_audit --no-deps --disable-pip -r requirements.txt
