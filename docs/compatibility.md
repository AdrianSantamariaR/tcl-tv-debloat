# Compatibility and Evidence

## Televisions

An authorized ADB connection lets you scan many Google TV and Android TV devices. This project does not guarantee that every TCL TV exposes network or USB debugging. Android user 0 is the supported scope. An active user other than 0 blocks package changes.

The tool assigns each package to one of four categories:

| Category | Behavior |
| --- | --- |
| Protected | Core, mixed, or shared system package. Disabling is blocked. |
| Optional | Exact reviewed firmware and package version match. Individually selectable. |
| Needs review | Function or dependencies are not fully verified. Disabling is blocked. |
| Unknown | No reviewed guidance applies. Disabling is blocked. |

The TCL 55P6K profile matches manufacturer `TCL`, product `G10_4K_GB_NF_32BIT`, fingerprint `TCL/G10_4K_GB_NF_32BIT/G10:12/STT2.230203.001/AS12:user/release-keys`, and each recorded package version. A generic ADB model name does not prove the retail model. Other firmwares keep package descriptions without inheriting disable eligibility.

The privacy-only TCL 55C655 profile matches manufacturer `TCL`, product `G10_4K_GB`, fingerprint `TCL/G10_4K_GB/G10:12/STT2.230203.001/AS07:user/release-keys`, and the recorded TTVS and UserAgreement versions. Each control requires both versions at scan time and before each write. This profile permits no package changes. Both settings were applied, read back, restored to their exact initial states, and applied again on one device. Both remained at `0` after one reboot. Network traffic and all TV features remain unverified.

The inspected TTVS APK was version `106512 / 10.65.12_0c7383a_261112_overseaTV` with SHA-256 `15fa0608488f788afd106b3a426107685d57089be1a753f8338c614ea82cc71e`. Its `q.b.e(Context)` reads `gdpr_user_action` with default `1`. The BI `DataReport` observer updates its consent state when that value changes. The inspected UserAgreement APK was version `10927 / 1.09.27_7c74d6d_240624` with SHA-256 `2f893bcfa2508a9fe3eb0c39fa4a25ac5f52d223a59f7b087e9e63d98796a8c3`. Its `OverseaApiImpl.setDiagnosticStatus` writes `tcl_diagnostic_status` as `0` or `1`. TTVS also contains a diagnostic path that reads this setting. These observations do not establish which data leaves the TV.

The 55P6K package rules are based on static observation. They do not guarantee correct TV behavior after every selectable change. Other firmware profiles and functional tests of tuner, HDMI, remote, audio, casting, accessibility, streaming, and updates require community contributions.

TTVS provides core device services and reporting code. It stays protected. Disabling Samba UI does not prove that reporting in other packages stopped. The [Reduce tracking controls](privacy.md) automate only two reviewed TCL reporting flags on exact matching firmware and owner versions. Google and HbbTV controls stay manual. [TCL's general guide](https://support.tcl.com/en_US/us-googletv-setup-configuration/tcl-google-tv-settings-and-user-manual-guide) is not a complete tracking map.

## Computers

Python 3.11 or later is required. CI runs tests on Linux and Windows. Check the workflow results for current test status.

## Deep Analysis

Optional deep analysis requires REA, a full Java JDK 17 or later, and a compatible JADX provider. Refer to [deep analysis](deep-analysis.md) for prerequisites. If deep analysis fails, the standard inventory stays available.

Static findings describe manifest declarations and selected code. They do not prove that the TV sent data, that all tracking stopped, that signatures are verified, or that every dependency is known. Split APK coverage checks only the base APK. Inaccessible overlays stay in the ADB inventory with failed deep coverage.
