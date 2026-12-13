"""Permission audit radar and sanitized Markdown report generation."""

from __future__ import annotations

from .inventory import diff_inventories

PERMISSION_GROUPS: dict[str, dict] = {
    'microphone_camera': {
        'label': 'Microphone & Camera',
        'permissions': {
            'android.permission.RECORD_AUDIO',
            'android.permission.CAMERA',
        },
    },
    'location': {
        'label': 'Location',
        'permissions': {
            'android.permission.ACCESS_FINE_LOCATION',
            'android.permission.ACCESS_COARSE_LOCATION',
            'android.permission.ACCESS_BACKGROUND_LOCATION',
        },
    },
    'usage_logs': {
        'label': 'Usage & Diagnostics',
        'permissions': {
            'android.permission.PACKAGE_USAGE_STATS',
            'android.permission.READ_LOGS',
            'android.permission.DUMP',
            'android.permission.GET_TASKS',
        },
    },
    'identity_accounts': {
        'label': 'Accounts & Device Identity',
        'permissions': {
            'android.permission.GET_ACCOUNTS',
            'android.permission.READ_PHONE_STATE',
            'android.permission.READ_CONTACTS',
        },
    },
    'background_overlay': {
        'label': 'Boot & Screen Overlay',
        'permissions': {
            'android.permission.RECEIVE_BOOT_COMPLETED',
            'android.permission.SYSTEM_ALERT_WINDOW',
        },
    },
}


def audit_permissions(inv: dict) -> dict:
    """Summarize sensitive granted/requested permissions held by enabled apps."""
    groups = {}
    for group_id, meta in PERMISSION_GROUPS.items():
        perms = meta['permissions']
        matched = []
        for p in inv.get('packages', []):
            # Focus on active/enabled apps (states 0 and 1, or unknown state)
            if p.get('enabled_state') in (2, 3, 4):
                continue
            granted = sorted(perms.intersection(p.get('granted_permissions') or []))
            requested = sorted(perms.intersection(p.get('adb_requested_permissions') or []))
            if granted or requested:
                matched.append(
                    {
                        'package': p['package'],
                        'label': p.get('label', p['package']),
                        'category': p.get('category', 'unknown'),
                        'disable_eligible': bool(p.get('disable_eligible')),
                        'granted': granted,
                        'requested': requested,
                    }
                )
        matched.sort(key=lambda item: (not item['granted'], item['package']))
        groups[group_id] = {
            'id': group_id,
            'label': meta['label'],
            'count': len(matched),
            'granted_count': sum(1 for m in matched if m['granted']),
            'packages': matched,
        }
    return {
        'total_packages': len(inv.get('packages', [])),
        'enabled_packages': sum(1 for p in inv.get('packages', []) if p.get('enabled_state') in (0, 1)),
        'disabled_packages': sum(1 for p in inv.get('packages', []) if p.get('enabled_state') in (2, 3, 4)),
        'groups': groups,
    }


def generate_markdown_report(inv: dict, *, before: dict | None = None, include_identifiers: bool = False) -> str:
    """Render a clean, sanitized Markdown audit report from an inventory (and optional before-scan diff)."""
    d = inv.get('device') or {}
    pkgs = inv.get('packages') or []
    audit = audit_permissions(inv)
    lines = [
        f'# TV Audit Report — {d.get("manufacturer") or "Unknown"} {d.get("model") or d.get("product") or "TV"}',
        '',
        '## Device Summary',
        '',
        f'- **Manufacturer:** {d.get("manufacturer") or "Unknown"}',
        f'- **Model / Product:** {d.get("model") or "Unknown"} (`{d.get("product") or "unknown"}`)',
        f'- **Android:** {d.get("android") or "Unknown"}',
        f'- **Firmware fingerprint:** `{d.get("fingerprint") or "unknown"}`',
        f'- **Captured at:** {inv.get("captured_at") or "unknown"}',
        f'- **Scan status:** {inv.get("status") or "unknown"}',
    ]
    if include_identifiers:
        lines.append(f'- **ADB serial:** `{d.get("serial") or "unknown"}`')
        if d.get('hardware_id'):
            lines.append(f'- **Hardware ID:** `{d["hardware_id"]}`')
    else:
        lines.append('- **Identifiers:** redacted (sanitized report)')

    health = inv.get('health')
    if health:
        parts = []
        if health.get('mem_total_mb') and health.get('mem_available_mb') is not None:
            parts.append(f'RAM {health["mem_available_mb"]} MB free / {health["mem_total_mb"]} MB')
        if health.get('storage_total_mb') and health.get('storage_available_mb') is not None:
            parts.append(
                f'Storage {health["storage_available_mb"] / 1024:.1f} GB free / {health["storage_total_mb"] / 1024:.1f} GB'
            )
        if parts:
            lines.append(f'- **Resources:** {" · ".join(parts)}')

    cats = {'optional': 0, 'protected': 0, 'review': 0, 'unknown': 0}
    for p in pkgs:
        cat = p.get('category', 'unknown')
        cats[cat] = cats.get(cat, 0) + 1

    lines += [
        '',
        '## Package Breakdown',
        '',
        f'- **Total scanned:** {len(pkgs)} ({audit["enabled_packages"]} enabled, {audit["disabled_packages"]} disabled)',
        f'- **Optional (reviewed match):** {cats["optional"]}',
        f'- **Protected:** {cats["protected"]}',
        f'- **Needs review:** {cats["review"]}',
        f'- **Unknown:** {cats["unknown"]}',
    ]

    controls = inv.get('privacy_controls') or []
    if controls:
        lines += ['', '## TCL Reporting Controls', '']
        for c in controls:
            val = c.get('current_value')
            state = (
                'Unavailable (read failed)'
                if c.get('read_status', 'complete') != 'complete' or 'current_value' not in c
                else 'Off (0)'
                if val == '0'
                else 'On (1)'
                if val == '1'
                else 'Not set (default)'
                if val is None
                else str(val)
            )
            lines.append(
                f'- **{c.get("label", c.get("control_id"))}** (`{c.get("key")}`): {state} · eligible={c.get("eligible")}'
            )

    lines += ['', '## Permission & Privacy Radar (Enabled Apps)', '']
    any_radar = False
    for group in audit['groups'].values():
        if not group['count']:
            continue
        any_radar = True
        lines.append(f'### {group["label"]} ({group["count"]} apps, {group["granted_count"]} granted)')
        lines.append('')
        for item in group['packages'][:20]:
            perms = ', '.join(p.removeprefix('android.permission.') for p in (item['granted'] or item['requested']))
            tag = 'granted' if item['granted'] else 'requested'
            lines.append(f'- **{item["label"]}** (`{item["package"]}`) [{item["category"]}] — {tag}: `{perms}`')
        if group['count'] > 20:
            lines.append(f'- _…and {group["count"] - 20} more_')
        lines.append('')
    if not any_radar:
        lines.append('_No enabled apps matched tracked sensitive permissions._')
        lines.append('')

    if before is not None:
        diff = diff_inventories(before, inv)
        lines += ['## Before vs After Diff', '']
        if diff['firmware_changed']:
            lines.append('- **Firmware changed:** yes')
            for k, v in diff['firmware_changes'].items():
                lines.append(f'  - `{k}`: `{v["before"]}` -> `{v["after"]}`')
        for label, key in [
            ('App state changes', 'state_changes'),
            ('TCL reporting flag changes', 'privacy_changes'),
            ('App version updates', 'version_changes'),
            ('Added packages', 'packages_added'),
            ('Removed packages', 'packages_removed'),
        ]:
            items = diff[key]
            if items:
                lines.append(f'- **{label}:** {len(items)}')
                for item in items[:30]:
                    pkg = item.get('package') or item.get('control_id')
                    if 'before' in item and 'after' in item:
                        lines.append(f'  - `{pkg}`: `{item["before"]}` -> `{item["after"]}`')
                    else:
                        lines.append(f'  - `{pkg}`')
        if diff['privacy_unavailable']:
            lines.append('- **Unavailable for comparison:** ' + ', '.join(diff['privacy_unavailable']))
        elif not diff['firmware_changed'] and all(v == 0 for v in diff['summary'].values()):
            lines.append('_No differences detected between the two scans._')
        lines.append('')

    return '\n'.join(lines).rstrip() + '\n'
