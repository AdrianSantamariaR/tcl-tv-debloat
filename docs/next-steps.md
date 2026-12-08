# Product Roadmap

## Available Features

- A four-step **Connect → Choose → Review → Result** browser workflow with EN/ES language toggle and Light/Dark theme toggle.
- Automatic local-network discovery (`discover` / **Find on network**) for private `/24` LAN subnets.
- Automatic suggestions for **Keep my smart TV**, **Reduce TCL reporting**, and **HDMI & live TV**. Suggestions require review before apply.
- Individual app and reporting controls under **Advanced**, with category filter, state filter, Permission & Privacy Radar, and lazy-rendered technical details.
- Direct **Undo these changes**, per-package **Undo this app** (`--packages`), one-click ZIP recovery bundles, and **Compare two scans** (Before vs After / OTA drift).
- Sanitized firmware profile draft export (`export-profile`), user profiles directory (`~/.tcl-tv-debloat/profiles/`), catalog validator (`validate-catalog`), and sanitized Markdown audit reports (`report`).
- Optional functional checks and private report downloads tied to their source apply journal.
- A manual **Use TV without a Google account** guide for Basic TV setup. It explains factory-reset data loss before showing instructions. The app never resets the TV.

Basic TV supports HDMI, live TV, and limited preinstalled apps. Switching from full Google TV to Basic TV requires a manual factory reset that erases accounts, installed apps, app data, and settings. Recovery journals cannot undo a factory reset. After Basic TV setup, the app requires a fresh complete scan of the same TV before applying or restoring saved previews.

## Planned Work

- Add more verified TCL firmware profiles after confirming exact package versions, feature impact, and restoration.
- Evaluate additional privacy controls only when initial state, effect, recovery, and persistence are verified.
- Publish packaged releases to PyPI for one-command installation (`pipx install tcl-tv-debloat`).

Microphone, Wi-Fi, and Bluetooth steps remain manual. The **HDMI & live TV** goal does not disconnect networking. Automatic sensor/radio blocking, root access, firmware flashing, and replacement operating systems are outside project scope.

## Contributing

Refer to [CONTRIBUTING.md](../CONTRIBUTING.md). Run the test suite and use synthetic fixtures for browser checks. Do not assume real-TV compatibility from simulated runs. Keep personal inventories, identifiers, launch tokens, APKs, traffic captures, raw logs, and recovery journals outside public commits and releases.
