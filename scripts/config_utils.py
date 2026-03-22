#!/usr/bin/env python3
"""
发票助手配置管理模块
统一配置加载、验证、初始化逻辑，供所有脚本共享
"""

import json
import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(SKILL_DIR, "config.json")
TEMPLATE_PATH = os.path.join(SKILL_DIR, "config.template.json")
PDF_DIR = os.path.join(SKILL_DIR, "pdfs")

REQUIRED_FIELDS = {
    "company_name": "企业名称",
    "tax_id": "纳税人识别号",
    "email": "收票邮箱",
}

OPTIONAL_FIELDS = {
    "phone": "手机号",
    "address": "企业地址",
    "bank_name": "开户银行",
    "bank_account": "银行账号",
}

SMTP_FIELDS = {
    "smtp_server": "SMTP服务器",
    "smtp_port": "SMTP端口",
    "smtp_user": "SMTP用户名",
    "smtp_password": "SMTP授权码",
}

FIELD_NAMES = {**REQUIRED_FIELDS, **OPTIONAL_FIELDS, **SMTP_FIELDS}


def load_config():
    """加载并验证配置，返回 (config, error)"""
    if not os.path.exists(CONFIG_PATH):
        return None, "配置文件不存在，请先运行初始化：python3 scripts/init_config.py"

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception as e:
        return None, f"配置文件读取失败: {e}"

    missing = [
        REQUIRED_FIELDS[f]
        for f in REQUIRED_FIELDS
        if not config.get(f, "").strip()
    ]
    if missing:
        return None, f"配置不完整，缺少: {', '.join(missing)}"

    return config, None


def save_config(config):
    """保存配置到文件"""
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def load_or_create_config():
    """加载配置，若不存在则从模板创建空配置并返回"""
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    if os.path.exists(TEMPLATE_PATH):
        with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
    else:
        config = {f: "" for f in list(REQUIRED_FIELDS) + list(OPTIONAL_FIELDS)}
        config.update({"smtp_server": "", "smtp_port": 465, "smtp_user": "", "smtp_password": ""})

    save_config(config)
    return config


def check_config():
    """全面检查配置状态，返回诊断结果 dict"""
    result = {
        "configured": False,
        "smtp_configured": False,
        "missing_required": [],
        "missing_optional": [],
        "missing_smtp": [],
        "current_values": {},
    }

    if not os.path.exists(CONFIG_PATH):
        result["error"] = "配置文件不存在"
        result["action"] = "请提供发票抬头信息：企业名称、纳税人识别号、收票邮箱"
        return result

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception as e:
        result["error"] = f"配置文件读取失败: {e}"
        return result

    for field, name in REQUIRED_FIELDS.items():
        value = config.get(field, "").strip()
        if not value:
            result["missing_required"].append({"field": field, "name": name})
        else:
            result["current_values"][field] = value

    for field, name in OPTIONAL_FIELDS.items():
        value = str(config.get(field, "")).strip()
        if not value:
            result["missing_optional"].append({"field": field, "name": name})
        else:
            result["current_values"][field] = value

    smtp_ok = True
    for field, name in SMTP_FIELDS.items():
        value = str(config.get(field, "")).strip()
        if not value:
            result["missing_smtp"].append({"field": field, "name": name})
            smtp_ok = False
        else:
            display = "***" if "password" in field else value
            result["current_values"][field] = display

    result["configured"] = len(result["missing_required"]) == 0
    result["smtp_configured"] = smtp_ok

    if not result["configured"]:
        names = [f["name"] for f in result["missing_required"]]
        result["action"] = f"请补充以下必填信息：{', '.join(names)}"

    return result


def require_config():
    """加载配置，失败时打印错误并退出。用于脚本入口。"""
    config, error = load_config()
    if error:
        print(json.dumps(
            {"success": False, "error": error, "action": "请先配置发票信息"},
            ensure_ascii=False, indent=2,
        ))
        sys.exit(1)
    return config
