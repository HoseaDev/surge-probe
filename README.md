# surge-probe

[![CI](https://github.com/HoseaDev/surge-probe/actions/workflows/ci.yml/badge.svg)](https://github.com/HoseaDev/surge-probe/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

English | [简体中文](README.zh-CN.md)

A tiny, dependency-free HTTP endpoint that gives [Surge](https://nssurge.com) a reliable `test-url` for policies that only reach a private network — typically a WireGuard tunnel back home.

Every `GET` or `HEAD` request, on any path, gets `204 No Content` with no body.

## The problem

A WireGuard policy whose `allowed-ips` cover only a home LAN has no Internet egress, so Surge's default `proxy-test-url` can't be reached through it. The usual workaround is to point `test-url` at a device on that LAN, often the router's admin page:

```ini
wg-home = wireguard, section-name=Home, test-url=http://192.168.50.1
```

Many embedded web servers send a body even in reply to `HEAD`. Surge rejects that response:

```
WARNING Unknown data read beyond response header: http://192.168.50.1
```

The tunnel works and traffic flows, yet the latency test always shows **Failed**, and `url-test` / `fallback` groups that contain the policy treat it as unavailable.

`surge-probe` provides a well-behaved endpoint to test against.

## Quick start

Run it on any always-on machine inside the remote network (Mac mini, NAS, Raspberry Pi, home server):

```bash
git clone https://github.com/HoseaDev/surge-probe.git
cd surge-probe
docker compose up -d --build
```

Check it:

```bash
docker compose ps                    # STATUS should become "healthy"
curl -I http://127.0.0.1:8080/       # HTTP/1.1 204 No Content
```

Then point the policy at it in your Surge profile:

```ini
[Proxy]
wg-home = wireguard, section-name=Home, test-url=http://192.168.50.10:8080/, test-timeout=5
```

Give the host a DHCP reservation on your router so its address doesn't change.

## Configuration

Set these in the environment or in a `.env` file next to `docker-compose.yml` (see [`.env.example`](.env.example)).

| Variable | Default | Description |
|---|---|---|
| `HOST_PORT` | `8080` | Host port the container is published on (Compose only) |
| `PROBE_HOST` | `0.0.0.0` | Address the server binds to |
| `PROBE_PORT` | `8080` | Port the server listens on inside the container |
| `PROBE_ACCESS_LOG` | `false` | Log every request (`true` / `false`) |

## Running without Docker

Requires Python 3.10+ and nothing else.

```bash
PYTHONPATH=src python -m surge_probe
# or
pip install . && surge-probe
```

## Verifying with surge-cli

```bash
surge-cli http probe http://192.168.50.10:8080/ wg-home   # Status: 204
surge-cli test-policy wg-home                             # a latency in ms, not "Failed"
```

## Design notes

- **Standard library only** — no third-party dependencies to audit or update.
- **Hardened container** — runs as `nobody` on a read-only filesystem with all capabilities dropped and `no-new-privileges`.
- **Graceful shutdown** — handles `SIGTERM`, so `docker stop` exits immediately.
- **Multi-arch images** — tagged releases publish `linux/amd64` and `linux/arm64` images to GHCR.

## Development

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
ruff check . && ruff format --check .
```

## License

[MIT](LICENSE)
