#!/usr/bin/env bash
# Update the live site on PythonAnywhere after pushing changes to GitHub.
#
# In a PythonAnywhere Bash console (not on your own computer):
#     cd ~/web-home && git pull && bash deploy.sh
#
# The script uses the active virtualenv, else a venv inside this folder, else the
# only virtualenv in ~/.virtualenvs. To choose one yourself: workon <name> first,
# or run PYTHON=python3.13 bash deploy.sh
set -euo pipefail

cd "$(dirname "$0")"

if [ -z "${PYTHON:-}" ]; then
  if [ -n "${VIRTUAL_ENV:-}" ]; then
    PYTHON="$VIRTUAL_ENV/bin/python"
  else
    found=()
    for venv in .venv venv; do
      [ -x "$venv/bin/python" ] && found+=("$venv")
    done
    if [ ${#found[@]} -eq 0 ]; then
      for venv in "$HOME"/.virtualenvs/*; do
        [ -x "$venv/bin/python" ] && found+=("$venv")
      done
    fi
    if [ ${#found[@]} -ne 1 ]; then
      echo "Could not tell which virtualenv the website uses." >&2
      [ ${#found[@]} -gt 1 ] && printf '  found: %s\n' "${found[@]}" >&2
      echo "Run 'workon <name>' first (the name is on the Web tab under Virtualenv), then run this again." >&2
      exit 1
    fi
    PYTHON="${found[0]}/bin/python"
  fi
fi
echo "==> Using $PYTHON"
PIP_ARGS=(--quiet)
# Outside a virtualenv, install packages for this user only.
if [ "$("$PYTHON" -c 'import sys; print(sys.prefix != sys.base_prefix)')" = "False" ]; then
  PIP_ARGS+=(--user)
fi

echo "==> Getting the latest code"
git pull --ff-only

echo "==> Installing requirements"
"$PYTHON" -m pip install "${PIP_ARGS[@]}" -r requirements.txt

if [ -f db.sqlite3 ]; then
  echo "==> Backing up the database"
  mkdir -p backups
  cp db.sqlite3 "backups/db-$(date +%Y%m%d-%H%M%S).sqlite3"
  # Keep the ten newest backups.
  ls -1t backups/db-*.sqlite3 | tail -n +11 | xargs -r rm --
fi

echo "==> Updating the database"
"$PYTHON" manage.py migrate --noinput

echo "==> Collecting static files"
"$PYTHON" manage.py collectstatic --noinput

echo "==> Checking the project"
"$PYTHON" manage.py check

echo "==> Reloading the website"
wsgi_files=(/var/www/*_wsgi.py)
if [ ${#wsgi_files[@]} -eq 1 ] && [ -e "${wsgi_files[0]}" ]; then
  touch "${wsgi_files[0]}"
  echo "Reloaded via ${wsgi_files[0]}"

  # /var/www/name_pythonanywhere_com_wsgi.py -> name.pythonanywhere.com
  domain="$(basename "${wsgi_files[0]}" _wsgi.py | tr _ .)"
  echo "==> Checking https://$domain serves the admin's style files"
  code="$(curl -s -o /dev/null -m 20 -w '%{http_code}' "https://$domain/static/admin/css/base.css" || true)"
  if [ "$code" = "200" ]; then
    echo "Static files OK"
  else
    echo
    echo "WARNING: the admin's style files are not being served (HTTP $code), so the admin will look broken."
    echo "Fix it on the PythonAnywhere Web tab, under 'Static files':"
    echo "    URL /static/   ->   Directory $(pwd)/staticfiles"
    echo "then press the green Reload button."
    echo
  fi
else
  echo "Press the green Reload button on the PythonAnywhere Web tab."
fi
echo "==> Courses learners can see"
"$PYTHON" manage.py check_courses || true
echo "Done."
