# Contributing to TCL TV Debloat

Thank you for helping make TCL TV Debloat safer and useful across more TCL Google TV models!

## Contributing a new firmware profile

The highest-impact contribution is a verified firmware profile for another TCL model or OTA build.

1. **Scan your TV** (read-only):
   ```sh
   tcl-tv-debloat scan --serial YOUR_ADB_SERIAL --out inventory.json
   ```
2. **Export a sanitized profile draft** (automatically strips `serial` and `hardware_id`, and marks all non-protected apps as `review`):
   ```sh
   tcl-tv-debloat export-profile --inventory inventory.json --out profile-draft.json
   ```
3. **Test locally before submitting**:
   - Copy `profile-draft.json` into `~/.tcl-tv-debloat/profiles/`.
   - Review any packages you want to mark `optional`, document what feature each package affects, and verify both disabling and restoring on your TV.
   - Check Home, remote control, HDMI, live TV, sound, streaming, casting, voice, accessibility, updates, and a full TV restart.
4. **Validate your profile**:
   ```sh
   tcl-tv-debloat validate-catalog
   ```
5. **Submit** via the **Firmware Profile** issue template or a pull request placing the reviewed JSON in `tcl_tv_debloat/data/profiles/`.

### Privacy and safety rules
- **Never commit** APKs, provider JARs, personal inventories, `hardware_id`, ADB serials, traffic captures, or recovery journals.
- **Never infer compatibility** from package names alone; every profile rule requires exact `manufacturer`, `product`, `fingerprint`, `version_code`, and `version_name`.

## Development setup

Requires Python 3.11+ (zero runtime dependencies):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run lint, formatting, and tests before opening a PR:

```sh
ruff check tcl_tv_debloat tests
ruff format --check tcl_tv_debloat tests
python3 -m unittest discover -s tests -v
```

To run the browser UI locally against a simulated TV (never contacts a real device):

```sh
python3 -m tests.serve_fake
```

To run the Playwright UI tests (requires Node.js 22+ and `playwright`):

```sh
node --test tests/privacy_ui.test.cjs
```
