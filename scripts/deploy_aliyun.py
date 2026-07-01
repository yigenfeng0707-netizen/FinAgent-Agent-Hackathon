#!/usr/bin/env python3
"""一键部署 FinAgent 到阿里云 ECS（读取 阿里云域名和服务器配置.txt）。"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys
import tarfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_FILE = ROOT / "阿里云域名和服务器配置.txt"
REMOTE_DIR = "/opt/finagent"


def parse_config(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    domains = re.findall(r"[\w.-]+\.(?:cn|com|net)", text)
    ip = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", text)
    pwd = re.search(r"密码[：:]\s*(\S+)", text)
    user = re.search(r"SSH\s*用户名\s*\n\s*(\w+)", text, re.I)
    if not ip or not pwd:
        raise SystemExit(f"无法解析配置: {path}")
    primary_domain = domains[0] if domains else ip.group(1)
    return {
        "host": ip.group(1),
        "user": user.group(1) if user else "root",
        "password": pwd.group(1),
        "domain": primary_domain,
        "domains": ",".join(dict.fromkeys(domains)) if domains else primary_domain,
    }


def make_tarball() -> bytes:
    skip_dirs = {".git", ".venv", "node_modules", "__pycache__", "data"}
    skip_suffix = {".mp4", ".pptx"}
    skip_names = {".coverage", "Agent Hackathon.pptx", "FinAgent-Pitch.pptx"}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in ROOT.rglob("*"):
            rel = path.relative_to(ROOT)
            parts = set(rel.parts)
            if parts & skip_dirs:
                continue
            if path.parent == ROOT and path.name.startswith("_") and path.suffix == ".py":
                continue
            if path.name in skip_names or path.suffix in skip_suffix:
                continue
            if path.is_file() and "ppt-template" in rel.parts:
                continue
            if path.is_file():
                tar.add(path, arcname=str(rel))
    buf.seek(0)
    return buf.read()


def build_env(cfg: dict[str, str], api_key: str) -> str:
    """从本地 .env 生成远端 .env（保留 LLM fallback 与 CORS）。"""
    local_env = ROOT / ".env"
    if local_env.exists():
        lines = local_env.read_text(encoding="utf-8").splitlines()
        out: list[str] = []
        domain = cfg["domain"]
        cors = (
            f"http://{domain},http://www.{domain},http://{cfg['host']},"
            "http://localhost:3000"
        )
        for line in lines:
            if line.startswith("CORS_ORIGINS="):
                out.append(f"CORS_ORIGINS={cors}")
            else:
                out.append(line)
        return "\n".join(out).rstrip() + "\n"

    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    domain = cfg["domain"]
    origins = f"http://{domain},http://www.{domain},http://{cfg['host']},http://localhost:3000"
    lines: list[str] = []
    for line in example.splitlines():
        if line.startswith("LLM_API_KEY="):
            lines.append(f"LLM_API_KEY={api_key}")
        elif line.startswith("CORS_ORIGINS="):
            lines.append(f"CORS_ORIGINS={origins}")
        else:
            lines.append(line)
    return "\n".join(lines) + "\n"


def safe_print(text: str) -> None:
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(text.encode(enc, errors="replace").decode(enc))


def ssh_exec(client, cmd: str, timeout: int = 600) -> tuple[int, str, str]:
    print(f"  $ {cmd[:120]}{'...' if len(cmd) > 120 else ''}")
    _, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    code = stdout.channel.recv_exit_status()
    return code, out, err


def ensure_docker(client) -> None:
    code, out, _ = ssh_exec(client, "docker --version 2>/dev/null || echo NO_DOCKER")
    if "NO_DOCKER" in out or code != 0:
        print("[setup] 安装 Docker...")
        cmds = [
            "yum install -y yum-utils device-mapper-persistent-data lvm2 curl tar gzip",
            "yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo || true",
            "yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin || yum install -y docker",
            "systemctl enable docker && systemctl start docker",
        ]
        for c in cmds:
            code, _, err = ssh_exec(client, c, timeout=900)
            if code != 0 and "already installed" not in err.lower():
                print(err[-500:])
    ssh_exec(client, "docker compose version 2>/dev/null || docker-compose --version 2>/dev/null || "
                      "mkdir -p /usr/local/lib/docker/cli-plugins && "
                      "curl -SL https://github.com/docker/compose/releases/download/v2.24.5/docker-compose-linux-x86_64 "
                      "-o /usr/local/lib/docker/cli-plugins/docker-compose && "
                      "chmod +x /usr/local/lib/docker/cli-plugins/docker-compose")


def deploy(api_key: str, *, skip_upload: bool = False, env_only: bool = False) -> None:
    import paramiko

    cfg = parse_config(CONFIG_FILE)
    print(f"[deploy] 目标 {cfg['user']}@{cfg['host']} ({cfg['domain']})")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(cfg["host"], username=cfg["user"], password=cfg["password"], timeout=20)

    try:
        ensure_docker(client)

        if not skip_upload:
            print("[upload] 打包并上传源码...")
            payload = make_tarball()
            print(f"  tarball {len(payload) / 1024 / 1024:.1f} MB")
            ssh_exec(client, f"mkdir -p {REMOTE_DIR}")
            sftp = client.open_sftp()
            remote_tar = f"{REMOTE_DIR}/finagent-src.tar.gz"
            with sftp.file(remote_tar, "wb") as rf:
                rf.write(payload)
            sftp.close()
            ssh_exec(client, f"cd {REMOTE_DIR} && tar -xzf finagent-src.tar.gz && rm -f finagent-src.tar.gz")
        elif env_only:
            print("[env-only] 跳过上传（使用服务器现有代码）...")

        env_content = build_env(cfg, api_key)
        sftp = client.open_sftp()
        with sftp.file(f"{REMOTE_DIR}/.env", "w") as ef:
            ef.write(env_content)
        sftp.close()

        compose = "docker compose"
        code, out, _ = ssh_exec(client, "docker compose version >/dev/null 2>&1 && echo v2 || echo v1")
        if "v1" in out:
            compose = "docker-compose"

        if env_only:
            if skip_upload:
                print("[warn] --env-only 建议同时上传源码以更新 llm/config，正在仅重启 API...")
            cmds = [
                f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml build api",
                f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml up -d --force-recreate api",
                f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml ps",
            ]
        else:
            print("[build] 构建并启动容器（首次约 5–10 分钟）...")
            cmds = [
                f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml down --remove-orphans 2>/dev/null || true",
                f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml build --no-cache",
                f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml up -d",
                f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml ps",
            ]
        for c in cmds:
            code, out, err = ssh_exec(client, c, timeout=1800)
            if out.strip():
                safe_print(out[-2000:])
            if code != 0 and "down" not in c:
                safe_print(err[-2000:])
                raise SystemExit(f"部署失败 (exit {code})")

        print("[verify] 健康检查...")
        for _ in range(18):
            code, out, _ = ssh_exec(client, "curl -sf http://127.0.0.1:8000/health")
            if '"ok"' in out or '"status"' in out:
                safe_print(out.strip())
                break
            time.sleep(5)
        else:
            _, logs, _ = ssh_exec(client, f"cd {REMOTE_DIR} && {compose} -f docker-compose.prod.yml logs --tail=40")
            safe_print(logs)
            raise SystemExit("健康检查超时")

        print("\n[OK] 部署完成")
        print(f"  Web:  http://{cfg['domain']}/")
        print(f"  Web:  http://{cfg['host']}/")
        print(f"  API:  http://{cfg['host']}:8000/health")
        print(f"  Docs: http://{cfg['host']}:8000/docs")
    finally:
        client.close()


def load_api_key(explicit: str) -> str:
    if explicit and not explicit.startswith("replace-"):
        return explicit
    env_path = ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("LLM_API_KEY="):
                val = line.split("=", 1)[1].strip()
                if val and not val.startswith("replace-"):
                    return val
    env_val = os.environ.get("LLM_API_KEY", "")
    if env_val and not env_val.startswith("replace-"):
        return env_val
    return explicit


def main() -> None:
    parser = argparse.ArgumentParser(description="Deploy FinAgent to Aliyun ECS")
    parser.add_argument("--api-key", default="", help="AtomGit AI API Key（默认读 .env）")
    parser.add_argument("--skip-upload", action="store_true")
    parser.add_argument("--env-only", action="store_true", help="仅同步 .env 并重建 API")
    args = parser.parse_args()
    api_key = load_api_key(args.api_key)
    if not api_key or api_key.startswith("replace-"):
        print("请提供 API Key: --api-key YOUR_KEY  或在 .env 中配置 LLM_API_KEY", file=sys.stderr)
        sys.exit(1)
    deploy(api_key, skip_upload=args.skip_upload, env_only=args.env_only)


if __name__ == "__main__":
    main()
