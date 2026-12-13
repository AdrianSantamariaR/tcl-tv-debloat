# Apply, Undo, and Recovery

A fresh scan selects zero changes until you select a goal or individual controls. Goals prepare reviewed suggestions. Goals do not apply changes automatically.

Only eligible reviewed packages can be disabled. Package changes apply to Android user 0. Selected TCL reporting controls apply to the whole device. A preview contains only effective changes and shows each package's purpose, feature impact, and evidence level. The tool saves the preview before execution. Before sending the first command, apply checks the connected device, firmware, active user, package versions, and current states.

Before apply or restore sends a write command, the engine saves the initial states to disk and reads the file back to check its contents. A failed save or readback stops all TV changes. Unchecked or failed recovery records cannot be used to restore. New journals include a SHA-256 checksum of the initial states. Load, restore, and export check this checksum so accidental corruption cannot supply wrong restore values.

The engine updates the journal after each verified change. If a response is lost, the engine marks the change `uncertain` and stops execution. The TV might already have changed. Running a duplicate started plan ID returns its journal and does not repeat commands.

The progress panel shows device checks, recovery saving, changes, and verification. The counter increases only after a change is checked and saved. **Stop after current change** lets a sent command finish and verify before stopping the next change.

After apply or restore finishes, the browser marks the old inventory as stale and clears selections. Rescan the TV before you choose more changes. Use the journal to view confirmed or uncertain outcomes. Target and package controls stay locked while an operation runs.

## Browser Restoration

1. On the result screen, select **Undo these changes** (or select **Undo this app** for a single package). For an earlier operation, open **Recovery & history**, select a saved apply journal, and select **Review undo**.
2. Keep the TV awake and connected while the app runs a fresh read-only scan.
3. Confirm the TV identity and recorded states.
4. Select **Restore these changes**.

Packages that are already in their initial state stay unchanged. A later state outside the initial or expected values, a different firmware, a changed package version, or a different device blocks restoration for review. Protected status does not block valid journal-based recovery.

Before each command, the engine checks the TV, user, version and state again. If a check fails, the engine stops before sending that command. Undo skips unsent `pending` entries in cancelled and failed journals. A `pending` entry in a `running` journal from an interrupted process remains recoverable when the journal has verified recovery. The fresh device state shows whether the package is still in its initial state or in the expected disabled state. The engine never invents a baseline for packages without a recorded journal. Older journals without recovery checksum metadata remain compatible. The browser labels these as legacy records. In CLI history, they have `legacy_recovery: true` and `recovery_verified: false`. Use only trusted journals and check the recorded original states. A checksum detects accidental changes but does not establish who created a file.

## Exported Recovery

The result screen shows **Download recovery JSON**, **Download recovery bundle (.zip)**, and the local file path. The ZIP bundle contains `plan.json`, `restore.py`, and `README.txt`.

To restore from an exported bundle, extract the files into one folder and run:

```sh
python restore.py
```

Or run:

```sh
tcl-tv-debloat restore --journal plan.json
```

This command creates a fresh restoration preview and asks for confirmation. Reinstall `tcl-tv-debloat` first if it was removed. The launcher calls the installed engine. It is not a separate recovery engine.

After restoration, **Download restoration JSON** exports the restoration log for reference. To undo the initial apply operation, select its apply journal from history. A restoration log is not a valid input to `restore`.

State 0 is Android's default enabled state. Restoration uses `pm default-state`, not `pm enable`. States 1 through 4 map to their exact `pm` operations. If the firmware rejects a command, the tool reports the error and stops.

Selected reporting settings are also recorded in the journal. They apply device-wide. Restoration writes the recorded initial value, or deletes the key when it was absent initially. Owner application versions and current settings must match the preview. Conflicting later values block recovery. Refer to [privacy controls](privacy.md).

Journals record package states and selected reporting settings. They do not back up accounts, app data, or firmware. They cannot undo a factory reset. Keep recovery journals across application upgrades. A failed or uncertain journal with verified recovery stays usable after a server restart.
