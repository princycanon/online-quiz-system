# Online Quiz System

A Flask and SQLAlchemy quiz platform with student and admin roles.

## Setup on Windows (PowerShell)

Open PowerShell in the project folder (the folder containing `requirements.txt`), then run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python.exe -m flask --app run.py create-admin
.\.venv\Scripts\python.exe -m flask --app run.py run --debug
```

Open `http://127.0.0.1:5000` in your browser. The SQLite database is created automatically.

## Setup on macOS or Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
.venv/bin/python -m flask --app run.py create-admin
.venv/bin/python -m flask --app run.py run --debug
```

## Tests

```sh
.venv/bin/python -m pytest -q
```
