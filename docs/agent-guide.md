# Agent and CLI Guide

A coding agent with terminal access can run setup, connect through ADB, scan the TV, and prepare a selection. The CLI uses the same engine and data directory as the browser interface.

The agent must explain each proposed change before applying it. You must approve debugging on the TV, choose which features to keep, and approve the final selection.

## Copy This Prompt

Replace the bracketed lines, then paste the prompt into your coding agent from this repository. Leave the connection port blank if you want the agent to help find it.

```text
Help me debloat my Google TV with this repository. Handle setup, analysis,
proposed changes, execution, and recovery instructions.

My TV model: [model, if known]
TV IP and ADB connection port, or connected USB serial: [if known]
Features I want to keep: [for example streaming, HDMI, live TV, casting,
voice control, and accessibility]
Apps or services I do not want: [for example TCL Channels, vendor promotions,
unused bundled apps, and optional diagnostics]
Deep analysis: [standard scan only / use REA if already configured /
help me set up REA]

Read README.md and docs/agent-guide.md first. Install the project in a
virtual environment if needed, check dependencies, and identify the correct
authorized ADB device. Guide me through any required TV steps. Do not guess
a port, select another connected device, or change packages before the
inventory is ready.

Run a fresh standard scan and keep the full inventory. Explain the device
firmware, package categories, missing data, and compatibility limits. If I
requested deep analysis, use this project's REA integration. If it fails,
keep the diagnostics and continue with the standard inventory. Keep personal
reports, APKs, and journals outside Git commits.

Recommend only individual packages that are eligible on this exact firmware.
For each package, explain its purpose, the feature impact, and the evidence.
Keep the features I listed. Leave protected, unknown, and unresolved packages
unchanged. Do not invent removal rules or edit the catalog to make a blocked
package selectable. If my firmware has no reviewed profile, export a sanitized
profile draft with export-profile and explain that package changes are blocked.

Create selection.json and save a plan with the preview command. Show me the
effective changes in plain language and ask for my approval. After I approve,
apply that saved plan with --yes. If fresh checks invalidate the plan, rescan
and explain the updated proposal before you continue.

Stop on a failed or uncertain change. Keep the apply journal and explain what
changed, what stays pending, and how to restore the initial states. Do not
retry a failed plan automatically or run direct pm commands to bypass checks.

Finish with a fresh read-only scan, a diff between before and after, the
paths to my private inventory and recovery journal, and the exact restore
command. Ask me to test Home, settings, remote control, HDMI, sound, and the
smart features I use. Mark those checks untested until I confirm them. Do not
claim all telemetry stopped based on disabled apps or static code.
```

## CLI Command Sequence

Install the package with the commands in [README.md](../README.md#install-and-start). Run exports in a private directory outside the Git repository. Replace `YOUR_ADB_SERIAL` with an authorized device from `tcl-tv-debloat devices`. Use the same `--data-dir` option on every command if you use a custom store.

1. Check dependencies, discover local TVs, and list authorized ADB devices:
   ```sh
   tcl-tv-debloat doctor
   tcl-tv-debloat discover
   tcl-tv-debloat devices
   ```
2. Run a read-only scan:
   ```sh
   tcl-tv-debloat scan --serial YOUR_ADB_SERIAL --out inventory.json
   ```
3. Optional: inspect sensitive permissions or generate a sanitized Markdown report:
   ```sh
   tcl-tv-debloat audit --inventory inventory.json
   tcl-tv-debloat report --inventory inventory.json --out report.md
   ```
4. If no reviewed profile matches the firmware, export a sanitized profile draft and validate profiles:
   ```sh
   tcl-tv-debloat export-profile --inventory inventory.json --out profile-draft.json
   tcl-tv-debloat validate-catalog
   ```
5. Optional: add REA deep-analysis evidence:
   ```sh
   tcl-tv-debloat analyze --inventory inventory.json --out inventory-deep.json
   ```
   Use `inventory-deep.json` in Step 6 if this command succeeds.
6. Create `selection.json` with only approved packages. For example: `{"com.tcl.channelplus": "disable"}` (format example only, not a universal recommendation). Then save a preview:
   ```sh
   tcl-tv-debloat preview --inventory inventory.json --selection selection.json --out plan.json
   ```
   Add `--privacy tcl_bi_reporting tcl_diagnostics` only when the owner approves those [TCL reporting controls](privacy.md).
7. Review the saved preview with the owner. After approval, apply the plan:
   ```sh
   tcl-tv-debloat apply --plan plan.json --yes --out journal.json
   ```
   A failed command can still have changed the TV before the response was lost.
8. Check the exit code and every journal entry. Then run a fresh scan and compare before and after:
   ```sh
   tcl-tv-debloat scan --serial YOUR_ADB_SERIAL --out inventory-after.json
   tcl-tv-debloat diff --before inventory.json --after inventory-after.json
   ```
   The diff confirms package states and flags only. It does not confirm playback, remote operation, or stopped telemetry.

## Undo Changes

List saved recovery journals with `history`, then restore all changes or a specific subset of packages:

```sh
tcl-tv-debloat history
tcl-tv-debloat restore --journal journal.json
tcl-tv-debloat restore --journal journal.json --packages com.example.app
```

The `restore` command scans the TV again, prints a restoration preview, and asks for confirmation. Use `--yes` only when the owner approved that restoration. Firmware, version, identity, and state checks still apply.

Restoration returns each package to its recorded state, including Android default state 0. A conflict with a later change blocks restoration for review. Refer to [recovery](recovery.md) for interrupted operations and exported recovery bundles.
