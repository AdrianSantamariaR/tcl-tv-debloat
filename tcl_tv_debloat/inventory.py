"""Read-only snapshots and deliberately narrow guidance matching."""

import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

from .adb import PACKAGE


def record():
    return {'schema_version': 1, 'id': str(uuid.uuid4()), 'captured_at': datetime.now(UTC).isoformat()}


VALID_CATEGORIES = {'protected', 'optional', 'review'}
FORBIDDEN_PROFILE_KEYS = {'hardware_id', 'serial', 'device_id', 'mac_address'}


def load_catalog(user_profiles_dir: Path | None = None, *, profile_errors: list[str] | None = None):
    root = Path(__file__).parent / 'data'
    catalog = json.loads((root / 'catalog.json').read_text(encoding='utf-8'))
    catalog['profiles'] = [
        json.loads(p.read_text(encoding='utf-8')) for p in sorted((root / 'profiles').glob('*.json'))
    ]
    if user_profiles_dir is not None:
        user_dir = Path(user_profiles_dir).expanduser()
        if user_dir.is_dir():
            for path in sorted(user_dir.glob('*.json')):
                try:
                    profile = json.loads(path.read_text(encoding='utf-8'))
                except (OSError, ValueError) as error:
                    if profile_errors is not None:
                        profile_errors.append(f'{path.name}: {error}')
                    continue
                errors = validate_catalog({**catalog, 'profiles': [profile]})
                if not errors:
                    catalog['profiles'].append(profile)
                elif profile_errors is not None:
                    profile_errors.extend(f'{path.name}: {error}' for error in errors)
    return catalog


def validate_catalog(catalog: dict) -> list[str]:
    """Validate catalog.json and all loaded firmware profiles. Returns a list of error strings."""
    from .privacy import CONTROLS

    errors: list[str] = []
    if not isinstance(catalog, dict) or catalog.get('schema_version') != 1:
        errors.append('Catalog must be a dict with schema_version == 1.')
        return errors
    packages = catalog.get('packages')
    if not isinstance(packages, dict) or not packages:
        errors.append('Catalog packages must be a non-empty mapping.')
    else:
        for name, entry in packages.items():
            if not isinstance(name, str) or not PACKAGE.fullmatch(name):
                errors.append(f'Invalid catalog package name: {name!r}')
            if not isinstance(entry, dict):
                errors.append(f'Catalog entry must be a dict: {name}')
                continue
            if not isinstance(entry.get('label'), str) or not entry['label'].strip():
                errors.append(f'Catalog entry missing label: {name}')
            if not isinstance(entry.get('purpose'), str) or not entry['purpose'].strip():
                errors.append(f'Catalog entry missing purpose: {name}')
            if 'features' in entry and not isinstance(entry['features'], list):
                errors.append(f'Catalog entry features must be a list: {name}')
            if 'protected' in entry and not isinstance(entry['protected'], bool):
                errors.append(f'Catalog entry protected must be a bool: {name}')
    profiles = catalog.get('profiles', [])
    if not isinstance(profiles, list):
        errors.append('Catalog profiles must be a list.')
        return errors
    for idx, profile in enumerate(profiles):
        label = profile.get('name', f'profile[{idx}]') if isinstance(profile, dict) else f'profile[{idx}]'
        if not isinstance(profile, dict) or profile.get('schema_version') != 1:
            errors.append(f'{label}: must be a dict with schema_version == 1.')
            continue
        for key in ('name', 'manufacturer', 'product', 'fingerprint'):
            if not isinstance(profile.get(key), str) or not profile[key].strip():
                errors.append(f'{label}: missing required field {key!r}.')
        leaked = FORBIDDEN_PROFILE_KEYS.intersection(profile.keys())
        if leaked:
            errors.append(f'{label}: must not contain per-device identifiers {sorted(leaked)}.')
        controls = profile.get('privacy_controls', [])
        if not isinstance(controls, list):
            errors.append(f'{label}: privacy_controls must be a list.')
            controls = []
        for control_id in controls:
            if not isinstance(control_id, str) or control_id not in CONTROLS:
                errors.append(f'{label}: unknown privacy control {control_id!r}.')
        rules = profile.get('rules')
        if not isinstance(rules, dict) or not rules:
            errors.append(f'{label}: rules must be a non-empty mapping.')
            continue
        if not isinstance(profile.get('privacy_requires_all_owners', False), bool):
            errors.append(f'{label}: privacy_requires_all_owners must be a bool.')
        findings = profile.get('privacy_evidence', {})
        if not isinstance(findings, dict):
            errors.append(f'{label}: privacy_evidence must be a mapping.')
            findings = {}
        for ident, finding in findings.items():
            if (
                ident not in controls
                or not isinstance(finding, dict)
                or not isinstance(finding.get('reason'), str)
                or not isinstance(finding.get('evidence'), list)
                or not all(isinstance(item, str) for item in finding['evidence'])
            ):
                errors.append(f'{label}: invalid privacy evidence for {ident!r}.')
        for pkg, rule in rules.items():
            if not isinstance(pkg, str) or not PACKAGE.fullmatch(pkg):
                errors.append(f'{label}: invalid package name {pkg!r}.')
            if not isinstance(rule, dict):
                errors.append(f'{label}: rule for {pkg} must be a dict.')
                continue
            if not isinstance(rule.get('category'), str) or rule['category'] not in VALID_CATEGORIES:
                errors.append(f'{label}: invalid category {rule.get("category")!r} for {pkg}.')
            if 'base_apk_sha256' in rule and (
                not isinstance(rule['base_apk_sha256'], str)
                or not re.fullmatch(r'[0-9a-f]{64}', rule['base_apk_sha256'])
            ):
                errors.append(f'{label}: invalid base_apk_sha256 for {pkg}.')
            if type(rule.get('version_code')) is not int:
                errors.append(f'{label}: version_code must be int for {pkg}.')
            if not isinstance(rule.get('version_name'), str) or not rule['version_name'].strip():
                errors.append(f'{label}: version_name must be non-empty str for {pkg}.')
    return errors


def export_profile_draft(inv: dict) -> dict:
    """Create a sanitized firmware profile skeleton from a scanned inventory (no serial/hardware_id)."""
    device = inv.get('device') or {}
    for key in ('manufacturer', 'product', 'fingerprint'):
        if not isinstance(device.get(key), str) or not device[key].strip():
            raise ValueError(f'Inventory is missing device {key}; cannot build profile draft.')
    android = device.get('android') or 'unknown'
    model = device.get('model') or device['product']
    rules = {}
    for p in sorted(inv.get('packages', []), key=lambda item: item.get('package', '')):
        name = p.get('package')
        if not isinstance(name, str) or not PACKAGE.fullmatch(name):
            continue
        if (
            type(p.get('version_code')) is not int
            or not isinstance(p.get('version_name'), str)
            or not p['version_name']
        ):
            continue
        # Never auto-mark packages as optional without human review.
        category = 'protected' if p.get('category') == 'protected' else 'review'
        rules[name] = {
            'version_code': p['version_code'],
            'version_name': p['version_name'],
            'category': category,
            'reason': p.get('reason') or p.get('purpose') or 'Observed on device; review before enabling changes.',
            'features': list(p.get('features') or []),
            'verification': 'observed',
            'provenance': 'Sanitized draft exported from local inventory; requires review before marking optional.',
        }
    return {
        'schema_version': 1,
        'name': f'{device["manufacturer"]} {model} Android {android} draft',
        'manufacturer': device['manufacturer'],
        'product': device['product'],
        'fingerprint': device['fingerprint'],
        'verification': 'observed',
        'rules': rules,
    }


def identity(adb, serial):
    props = {
        'hardware_id': 'ro.serialno',
        'manufacturer': 'ro.product.manufacturer',
        'product': 'ro.product.name',
        'model': 'ro.product.model',
        'fingerprint': 'ro.build.fingerprint',
        'android': 'ro.build.version.release',
    }
    result = {'serial': serial}
    for name, prop in props.items():
        result[name] = adb.shell(serial, ['getprop', prop]) or None
    user_raw = adb.shell(serial, ['am', 'get-current-user'])
    user_lines = [line.strip() for line in user_raw.splitlines() if line.strip()]
    if not user_lines or not user_lines[-1].isdigit():
        raise ValueError('Could not determine active Android user.')
    result['active_user'] = int(user_lines[-1])
    return result


def parse_package(name, text):
    def find(pattern, convert=str):
        m = re.search(pattern, text, re.M)
        return convert(m[1]) if m else None

    # Updated system apps also have a factory copy under Hidden system packages.
    # Its version and enabled state do not describe the installed application.
    text = re.split(r'^Hidden system packages:\s*$', text, maxsplit=1, flags=re.M)[0]
    installed = re.search(r'^Packages:\s*$', text, re.M)
    if installed:
        text = text[installed.end() :]
    # Per-package dumps may contain resolver entries before Packages. Use the installed block.
    blocks = list(re.finditer(r'^[ \t]*Package \[' + re.escape(name) + r'\].*$', text, re.M))
    if blocks:
        text = text[blocks[-1].start() :]
        next_block = re.search(r'\n[ \t]*Package \[', text)
        if next_block:
            text = text[: next_block.start()]
    users = re.search(r'^[ \t]*User \d+:', text, re.M)
    global_permissions = text[: users.start()] if users else text
    user_zero = re.search(r'^[ \t]*User 0:.*?(?=^[ \t]*User \d+:|\Z)', text, re.M | re.S)
    permission_text = global_permissions + (user_zero[0] if user_zero else '')
    package = {
        'package': name,
        'version_code': find(r'\bversionCode=(\d+)', int),
        'version_name': find(r'\bversionName=([^\r\n]+)'),
        'enabled_state': find(r'User 0:[^\r\n]*\benabled=([0-4])\b', int),
        # Android 13+ renamed userId= to appId= in dumpsys package output.
        'uid': find(r'\b(?:userId|appId)=(\d+)', int),
        'shared_uid': find(r'\bsharedUser=([^\r\n]+)'),
        'granted_permissions': sorted(set(re.findall(r'([\w.]+): granted=true', permission_text))),
        'adb_requested_permissions': re.findall(
            r'^\s+([\w.]+)\s*$',
            (
                text.split('requested permissions:', 1)[1].split('install permissions:', 1)[0]
                if 'requested permissions:' in text
                else ''
            ),
            re.M,
        ),
        'device_paths': [],
        'limitations': [],
        'evidence': [],
    }
    if any(package[k] is None for k in ('version_code', 'version_name', 'enabled_state', 'uid')):
        package['limitations'].append('Incomplete package metadata or user 0 state.')
    if not user_zero or not re.search(r'\binstalled=true\b', user_zero[0].splitlines()[0]):
        package['limitations'].append('Installation for Android user 0 could not be confirmed.')
    return package


def match_guidance(package, device, catalog):
    desc = catalog.get('packages', {}).get(package['package'], {})
    result = {
        'label': desc.get('label', package['package']),
        'purpose': desc.get('purpose', 'No reviewed description. Leave unchanged until reviewed.'),
        'features': desc.get('features', []),
        'category': 'protected'
        if desc.get('protected') or package.get('uid') in (0, 1000) or package.get('shared_uid')
        else ('review' if desc else 'unknown'),
        'disable_eligible': False,
        'guidance_level': 'description' if desc else 'unknown',
        'verification': 'unreviewed',
    }
    for profile in catalog.get('profiles', []):
        if not all(device.get(k) and device[k] == profile.get(k) for k in ('manufacturer', 'product', 'fingerprint')):
            continue
        rule = profile.get('rules', {}).get(package['package'])
        if not rule:
            continue
        if result['guidance_level'] != 'exact_firmware' and all(
            package.get(k) is not None for k in ('version_code', 'version_name')
        ):
            result['version_mismatch'] = True
        if any(package.get(k) != rule.get(k) or package.get(k) is None for k in ('version_code', 'version_name')):
            continue
        result.pop('version_mismatch', None)
        if result['category'] != 'protected':
            result['category'] = rule['category']
        result.update(
            guidance_level='exact_firmware',
            verification=rule.get('verification', 'observed'),
            features=rule.get('features', result['features']),
        )
        result['reason'] = rule.get('reason', '')
        result['provenance'] = rule.get('provenance', '')
        if 'base_apk_sha256' in rule:
            result['reference_base_apk_sha256'] = rule['base_apk_sha256']
        result['reviewed_selectors'] = rule.get('reviewed_selectors', [])
        result['disable_eligible'] = (
            result['category'] == 'optional'
            and type(package.get('uid')) is int
            and package['uid'] >= 0
            and type(package.get('enabled_state')) is int
            and package['enabled_state'] in range(5)
            and not package.get('limitations')
            and device.get('active_user') == 0
        )
    return result


def scan(adb, serial, catalog, *, on_progress=None, cancel=None):
    device = identity(adb, serial)
    inv = {
        **record(),
        'status': 'complete',
        'device': device,
        'coverage': {'installed_packages': 0, 'scanned_packages': 0, 'scope': 'Android user 0'},
        'packages': [],
        'errors': [],
    }
    names = []
    for line in adb.shell(serial, ['pm', 'list', 'packages', '--user', '0']).splitlines():
        name = line.removeprefix('package:').strip()
        if PACKAGE.fullmatch(name) and name not in names:
            names.append(name)
        else:
            inv['errors'].append('Unrecognized package-list entry.')
            inv['status'] = 'partial'
    inv['coverage']['installed_packages'] = len(names)
    for n, name in enumerate(names):
        if cancel and cancel.is_set():
            inv['status'] = 'cancelled'
            break
        if on_progress:
            on_progress({'stage': 'packages', 'completed': n, 'total': len(names), 'message': 'Reading ' + name})
        p = parse_package(name, '')
        try:
            p = parse_package(name, adb.shell(serial, ['dumpsys', 'package', name]))
            p['device_paths'] = [
                s.removeprefix('package:').strip()
                for s in adb.shell(serial, ['pm', 'path', name]).splitlines()
                if s.startswith('package:')
            ]
        except (RuntimeError, ValueError) as e:
            p['limitations'].append(str(e))
        if p['limitations']:
            inv['status'] = 'partial'
        p.update(match_guidance(p, device, catalog))
        inv['packages'].append(p)
    inv['coverage']['scanned_packages'] = len(inv['packages'])
    if inv['status'] == 'cancelled':
        inv['privacy_controls'] = []
    else:
        if adb.shell(serial, ['getprop', 'ro.build.fingerprint']) != device['fingerprint']:
            inv['status'] = 'partial'
            inv['errors'].append('Firmware changed during scan. Scan again.')
            for p in inv['packages']:
                p['disable_eligible'] = False
                p['limitations'].append('Inconsistent firmware snapshot.')
        from .privacy import snapshot

        inv['privacy_controls'] = snapshot(adb, serial, device, inv['packages'], catalog)
        if inv['errors']:
            for control in inv['privacy_controls']:
                control['eligible'] = False
        health = device_health(adb, serial)
        if health:
            inv['health'] = health
    if on_progress:
        on_progress(
            {
                'stage': 'scan_complete',
                'completed': len(inv['packages']),
                'total': len(names),
                'message': 'Inventory saved; no changes made.',
            }
        )
    return inv


def device_health(adb, serial) -> dict | None:
    """Best-effort read-only RAM and /data storage snapshot. Never blocks or fails a scan."""
    health: dict = {}
    try:
        meminfo = adb.shell(serial, ['cat', '/proc/meminfo'])
        total = re.search(r'^MemTotal:\s*(\d+)\s*kB', meminfo, re.M)
        avail = re.search(r'^MemAvailable:\s*(\d+)\s*kB', meminfo, re.M)
        if total:
            health['mem_total_mb'] = round(int(total[1]) / 1024)
        if avail:
            health['mem_available_mb'] = round(int(avail[1]) / 1024)
    except (RuntimeError, ValueError):
        pass
    try:
        df_out = adb.shell(serial, ['df', '-k', '/data'])
        lines = [line.split() for line in df_out.splitlines() if line.strip()]
        if len(lines) >= 2:
            row = lines[-1]
            # Standard df -k columns: Filesystem 1K-blocks Used Available Use% Mounted
            nums = [int(col) for col in row[1:4] if col.isdigit()]
            if len(nums) == 3:
                health['storage_total_mb'] = round(nums[0] / 1024)
                health['storage_available_mb'] = round(nums[2] / 1024)
    except (RuntimeError, ValueError):
        pass
    return health or None


def diff_inventories(before: dict, after: dict) -> dict:
    """Compare two inventories to detect app state changes, updates, and OTA/privacy drift."""
    if any(inv.get('status') == 'cancelled' or inv.get('errors') for inv in (before, after)):
        raise ValueError('Cannot compare cancelled or inconsistent scans. Scan again.')
    b_dev = before.get('device') or {}
    a_dev = after.get('device') or {}
    firmware_changes = {}
    for key in ('manufacturer', 'product', 'model', 'android', 'fingerprint'):
        if b_dev.get(key) != a_dev.get(key):
            firmware_changes[key] = {'before': b_dev.get(key), 'after': a_dev.get(key)}

    b_pkgs = {p['package']: p for p in before.get('packages', [])}
    a_pkgs = {p['package']: p for p in after.get('packages', [])}
    added = [
        {
            'package': name,
            'label': a_pkgs[name].get('label', name),
            'version_code': a_pkgs[name].get('version_code'),
            'version_name': a_pkgs[name].get('version_name'),
            'enabled_state': a_pkgs[name].get('enabled_state'),
        }
        for name in sorted(set(a_pkgs) - set(b_pkgs))
    ]
    removed = [
        {
            'package': name,
            'label': b_pkgs[name].get('label', name),
            'version_code': b_pkgs[name].get('version_code'),
            'version_name': b_pkgs[name].get('version_name'),
        }
        for name in sorted(set(b_pkgs) - set(a_pkgs))
    ]
    state_changes = []
    version_changes = []
    for name in sorted(set(b_pkgs) & set(a_pkgs)):
        bp, ap = b_pkgs[name], a_pkgs[name]
        label = ap.get('label') or bp.get('label') or name
        if bp.get('enabled_state') != ap.get('enabled_state'):
            state_changes.append(
                {
                    'package': name,
                    'label': label,
                    'before': bp.get('enabled_state'),
                    'after': ap.get('enabled_state'),
                }
            )
        if bp.get('version_code') != ap.get('version_code') or bp.get('version_name') != ap.get('version_name'):
            version_changes.append(
                {
                    'package': name,
                    'label': label,
                    'before': {'version_code': bp.get('version_code'), 'version_name': bp.get('version_name')},
                    'after': {'version_code': ap.get('version_code'), 'version_name': ap.get('version_name')},
                }
            )

    b_priv = {c['control_id']: c for c in before.get('privacy_controls', []) if 'control_id' in c}
    a_priv = {c['control_id']: c for c in after.get('privacy_controls', []) if 'control_id' in c}
    privacy_changes = []
    privacy_unavailable = []
    for cid in sorted(set(b_priv) | set(a_priv)):
        if any(
            cid not in controls
            or 'current_value' not in controls[cid]
            or controls[cid].get('read_status', 'complete') != 'complete'
            for controls in (b_priv, a_priv)
        ):
            privacy_unavailable.append(cid)
            continue
        bv = b_priv[cid]['current_value']
        av = a_priv[cid]['current_value']
        if bv != av:
            privacy_changes.append(
                {
                    'control_id': cid,
                    'label': a_priv.get(cid, b_priv.get(cid, {})).get('label', cid),
                    'before': bv,
                    'after': av,
                }
            )

    return {
        'before_id': before.get('id'),
        'after_id': after.get('id'),
        'before_captured_at': before.get('captured_at'),
        'after_captured_at': after.get('captured_at'),
        'firmware_changed': bool(firmware_changes),
        'firmware_changes': firmware_changes,
        'packages_added': added,
        'packages_removed': removed,
        'state_changes': state_changes,
        'version_changes': version_changes,
        'privacy_changes': privacy_changes,
        'privacy_unavailable': privacy_unavailable,
        'summary': {
            'added': len(added),
            'removed': len(removed),
            'state_changes': len(state_changes),
            'version_changes': len(version_changes),
            'privacy_changes': len(privacy_changes),
        },
    }
