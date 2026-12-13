"""Small bounded ADB adapter. All Android shell arguments are conservative tokens."""

import ipaddress
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

TOKEN = re.compile(r'^[A-Za-z0-9_./:@=+\[\]-]+$')
APK_PATH = re.compile(r'/[A-Za-z0-9_./~@=+-]+\.apk')
PACKAGE = re.compile(r'^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*$')


def address(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError('Use a numeric IP address and port.')
    match = re.fullmatch(r'(\[[0-9a-fA-F:]+\]|[0-9.]+):([0-9]+)', value)
    if not match:
        raise ValueError('Use a numeric IP address and port, for example 192.168.1.100:5555.')
    ipaddress.ip_address(match[1].strip('[]'))
    if not 1 <= int(match[2]) <= 65535:
        raise ValueError('Port must be between 1 and 65535.')
    return value


class Adb:
    def __init__(self, command=None, env=None, timeout: float = 30, device_cache_ttl: float = 5.0):
        self.command = list(command) if command else [shutil.which('adb') or 'adb']
        self.env = {**os.environ, **(env or {})}
        self.timeout = timeout
        self.device_cache_ttl = device_cache_ttl
        self._authorized_serials: set[str] = set()
        self._authorized_at: float = 0.0

    def _invalidate_devices(self) -> None:
        self._authorized_serials.clear()
        self._authorized_at = 0.0

    def _run(self, args, *, stdin=None) -> str:
        try:
            result = subprocess.run(
                self.command + list(args),
                input=stdin,
                text=True,
                capture_output=True,
                env=self.env,
                timeout=self.timeout,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            self._invalidate_devices()
            raise RuntimeError('ADB unavailable or timed out.') from e
        if result.returncode:
            self._invalidate_devices()
            raise RuntimeError((result.stderr or result.stdout or 'ADB command failed.').strip())
        return result.stdout.replace('\r\n', '\n').strip()

    def version(self) -> str:
        return self._run(['version'])

    def devices(self) -> list[dict[str, str]]:
        out = []
        authorized: set[str] = set()
        for line in self._run(['devices', '-l']).splitlines():
            fields = line.split()
            if len(fields) >= 2 and fields[1] in ('device', 'unauthorized', 'offline', 'recovery', 'sideload'):
                out.append({'serial': fields[0], 'state': fields[1], 'description': ' '.join(fields[2:])})
                if fields[1] == 'device':
                    authorized.add(fields[0])
        self._authorized_serials = authorized
        self._authorized_at = time.monotonic()
        return out

    def _target(self, serial: str) -> str:
        if not isinstance(serial, str) or not TOKEN.fullmatch(serial) or serial.startswith('-'):
            raise ValueError('Invalid device identifier.')
        now = time.monotonic()
        if (
            self.device_cache_ttl > 0
            and serial in self._authorized_serials
            and (now - self._authorized_at) < self.device_cache_ttl
        ):
            return serial
        if not any(d['serial'] == serial and d['state'] == 'device' for d in self.devices()):
            raise ValueError('Select a connected, authorized device.')
        return serial

    def connect(self, value: str) -> str:
        self._invalidate_devices()
        out = self._run(['connect', address(value)])
        if 'connected to' not in out:
            raise RuntimeError(out or 'Connection failed.')
        return out

    def pair(self, value: str, code: str) -> None:
        self._invalidate_devices()
        address(value)
        if not isinstance(code, str) or not re.fullmatch(r'[0-9]{6}', code):
            raise ValueError('Pairing code must have six digits.')
        try:
            out = self._run(['pair', value], stdin=code + '\n')
        except RuntimeError:
            raise RuntimeError('ADB pairing failed. Check the TV and pairing port.') from None
        if 'Successfully paired' not in out:
            raise RuntimeError('ADB pairing failed. Check the TV and pairing port.')

    def shell(self, serial: str, args) -> str:
        if not args or any(not isinstance(a, str) or not TOKEN.fullmatch(a) for a in args):
            raise ValueError('Invalid Android command argument.')
        return self._run(['-s', self._target(serial), 'shell', *args])

    def pull(self, serial: str, remote: str, local: Path) -> None:
        if not isinstance(remote, str) or not APK_PATH.fullmatch(remote) or '..' in remote.split('/'):
            raise ValueError('Invalid APK path.')
        self._run(['-s', self._target(serial), 'pull', remote, str(local)])
