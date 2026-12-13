"""Portable simulated device, never contacts ADB or a network."""

import json
import os
import sys
import time
from pathlib import Path

path = Path(os.environ['TV_FAKE_STATE'])
state = json.loads(path.read_text())
args = sys.argv[1:]
with path.with_name('commands.jsonl').open('a') as f:
    f.write(json.dumps(args) + '\n')
if state.get('delay'):
    time.sleep(state['delay'])
if args == ['version']:
    print('Android Debug Bridge version 1.0.41')
elif args[:1] == ['devices']:
    print('List of devices attached\nfixture-tv\tdevice model:Fixture\nlocked-tv\tunauthorized')
elif args[0] == 'connect':
    print('connected to ' + args[1])
elif args[0] == 'pair':
    sys.stdin.read()
    print('Successfully paired to ' + args[1])
elif 'pull' in args:
    if 'overlay' in args[-2]:
        print('Permission denied', file=sys.stderr)
        sys.exit(1)
    Path(args[-1]).write_bytes(b'fixture-apk')
else:
    cmd = args[3:]
    if cmd[0] == 'getprop':
        print(state['props'].get(cmd[1], ''))
    elif cmd == ['am', 'get-current-user']:
        print(state.get('user', 0))
    elif cmd[:4] == ['settings', '--user', '0', 'list']:
        if 'settings_read_stdout' in state:
            print(state['settings_read_stdout'])
            sys.exit(0)
        if state.get('fail_settings_read'):
            print('Permission denied', file=sys.stderr)
            sys.exit(1)
        print('\n'.join(k + '=' + v for k, v in {'device_provisioned': '1', **state.get('settings', {})}.items()))
    elif cmd[:3] == ['settings', '--user', '0'] and cmd[3] in ('put', 'delete'):
        if state.get('fail_settings_write'):
            print('Security exception', file=sys.stderr)
            sys.exit(1)
        settings = state.setdefault('settings', {})
        if cmd[3] == 'delete':
            settings.pop(cmd[5], None)
        else:
            settings[cmd[5]] = cmd[6]
        path.write_text(json.dumps(state))
        if state.get('lose_settings_response'):
            print('Transport closed', file=sys.stderr)
            sys.exit(1)
        print('Setting changed')
    elif cmd[:3] == ['pm', 'list', 'packages']:
        print('\n'.join('package:' + p for p in state['packages']))
    elif cmd[:2] == ['pm', 'path']:
        print('\n'.join('package:' + p for p in state['packages'][cmd[2]].get('paths', ['/system/app/example.apk'])))
    elif cmd[:2] == ['dumpsys', 'package']:
        p = state['packages'][cmd[2]]
        enabled = '' if p.get('enabled') is None else ' enabled=' + str(p['enabled'])
        print(
            'Package ['
            + cmd[2]
            + ']:\n  userId='
            + str(p.get('uid', 10100))
            + '\n  versionCode='
            + str(p['version_code'])
            + ' minSdk=23\n  versionName='
            + p['version_name']
            + '\n  User 0: installed='
            + ('true' if p.get('installed', True) else 'false')
            + ' hidden=false'
            + enabled
            + '\n  runtime permissions:\n    android.permission.INTERNET: granted=true'
        )
    elif cmd == ['cat', '/proc/meminfo']:
        print('MemTotal:        2097152 kB\nMemFree:          312000 kB\nMemAvailable:     819200 kB')
    elif cmd[:2] == ['df', '-k']:
        print(
            'Filesystem     1K-blocks    Used Available Use% Mounted on\n/dev/block/data  8388608 4194304   4194304  50% /data'
        )
    elif cmd[0] == 'pm' and cmd[1] in ['disable-user', 'default-state', 'enable', 'disable', 'disable-until-used']:
        name = cmd[-1]
        if state.get('fail_package') == name:
            print('Security exception', file=sys.stderr)
            sys.exit(1)
        state['packages'][name]['enabled'] = {
            'default-state': 0,
            'enable': 1,
            'disable': 2,
            'disable-user': 3,
            'disable-until-used': 4,
        }[cmd[1]]
        path.write_text(json.dumps(state))
        if state.get('lose_response'):
            print('Transport closed', file=sys.stderr)
            sys.exit(1)
        print('Package ' + name + ' new state')
    else:
        print('Unsupported fake command: ' + str(cmd), file=sys.stderr)
        sys.exit(1)
