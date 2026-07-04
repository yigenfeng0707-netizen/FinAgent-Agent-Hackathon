#!/usr/bin/env python3
"""阿里云 ECS 全量诊断：证书、端口、Docker、防火墙。"""
from __future__ import annotations

import sys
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

    cmds = [
        ("hostname; date", "系统"),
        ("systemctl is-active nginx 2>/dev/null; systemctl is-enabled nginx 2>/dev/null", "宿主机 nginx"),
        ("ss -tlnp | grep -E ':80|:443|:8000|:3000' || netstat -tlnp 2>/dev/null | grep -E ':80|:443|:8000'", "端口监听"),
        ("docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'", "Docker 容器"),
        (f"cd {REMOTE_DIR} && docker compose -f docker-compose.prod.yml ps 2>/dev/null", "Compose 状态"),
        ("curl -sf -o /dev/null -w '%{http_code}' http://127.0.0.1/ ; echo ' <- localhost:80'", "本机 HTTP 80"),
        ("curl -sf -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/health ; echo ' <- localhost:8000'", "本机 API"),
        ("iptables -L INPUT -n 2>/dev/null | head -20 || echo no-iptables", "防火墙 iptables"),
        ("firewall-cmd --list-all 2>/dev/null || echo no-firewalld", "firewalld"),
        ("ls -la /etc/nginx/ 2>/dev/null; ls -la /etc/nginx/conf.d/ 2>/dev/null", "nginx 配置目录"),
        ("grep -r ssl_certificate /etc/nginx/ 2>/dev/null | head -10 || echo no-ssl-in-nginx", "SSL 证书配置"),
        ("ls -la /etc/letsencrypt/live/ 2>/dev/null || ls -la /etc/pki/nginx/ 2>/dev/null || echo no-cert-dir", "证书文件"),
        ("cat /etc/nginx/nginx.conf 2>/dev/null | head -40", "nginx.conf 头部"),
        ("cat /etc/nginx/conf.d/*.conf 2>/dev/null | head -80", "nginx conf.d"),
    ]
    try:
        for cmd, title in cmds:
            print(f"\n=== {title} ===")
            _, out, err = ssh_exec(client, cmd, timeout=30)
            print((out or err).strip()[:3000])
    finally:
        client.close()


if __name__ == "__main__":
    main()
