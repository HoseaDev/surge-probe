# surge-probe

[![CI](https://github.com/HoseaDev/surge-probe/actions/workflows/ci.yml/badge.svg)](https://github.com/HoseaDev/surge-probe/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | 简体中文

一个极小、无第三方依赖的 HTTP 端点，为 [Surge](https://nssurge.com) 中只能访问内网的策略（典型的是回家的 WireGuard 隧道）提供可靠的 `test-url`。

任何路径的 `GET` / `HEAD` 请求都返回 `204 No Content`，不带响应体。

## 解决什么问题

WireGuard 策略的 `allowed-ips` 只覆盖家里局域网时，它没有外网出口，Surge 默认的 `proxy-test-url` 通过它访问不到。常见做法是把 `test-url` 指向内网设备，通常是路由器管理页：

```ini
wg-home = wireguard, section-name=Home, test-url=http://192.168.50.1
```

很多嵌入式 Web 服务器在回应 `HEAD` 时仍然会带上响应体，Surge 会拒绝这种响应：

```
WARNING Unknown data read beyond response header: http://192.168.50.1
```

结果是隧道明明通着、流量正常，延迟测试却一直显示 **失败**，包含该策略的 `url-test` / `fallback` 策略组也会把它当作不可用。

`surge-probe` 提供一个行为规范的测试端点。

## 快速开始

在远端网络里任意一台常开的机器上运行（Mac mini、NAS、树莓派、家用服务器）：

```bash
git clone https://github.com/HoseaDev/surge-probe.git
cd surge-probe
docker compose up -d --build
```

检查：

```bash
docker compose ps                    # STATUS 应变为 healthy
curl -I http://127.0.0.1:8080/       # HTTP/1.1 204 No Content
```

然后在 Surge 配置里让策略指向它：

```ini
[Proxy]
wg-home = wireguard, section-name=Home, test-url=http://192.168.50.10:8080/, test-timeout=5
```

建议在路由器里给这台机器绑定固定 IP，避免地址变化后测试再次失败。

## 配置

通过环境变量或 `docker-compose.yml` 同目录下的 `.env` 文件设置（参考 [`.env.example`](.env.example)）。

| 变量 | 默认值 | 说明 |
|---|---|---|
| `HOST_PORT` | `8080` | 容器映射到宿主机的端口（仅 Compose） |
| `PROBE_HOST` | `0.0.0.0` | 服务绑定的地址 |
| `PROBE_PORT` | `8080` | 容器内服务监听的端口 |
| `PROBE_ACCESS_LOG` | `false` | 是否记录每个请求（`true` / `false`） |

## 不用 Docker 运行

只需要 Python 3.10+。

```bash
PYTHONPATH=src python -m surge_probe
# 或
pip install . && surge-probe
```

## 用 surge-cli 验证

```bash
surge-cli http probe http://192.168.50.10:8080/ wg-home   # Status: 204
surge-cli test-policy wg-home                             # 显示毫秒延迟，而不是 Failed
```

## 设计说明

- **只用标准库**：没有需要审计或更新的第三方依赖。
- **容器加固**：以 `nobody` 用户运行，只读文件系统，移除全部 capabilities，并启用 `no-new-privileges`。
- **优雅退出**：处理 `SIGTERM`，`docker stop` 会立即结束。
- **多架构镜像**：打 tag 发布时自动构建 `linux/amd64` 和 `linux/arm64` 镜像并推送到 GHCR。

## 开发

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
ruff check . && ruff format --check .
```

## 许可证

[MIT](LICENSE)
