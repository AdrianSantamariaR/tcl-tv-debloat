# TCL TV Debloat

TCL TV Debloat is a local tool for TCL Google TV devices. It lets you examine installed apps, disable supported optional packages, and change reviewed TCL reporting settings. Automatic recovery points let you restore the recorded initial states.

The tool runs on your computer through a browser or the command line. It uses ADB to communicate with the TV. It does not require root access, firmware flashing, an account, or a remote server.

**Public beta:** Reviewed profiles cover a TCL 55P6K and privacy controls on a TCL 55C655, both with Android 12. You can scan other Google TV and Android TV devices if they support an authorized ADB connection. Package and reporting changes require exact reviewed firmware and application versions.

## Functions

- **Examine installed apps:** View package versions, enabled states, permissions, purpose, and known feature impact.
- **Disable optional apps:** Use Android `disable-user` for user 0. This keeps installed packages and their data on the TV. The tool blocks protected, unknown, and unreviewed packages.
- **Reduce supported TCL reporting:** Change two reviewed BI and diagnostic settings. Core TV services stay enabled. This action does not prove that all tracking stopped.
- **Save and verify recovery points:** Save initial states before changes. Verify each result. Keep a journal for undo or recovery after an interruption.
- **Inspect APKs with optional REA analysis:** Add manifest and selected code evidence to the inventory. Standard scans work without these extra tools.
- **Audit permissions and detect drift:** Summarize sensitive permissions, compare two scans for OTA or setting drift, and export sanitized Markdown reports or profile drafts.

Recovery covers recorded app states and selected reporting settings. It does not back up accounts, app data, or firmware. It cannot undo a factory reset. The project gives manual steps for Google privacy settings and Basic TV setup. It does not remove your Google account or reset the TV automatically.

## Install and Start

Install **Python 3.11 or later** and [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools). Put `adb` on your PATH.

Clone this repository and open its directory.

On macOS or Linux, run these commands:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
tcl-tv-debloat
```

On Windows PowerShell, run these commands:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install .
tcl-tv-debloat
```

The last command opens the local web interface in your browser. Installation does not connect to the TV or download optional analysis tools. The tool has zero third-party Python runtime dependencies.

1. Turn on the ADB debugging option on your TV.
2. Connect to the TV through ADB.
3. Approve the authorization prompt on the TV.
4. Run a read-only scan of the TV.
5. Select the functions to keep and review the proposed changes.
6. Apply the approved changes.

Saved journals let you restore the recorded initial states. Refer to [setup and connection](docs/setup.md) for network connections, pairing, and authorization.

## Compatibility and Safeguards

An ADB connection lets you scan a TV. It does not authorize changes. Before applying a plan, the tool checks device identity, firmware, active Android user, application versions, and current states. A failed recovery save or check stops all changes. Conflicting later states stop restoration for review.

The initial profile has 142 packages observed on one TCL 55P6K. Not every selectable change has full functional testing. Similar model names do not prove compatibility. No tool can guarantee that every TV feature works after every change.

Read [compatibility and evidence](docs/compatibility.md) before you make changes. Read [apply, undo and recovery](docs/recovery.md) before you rely on a recovery file.

## Command Line

The CLI uses the same scan, preview, apply, and recovery engine as the browser. Replace `YOUR_ADB_SERIAL` with an authorized device from `tcl-tv-debloat devices`:

```sh
tcl-tv-debloat doctor
tcl-tv-debloat discover
tcl-tv-debloat devices
tcl-tv-debloat scan --serial YOUR_ADB_SERIAL --out inventory.json
```

Use `preview` to save a change plan. Use `apply` to run a saved plan. Use `diff`, `audit`, `report`, `history`, or `restore` for analysis and recovery:

```sh
tcl-tv-debloat diff --before inventory-before.json --after inventory-after.json
tcl-tv-debloat audit --inventory inventory.json
tcl-tv-debloat report --inventory inventory.json --out report.md
tcl-tv-debloat history
tcl-tv-debloat restore --journal journal.json
tcl-tv-debloat restore --journal journal.json --packages com.example.app
```

To create or validate a community firmware profile without personal device identifiers, put validated profiles in `~/.tcl-tv-debloat/profiles/` and run:

```sh
tcl-tv-debloat export-profile --inventory inventory.json --out profile-draft.json
tcl-tv-debloat validate-catalog
```

The `apply` and `restore` commands ask for confirmation. Refer to the [agent and CLI guide](docs/agent-guide.md) for the full command sequence.

## Local Data and Privacy

The local server listens only on `127.0.0.1`. The tool stores inventories, plans, recovery journals, custom profiles, and optional evidence in `~/.tcl-tv-debloat/`. Use `--data-dir PATH` before a subcommand to select another directory.

Keep the launch URL, exported inventories, and recovery files private. They can contain session tokens or device identifiers. Keep recovery journals across restarts and upgrades.

## Documentation

- [Setup and connection](docs/setup.md)
- [Compatibility and evidence](docs/compatibility.md)
- [Apply, undo and recovery](docs/recovery.md)
- [Privacy controls and their limits](docs/privacy.md)
- [Optional REA deep analysis](docs/deep-analysis.md)
- [Agent and CLI guide](docs/agent-guide.md)
- [Roadmap and contributions](docs/next-steps.md)
- [Contributing guide](CONTRIBUTING.md)

## Development and Contributions

Run the unit tests or start the app with a simulated TV:

```sh
python3 -m unittest discover -s tests -v
python3 -m tests.serve_fake
```

The simulated device does not contact a real TV. Available scenarios are `--scenario unknown`, `failed-rea`, `partial`, and `slow`.

New firmware profiles require exact package versions, evidence, and a clear test record. Do not assume compatibility from package names alone. Do not commit APKs, provider JARs, personal inventories, device identifiers, traffic captures, or recovery journals.

Original project code uses the [MIT license](LICENSE). External tools keep their own licenses. This project is independent of TCL, Google, and REA.
