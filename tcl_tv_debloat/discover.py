"""Bounded local-network discovery for ADB-enabled TVs (RFC1918 /24 only)."""

from __future__ import annotations

import ipaddress
import socket
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed


def local_ipv4() -> str | None:
    """Determine the primary local IPv4 address without sending network traffic."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(('192.0.2.1', 1))
        ip = sock.getsockname()[0]
    except OSError:
        return None
    finally:
        sock.close()
    try:
        addr = ipaddress.IPv4Address(ip)
    except ValueError:
        return None
    return ip if addr.is_private and not addr.is_loopback else None


def private_subnet_hosts(local_ip: str) -> list[str]:
    """Return all host IPs in the /24 subnet of a private IPv4 address, excluding local_ip."""
    addr = ipaddress.IPv4Address(local_ip)
    if not addr.is_private or addr.is_loopback:
        raise ValueError('Discovery is limited to private local IPv4 networks.')
    network = ipaddress.IPv4Network(f'{local_ip}/24', strict=False)
    return [str(host) for host in network.hosts() if str(host) != local_ip]


def probe_tcp(ip: str, port: int, timeout: float) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        return sock.connect_ex((ip, port)) == 0
    except OSError:
        return False
    finally:
        sock.close()


def discover_adb_hosts(
    *,
    port: int = 5555,
    timeout: float = 0.35,
    max_workers: int = 64,
    local_ip: str | None = None,
    probe=probe_tcp,
    cancel: threading.Event | None = None,
    on_progress=None,
) -> dict:
    """Probe the local private /24 subnet for hosts listening on the ADB port."""
    if not 1 <= port <= 65535:
        raise ValueError('Port must be between 1 and 65535.')
    ip = local_ip or local_ipv4()
    if not ip:
        return {'subnet': None, 'port': port, 'candidates': [], 'message': 'No private local IPv4 network detected.'}
    hosts = private_subnet_hosts(ip)
    subnet = str(ipaddress.IPv4Network(f'{ip}/24', strict=False))
    candidates: list[dict] = []
    scanned = 0
    if on_progress:
        on_progress({'stage': 'discover', 'completed': 0, 'total': len(hosts), 'message': f'Scanning {subnet}…'})
    with ThreadPoolExecutor(max_workers=min(max_workers, max(1, len(hosts)))) as pool:
        futures = {pool.submit(probe, host, port, timeout): host for host in hosts}
        for future in as_completed(futures):
            scanned += 1
            host = futures[future]
            if cancel and cancel.is_set():
                for pending in futures:
                    pending.cancel()
                break
            try:
                if future.result():
                    try:
                        hostname = socket.gethostbyaddr(host)[0]
                    except OSError:
                        hostname = None
                    candidates.append({'address': f'{host}:{port}', 'ip': host, 'port': port, 'hostname': hostname})
            except Exception:
                continue
            if on_progress and (scanned % 24 == 0 or scanned == len(hosts)):
                on_progress(
                    {
                        'stage': 'discover',
                        'completed': scanned,
                        'total': len(hosts),
                        'message': f'Scanning {subnet} ({len(candidates)} found)…',
                    }
                )
    candidates.sort(key=lambda item: ipaddress.IPv4Address(item['ip']))
    status = 'cancelled' if (cancel and cancel.is_set()) else 'complete'
    return {
        'status': status,
        'subnet': subnet,
        'port': port,
        'candidates': candidates,
        'message': (
            f'Found {len(candidates)} device(s) listening on port {port} in {subnet}.'
            if candidates
            else f'No devices found listening on port {port} in {subnet}.'
        ),
    }
