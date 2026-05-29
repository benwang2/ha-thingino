# Thingino Integration Development Workspace

This directory contains a trimmed copy of the Thingino Home Assistant component for local development against a live Home Assistant instance.

## Included files
- `__init__.py`
- `api.py`
- `camera.py`
- `config_flow.py`
- `const.py`
- `manifest.json`
- `services.yaml`
- `strings.json`
- `icons.json`
- `SPEC.md`
- `translations/en.json`

## Development toolchain
Install the lightweight Python tools used for formatting, linting, and local checks:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Typical commands

```bash
ruff check .
ruff format .
mypy .
pytest
```

For live-instance development, copy or mount the component files into Home Assistant's custom component path and test there.
