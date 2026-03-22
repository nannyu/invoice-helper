---
name: invoice-helper
description: 发票助手 - 智能识别发票类型，自动开票或下载已开发票PDF并发送到邮箱。
homepage: https://github.com/openclaw/openclaw
metadata:
  openclaw:
    emoji: "🧾"
    requires:
      bins: ["python3"]
    install:
      - id: zbar
        kind: brew
        package: zbar
      - id: pyzbar
        kind: pip
        package: pyzbar
      - id: playwright
        kind: pip
        package: playwright
    postInstall:
      - "playwright install chromium"
---

# 发票助手 🧾

智能发票处理助手，自动识别发票类型并处理。

## 功能

- 📷 **扫描二维码** - 解析发票二维码图片，提取开票链接
- 📝 **自动开票** - 自动填写企业抬头信息并提交开票申请
- 📥 **下载PDF** - 已开发票自动下载为PDF文件
- 📧 **邮件转发** - 可选配置SMTP，下载的PDF自动发送到指定邮箱

## 配置文件

所有配置集中在技能根目录的 `config.json` 中，首次使用时由初始化流程生成。

**配置路径**: `<skill_dir>/config.json`

### 字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| company_name | ✅ | 企业名称 / 发票抬头 |
| tax_id | ✅ | 纳税人识别号 |
| email | ✅ | 收票邮箱 |
| phone | ❌ | 联系手机号 |
| address | ❌ | 企业地址 |
| bank_name | ❌ | 开户银行 |
| bank_account | ❌ | 银行账号 |
| smtp_server | ❌ | SMTP服务器（如 smtp.qq.com） |
| smtp_port | ❌ | SMTP端口（默认 465） |
| smtp_user | ❌ | SMTP登录用户名 |
| smtp_password | ❌ | SMTP授权码（非登录密码） |

### SMTP配置参考

| 邮箱 | SMTP服务器 | 端口 |
|------|-----------|------|
| QQ邮箱 | smtp.qq.com | 465 |
| 163邮箱 | smtp.163.com | 465 |
| Gmail | smtp.gmail.com | 465 |
| Outlook | smtp.office365.com | 587 |

**注意**：SMTP密码需使用授权码，而非邮箱登录密码。

## Agent 使用指南

### 首次使用 - 初始化配置

当用户首次使用发票助手或配置不完整时，**必须先完成配置**。

**步骤 1**: 检查配置状态

```bash
python3 <skill_dir>/scripts/check_config.py
```

**步骤 2**: 如果配置不完整，询问用户提供以下信息：
- **必填**: 企业名称、纳税人识别号、收票邮箱
- **可选**: 手机号、企业地址、开户银行、银行账号
- **可选**: SMTP邮件发送配置（服务器、端口、用户名、授权码）

**步骤 3**: 使用命令行参数初始化配置

```bash
python3 <skill_dir>/scripts/init_config.py \
  --company_name "企业名称" \
  --tax_id "纳税人识别号" \
  --email "收票邮箱"
```

或使用 JSON 一次性传入所有配置：

```bash
python3 <skill_dir>/scripts/init_config.py --json '{
  "company_name": "XX科技有限公司",
  "tax_id": "91110000XXXXXXXXXX",
  "email": "fp@example.com",
  "phone": "13800138000",
  "smtp_server": "smtp.qq.com",
  "smtp_port": 465,
  "smtp_user": "user@qq.com",
  "smtp_password": "授权码"
}'
```

**步骤 4**: 再次运行 check_config.py 确认配置完整

### 日常使用 - 处理发票

#### 智能处理（推荐，自动识别类型）

```bash
python3 <skill_dir>/scripts/smart_invoice.py "<url>"
```

自动判断 URL 类型：
- **已开发票链接** → 下载PDF → 若配置了SMTP则发送邮件
- **开票申请链接** → 自动填写抬头信息并提交

#### 快速开票

```bash
python3 <skill_dir>/scripts/fast_invoice.py "<url>"
```

#### 自动填单开票（支持截图）

```bash
python3 <skill_dir>/scripts/auto_invoice.py "<url>"
python3 <skill_dir>/scripts/auto_invoice.py "<url>" --no-submit  # 只填写不提交
```

#### 解析发票二维码

```bash
python3 <skill_dir>/scripts/parse_qrcode.py <image_path>
```

### 处理流程

```
用户提供发票图片/链接
    │
    ├─ 图片 → parse_qrcode.py 解析二维码 → 获取URL
    │
    ├─ URL → smart_invoice.py 智能识别
    │     │
    │     ├─ 已开发票 (dppt.*/chinatax.gov.cn)
    │     │     → 下载PDF到 <skill_dir>/pdfs/
    │     │     → (若配SMTP) 发送邮件到 config.email
    │     │
    │     └─ 开票链接 (yipiaoyun/efapiao/apply/invoice)
    │           → 自动填写企业信息
    │           → 提交开票申请
    │
    └─ 返回JSON结果给用户
```

## 支持的发票平台

| 类型 | 识别特征 | 处理方式 |
|------|---------|---------|
| 易票云开票 | yipiaoyun.com | 自动开票 |
| eFapiao | efapiao.com | 自动开票 |
| 北京数电票 | dppt.beijing.chinatax.gov.cn | 下载PDF |
| 通用开票链接 | 含 apply/invoice 关键词 | 尝试自动开票 |

## 依赖

| 依赖 | 用途 | 安装 |
|------|------|------|
| zbar | 二维码解析库 | `brew install zbar` |
| pyzbar | Python 二维码接口 | `pip install pyzbar` |
| playwright | 浏览器自动化 | `pip install playwright && playwright install chromium` |
| opencv-python | 图像处理（二维码识别） | `pip install opencv-python` |

## 安全注意事项

- `config.json` 包含企业信息和 SMTP 凭据，**不要提交到版本控制或公开分享**
- SMTP密码务必使用**授权码**而非登录密码
- 下载的PDF保存在 `<skill_dir>/pdfs/` 目录下
