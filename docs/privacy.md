# Reduce Tracking

Select **Reduce TCL reporting** to review only reporting controls. Under **Advanced**, the shortcut **Reduce TCL tracking now** runs a fresh scan and applies supported TCL BI and diagnostic flags. It saves verified recovery and verifies each value. It makes zero package changes. You can also select individual controls alongside package choices through the standard preview and apply flow. These controls do not prove that all tracking, logs, cookies, or queued reports stopped.

Automatic reporting changes are available only for the reviewed TCL Android 12 firmware profiles and exact versions of the owner TCL applications. You can scan other TVs, but these switches stay disabled until their firmware is reviewed. On the 55C655, both controls require both TTVS and UserAgreement. On the 55P6K, BI requires TTVS and diagnostics requires both apps. Core TTVS stays enabled because it provides device services, updates, and casting.

| Control | Device-wide setting | Reviewed behavior |
| --- | --- | --- |
| TCL BI reporting | Global `gdpr_user_action` → `0` | Sets the reviewed TCL BI consent flag to off. An absent key is not treated as off. |
| TCL diagnostics | Global `tcl_diagnostic_status` → `0` | Sets the reviewed TCL diagnostic consent flag to off. |

Changing these flags does not prove that every service stops sending data. Other reporting paths, Firebase, cached data, and firmware differences are outside this scope.

A value of `0` displays as already off. An absent key displays as not set, not off. Unexpected values and read failures block automatic changes.

ADB returns the global settings list so the tool can distinguish a missing key from a literal `null`. The inventory retains only the two TCL values from that list. Execution checks hardware identity, firmware, active user, owner application versions, and current values before any write. It checks each setting again immediately before writing and verifies the result. Failed or interrupted commands keep a recovery journal.

Restoration returns the exact initial value. If a key was absent initially, restoration deletes the key. It does not invent an initial value of `1`. A later value outside the initial and applied values blocks restoration. The tool cannot detect another process that writes the same value after apply. Reporting settings apply device-wide, while package changes apply to Android user 0.

## Command-Line Selection

Select only the controls that you want. You can omit `--selection` for a privacy-only preview:

```sh
tcl-tv-debloat preview --inventory inventory.json --privacy tcl_bi_reporting tcl_diagnostics --out plan.json
tcl-tv-debloat apply --plan plan.json --out journal.json
tcl-tv-debloat restore --journal journal.json
```

Review the preview before you confirm. Older package-only inventories and journals stay usable for package changes. Rescan to include reporting settings. A package-subset restoration (`--packages`) restores only those packages and leaves reporting settings unchanged.

## Manual Controls on the TV

The browser links to manual TV controls that this app does not automate:

- Google [usage and diagnostics](https://support.google.com/android/answer/6078260?hl=es) controls Google diagnostic reporting only. It does not control third-party apps.
- Review or delete the [Google TV advertising ID](https://support.google.com/googletv/answer/13392198?hl=es). Resetting an ID and deleting an ID are different actions.
- Review Google account activity and ad preferences separately. Apps-only mode changes the home screen and does not prove that telemetry stopped.
- Review HbbTV, cookies, and third-party cookies in the TV privacy menus when available. This app does not change HbbTV cookie settings.
- Optional package choices for Samba, TCL Channels, LogKit, and Google Feedback are separate. Disabling an app keeps its data and does not erase cookies, past reports, or cloud records.

TCL describes connected TV data services in its [TV data information](https://www.tcl.com/eu/en/legal/data-act/user-information-on-tv). That document covers multiple configurations and does not prove that a specific TV sent a specific report.

## Network Verification

A passive capture on a computer on the same LAN sees local broadcasts and traffic to that computer. It misses direct TV Internet connections. Such a capture cannot prove that telemetry stopped. A full network check requires a capture point on the TV route to the Internet, such as a router capture or a mirrored switch port. Encrypted traffic can show destination hosts without showing payload contents.

Do not share traffic captures or personal recovery journals in public issues or pull requests. They can contain local identifiers and private traffic data.
