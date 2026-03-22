#!/usr/bin/env python3
"""
配置检查脚本
用法: python3 check_config.py
检查发票配置是否完整，返回缺失字段列表
"""

import sys
import json
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_utils import check_config

if __name__ == "__main__":
    result = check_config()
    print(json.dumps(result, ensure_ascii=False, indent=2))
