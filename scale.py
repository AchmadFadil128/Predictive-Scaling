#!/usr/bin/env python3

import argparse
from kubernetes import client, config

# ================= CONFIG =================

CONFIG = {
    "namespace": "monitoring",
    "deployment": "nginx",
    "min_replica": 2,
    "max_replica": 3,
}

# ================= UTIL =================

def load_kube():
    try:
        config.load_incluster_config()
    except:
        config.load_kube_config()

# ================= K8S =================

def scale_deployment(replicas):
    load_kube()
    api = client.AppsV1Api()

    api.patch_namespaced_deployment_scale(
        name=CONFIG["deployment"],
        namespace=CONFIG["namespace"],
        body={"spec": {"replicas": replicas}}
    )

    print(f"[ACTION] Deployment scaled to {replicas} replicas")

# ================= COMMANDS =================

def cmd_scale_up():
    scale_deployment(CONFIG["max_replica"])

def cmd_scale_down():
    scale_deployment(CONFIG["min_replica"])

# ================= CLI =================

def main():
    parser = argparse.ArgumentParser(
        description="Nginx Autoscaler CLI",
        add_help=False
    )

    sub = parser.add_subparsers(dest="command")

    sub.add_parser("scale-up")
    sub.add_parser("scale-down")
    sub.add_parser("help")

    args = parser.parse_args()

    if args.command == "scale-up":
        cmd_scale_up()

    elif args.command == "scale-down":
        cmd_scale_down()

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
