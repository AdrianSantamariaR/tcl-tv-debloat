# Contributing to TCL TV Debloat

This guide explains how to submit firmware profiles and code changes.

## Submit a Firmware Profile

Verified firmware profiles let the tool support more TCL Google TV models and OTA builds.

1. Run a read-only scan of your TV:
   ```sh
   tcl-tv-debloat scan --serial YOUR_ADB_SERIAL --out inventory.json
   ```
2. Export a sanitized profile draft:
   ```sh
   tcl-tv-debloat export-profile --inventory inventory.json --out profile-draft.json
   ```
   This command removes `serial` and `hardware_id`. It marks all non-protected packages as `review`.
3. Copy `profile-draft.json` into `~/.tcl-tv-debloat/profiles/` to test it locally.
4. Review each package that you want to mark `optional`.
5. Record the TV feature that each package affects.
6. Test disabling and restoring those packages on your TV.
7. Check Home, remote control, HDMI, live TV, sound, streaming, casting, voice, accessibility, updates, and a TV restart.
8. Validate the profile with this command:
   ```sh
   tcl-tv-debloat validate-catalog
   ```
9. Submit the profile through the **Firmware profile submission** issue form or a pull request in `tcl_tv_debloat/data/profiles/`.

### Privacy and Safety Rules

- Do not commit APKs, provider JARs, personal inventories, `hardware_id`, ADB serials, traffic captures, or recovery journals.
- Do not assume compatibility from package names alone.
- Include exact `manufacturer`, `product`, `fingerprint`, `version_code`, and `version_name` values for every rule.

## Development Setup

Install Python 3.11 or later. The tool has zero third-party Python runtime dependencies.

1. Create and activate a virtual environment:
   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -e ".[dev]"
   ```
2. Run lint checks, format checks, and Python unit tests before you open a pull request:
   ```sh
   ruff check tcl_tv_debloat tests
   ruff format --check tcl_tv_debloat tests
   python3 -m unittest discover -s tests -v
   ```
3. Start the browser interface with a simulated TV when you test UI changes:
   ```sh
   python3 -m tests.serve_fake
   ```
4. Run the Playwright UI tests when Node.js 22+ and `playwright` are installed:
   ```sh
   node --test tests/privacy_ui.test.cjs
   ```
