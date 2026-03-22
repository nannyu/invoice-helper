#!/usr/bin/env python3
"""
智能发票处理脚本
用法: python3 smart_invoice.py <image_path> 或 python3 smart_invoice.py <url>
自动检测是开票链接还是已开发票查看链接，分别处理
"""

import sys
import json
import os
import asyncio
import re
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_utils import load_config, require_config, PDF_DIR

def detect_url_type(url):
    """检测URL类型"""
    # 已开发票查看链接
    if "dppt." in url or "chinatax.gov.cn" in url and "/v/" in url:
        return "view_invoice"
    # 电子发票服务平台
    if "yipiaoyun" in url or "efapiao" in url:
        return "apply_invoice"
    # 通用开票链接
    if "apply" in url.lower() or "invoice" in url.lower() and "view" not in url.lower():
        return "apply_invoice"
    return "unknown"

async def download_invoice_pdf(url, config):
    """下载已开发票的PDF"""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "需要安装 playwright: pip install playwright && playwright install"}
    
    result = {"success": False, "steps": [], "pdf_path": None}
    
    # 创建PDF目录
    os.makedirs(PDF_DIR, exist_ok=True)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1200, "height": 900})
        
        try:
            # 1. 打开发票页面
            result["steps"].append("打开发票页面...")
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)
            
            # 2. 查找下载按钮
            result["steps"].append("查找下载按钮...")
            
            # 尝试多种下载方式
            download_selectors = [
                'text=下载',
                'text=导出',
                'text=PDF',
                'button:has-text("下载")',
                'a:has-text("下载")',
                '[class*="download"]',
                '[class*="pdf"]'
            ]
            
            downloaded = False
            async with page.expect_download(timeout=30000) as download_info:
                for selector in download_selectors:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            await element.click()
                            result["steps"].append(f"点击下载按钮: {selector}")
                            downloaded = True
                            break
                    except:
                        continue
            
            if downloaded:
                download = await download_info.value
                # 生成文件名
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                pdf_path = os.path.join(PDF_DIR, f"invoice_{timestamp}.pdf")
                await download.save_as(pdf_path)
                result["pdf_path"] = pdf_path
                result["steps"].append(f"PDF已下载: {pdf_path}")
                result["success"] = True
            else:
                # 尝试打印为PDF
                result["steps"].append("尝试打印为PDF...")
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                pdf_path = os.path.join(PDF_DIR, f"invoice_{timestamp}.pdf")
                await page.pdf(path=pdf_path, format='A4')
                result["pdf_path"] = pdf_path
                result["steps"].append(f"页面已保存为PDF: {pdf_path}")
                result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
            result["steps"].append(f"错误: {str(e)}")
        
        finally:
            await browser.close()
    
    return result

def send_email_with_pdf(pdf_path, config):
    """发送PDF到配置的邮箱"""
    result = {"success": False, "steps": []}
    
    try:
        # 邮件配置（使用QQ邮箱SMTP作为示例，需要用户配置）
        smtp_server = config.get("smtp_server", "smtp.qq.com")
        smtp_port = config.get("smtp_port", 465)
        smtp_user = config.get("smtp_user", "")
        smtp_password = config.get("smtp_password", "")
        
        if not smtp_user or not smtp_password:
            result["steps"].append("未配置SMTP，跳过邮件发送")
            result["success"] = True
            result["note"] = "PDF已下载，请配置SMTP以启用邮件发送"
            return result
        
        # 创建邮件
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = config["email"]
        msg['Subject'] = f"电子发票 - {datetime.now().strftime('%Y-%m-%d')}"
        
        # 邮件正文
        body = f"""
您好，

附件是您的电子发票PDF文件。

发票信息：
- 企业名称：{config['company_name']}
- 税号：{config['tax_id']}
- 日期：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

此邮件由 OpenClaw 发票助手自动发送。
        """
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # 添加PDF附件
        with open(pdf_path, 'rb') as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename=invoice_{datetime.now().strftime("%Y%m%d")}.pdf'
            )
            msg.attach(part)
        
        # 发送邮件
        result["steps"].append("发送邮件...")
        with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        
        result["success"] = True
        result["steps"].append(f"邮件已发送到: {config['email']}")
        
    except Exception as e:
        result["error"] = str(e)
        result["steps"].append(f"邮件发送失败: {str(e)}")
    
    return result

async def apply_invoice(url, config):
    """申请新发票"""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "需要安装 playwright: pip install playwright && playwright install"}
    
    result = {"success": False, "steps": [], "amount": None, "type": "apply"}
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 375, "height": 812})
        
        try:
            # 1. 打开页面
            result["steps"].append("打开页面...")
            await page.goto(url, wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(1000)
            
            # 2. 填写信息
            filled_count = 0
            
            for sel in ['input[placeholder*="名称"]', 'input[placeholder*="抬头"]', '#companyName']:
                try:
                    await page.fill(sel, config["company_name"], timeout=1000)
                    filled_count += 1
                    break
                except: pass
            
            for sel in ['input[placeholder*="税号"]', 'input[placeholder*="识别号"]', '#taxNumber']:
                try:
                    await page.fill(sel, config["tax_id"], timeout=1000)
                    filled_count += 1
                    break
                except: pass
            
            for sel in ['input[placeholder*="邮箱"]', 'input[type="email"]', '#email']:
                try:
                    await page.fill(sel, config["email"], timeout=1000)
                    filled_count += 1
                    break
                except: pass
            
            if config.get("phone"):
                for sel in ['input[placeholder*="手机"]', 'input[type="tel"]', '#phone']:
                    try:
                        await page.fill(sel, config["phone"], timeout=1000)
                        break
                    except: pass
            
            result["steps"].append(f"已填写 {filled_count} 项信息")
            await page.wait_for_timeout(500)
            
            # 3. 提交
            result["steps"].append("提交申请...")
            await page.evaluate('''() => {
                const elements = document.querySelectorAll('*');
                for (const el of elements) {
                    if (el.textContent.trim() === '提交申请' && !el.children.length) {
                        el.click();
                        return true;
                    }
                }
                return false;
            }''')
            
            await page.wait_for_timeout(3000)
            
            # 4. 检查结果
            content = await page.content()
            if "成功" in content:
                result["success"] = True
                result["steps"].append("✅ 开票成功")
                
                match = re.search(r'(\d+\.?\d*)\s*元', content)
                if match:
                    result["amount"] = match.group(1)
                
                match = re.search(r'(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})', content)
                if match:
                    result["date"] = match.group(1)
            
        except Exception as e:
            result["error"] = str(e)
            result["steps"].append(f"错误: {str(e)}")
        
        finally:
            await browser.close()
    
    return result

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: python3 smart_invoice.py <url>"}))
        sys.exit(1)
    
    url = sys.argv[1]
    
    config = require_config()
    
    # 检测URL类型
    url_type = detect_url_type(url)
    
    if url_type == "view_invoice":
        # 已开发票，下载PDF并发送邮件
        print(json.dumps({"type": "view_invoice", "message": "检测到已开发票，正在下载PDF..."}, ensure_ascii=False))
        result = asyncio.run(download_invoice_pdf(url, config))
        
        if result["success"] and result.get("pdf_path"):
            # 发送邮件
            email_result = send_email_with_pdf(result["pdf_path"], config)
            result["email"] = email_result
        
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif url_type == "apply_invoice":
        # 申请新发票
        result = asyncio.run(apply_invoice(url, config))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    else:
        # 未知类型，尝试申请发票
        print(json.dumps({"type": "unknown", "message": "尝试申请发票..."}, ensure_ascii=False))
        result = asyncio.run(apply_invoice(url, config))
        print(json.dumps(result, ensure_ascii=False, indent=2))
