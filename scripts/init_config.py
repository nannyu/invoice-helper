#!/usr/bin/env python3
"""
发票助手配置初始化脚本
用法:
  交互式:  python3 init_config.py
  命令行:  python3 init_config.py --company_name "XX公司" --tax_id "9111..." --email "a@b.com"
  JSON:    python3 init_config.py --json '{"company_name":"XX","tax_id":"91..."}'
"""

import sys
import json
import argparse
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_utils import (
    CONFIG_PATH,
    REQUIRED_FIELDS,
    OPTIONAL_FIELDS,
    SMTP_FIELDS,
    load_or_create_config,
    save_config,
    check_config,
)


def interactive_init():
    """交互式配置引导"""
    config = load_or_create_config()
    print("\n=== 发票助手配置初始化 ===\n")

    print("--- 必填信息 ---")
    for field, name in REQUIRED_FIELDS.items():
        current = config.get(field, "")
        hint = f" (当前: {current})" if current else ""
        value = input(f"{name}{hint}: ").strip()
        if value:
            config[field] = value
        elif not current:
            print(f"  ⚠ {name} 为必填项")

    print("\n--- 可选信息 (直接回车跳过) ---")
    for field, name in OPTIONAL_FIELDS.items():
        current = config.get(field, "")
        hint = f" (当前: {current})" if current else ""
        value = input(f"{name}{hint}: ").strip()
        if value:
            config[field] = value

    print("\n--- SMTP邮件配置 (直接回车跳过) ---")
    print("  配置后可自动将发票PDF发送到邮箱")
    for field, name in SMTP_FIELDS.items():
        current = config.get(field, "")
        if "password" in field and current:
            hint = " (已配置)"
        elif current:
            hint = f" (当前: {current})"
        else:
            hint = ""
        value = input(f"{name}{hint}: ").strip()
        if value:
            config[field] = int(value) if field == "smtp_port" else value

    save_config(config)
    print(f"\n✅ 配置已保存到: {CONFIG_PATH}")

    status = check_config()
    if status["configured"]:
        print("✅ 必填信息已完整")
    else:
        print(f"⚠ 仍缺少: {status.get('action', '')}")
    if status["smtp_configured"]:
        print("✅ SMTP已配置，支持邮件发送")
    else:
        print("ℹ SMTP未配置，下载的PDF不会自动发邮件")


def cli_init(args):
    """命令行参数初始化 (供 agent 调用)"""
    config = load_or_create_config()

    if args.json_data:
        updates = json.loads(args.json_data)
        config.update(updates)
    else:
        all_fields = {**REQUIRED_FIELDS, **OPTIONAL_FIELDS, **SMTP_FIELDS}
        for field in all_fields:
            value = getattr(args, field, None)
            if value is not None:
                config[field] = int(value) if field == "smtp_port" else value

    save_config(config)

    status = check_config()
    status["config_path"] = CONFIG_PATH
    print(json.dumps(status, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="发票助手配置初始化")
    parser.add_argument("--json", dest="json_data", help="JSON 格式配置")

    all_fields = {**REQUIRED_FIELDS, **OPTIONAL_FIELDS, **SMTP_FIELDS}
    for field, name in all_fields.items():
        parser.add_argument(f"--{field}", help=name)

    args = parser.parse_args()

    has_cli_args = args.json_data or any(
        getattr(args, f, None) is not None for f in all_fields
    )

    if has_cli_args:
        cli_init(args)
    else:
        interactive_init()
