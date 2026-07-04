#!/usr/bin/env python3
"""修复阿里云 ECS：宿主机 nginx 占用 80/443，导致 FinAgent 容器无法启动。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from deploy_aliyun import REMOTE_DIR, parse_config, ssh_exec  # noqa: E402


def main() -> None:
    import paramiko

    cfg = parse_config(ROOT / "阿里云域名和服务器配置.txt")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(cfg["host"], username=cfg["user"], password=cfg["password"], timeout=20)

    try:
        print("[diag] 端口占用")
        for cmd in [
            "ss -tlnp | grep -E ':80|:443|:8000' || netstat -tlnp | grep -E ':80|:443|:8000'",
            "systemctl is-active nginx 2>/dev/null || echo no-systemd-nginx",
            "docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'",
        ]:
            _, out, err = ssh_exec(client, cmd, timeout=30)
            print(out or err)

        print("\n[fix] 停止宿主机 nginx，释放 80/443...")
        for cmd in [
            "systemctl stop nginx 2>/dev/null || service nginx stop 2>/dev/null || true",
            "systemctl disable nginx 2>/dev/null || true",
        ]:
            ssh_exec(client, cmd, timeout=30)

        compose = "docker compose"
        _, out, _ = ssh_exec(client, "docker compose version >/dev/null 2>&1 && echo v2 || echo v1")
        if "v1" in out:
            compose = "docker-compose"

        print("[fix] 启动 FinAgent 栈...")
        cmds = [
            f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml up -d",
            f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml ps",
        ]
        for c in cmds:
            _, out, err = ssh_exec(client, c, timeout=300)
            print(out[-1500:] if out else err[-1500:])

        print("\n[verify] 本地探测...")
        for _ in range(12):
            _, out, _ = ssh_exec(client, "curl -sf http://127.0.0.1/ 2>/dev/null | head -c 200")
            if out and ("FinAgent" in out or "finagent" in out.lower() or "DOCTYPE html" in out):
                print("OK http://127.0.0.1/ ->", out[:120].replace("\n", " "))
                break
            time.sleep(3)
        else:
            _, out, _ = ssh_exec(client, "curl -sI http://127.0.0.1/ | head -5")
            print("WARN headers:", out)

        _, out, _ = ssh_exec(client, "curl -sf http://127.0.0.1:8000/health")
        print("health:", out.strip())
    finally:
        client.close()


if __name__ == "__main__":
    main()
