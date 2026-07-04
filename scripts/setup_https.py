#!/usr/bin/env python3
"""启用 HTTPS：挂载阿里云证书到 FinAgent Docker nginx，确保宿主机 nginx 不冲突。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from deploy_aliyun import REMOTE_DIR, parse_config, ssh_exec, make_tarball  # noqa: E402


def main() -> None:
    import paramiko

    cfg = parse_config(ROOT / "阿里云域名和服务器配置.txt")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(cfg["host"], username=cfg["user"], password=cfg["password"], timeout=20)

    try:
        print("[1] 停止宿主机 nginx（避免占用 80/443）...")
        ssh_exec(client, "systemctl stop nginx 2>/dev/null; systemctl disable nginx 2>/dev/null; true")

        print("[2] 上传最新配置...")
        payload = make_tarball()
        sftp = client.open_sftp()
        remote_tar = f"{REMOTE_DIR}/finagent-src.tar.gz"
        with sftp.file(remote_tar, "wb") as rf:
            rf.write(payload)
        sftp.close()
        ssh_exec(client, f"cd {REMOTE_DIR} && tar -xzf finagent-src.tar.gz && rm -f finagent-src.tar.gz")

        compose = "docker compose"
        _, out, _ = ssh_exec(client, "docker compose version >/dev/null 2>&1 && echo v2 || echo v1")
        if "v1" in out:
            compose = "docker-compose"

        print("[3] 重建并启动（含 443 + SSL 挂载）...")
        for c in [
            f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml up -d --force-recreate nginx",
            f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml ps",
        ]:
            _, out, err = ssh_exec(client, c, timeout=120)
            print(out or err)

        print("[4] 验证 HTTPS...")
        for url in [
            "curl -sfI http://127.0.0.1/ | head -3",
            "curl -sfkI https://127.0.0.1/ | head -5",
            "curl -sfk https://127.0.0.1/api/health",
        ]:
            _, out, _ = ssh_exec(client, url, timeout=30)
            print(out.strip())

        print("\n[OK] 请访问 https://3blue1brownlab.cn/")
    finally:
        client.close()


if __name__ == "__main__":
    main()
