#!/usr/bin/env python3
"""
快速开票脚本 - 优化版本
用法: python3 fast_invoice.py <invoice_url>
30秒内完成开票
"""

import sys
import json
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_utils import require_config

async def fast_invoice(url, config):
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "需要安装 playwright: pip install playwright && playwright install"}
    
    result = {"success": False, "steps": [], "amount": None}
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 375, "height": 812})
        
        try:
            # 1. 打开页面（10秒超时）
            result["steps"].append("打开页面...")
            await page.goto(url, wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(1000)
            
            # 2. 快速填写 - 使用通用选择器
            filled_count = 0
            
            # 企业名称
            for sel in ['input[placeholder*="名称"]', 'input[placeholder*="抬头"]', '#companyName', 'input[name="buyerName"]']:
                try:
                    await page.fill(sel, config["company_name"], timeout=1000)
                    filled_count += 1
                    break
                except: pass
            
            # 税号
            for sel in ['input[placeholder*="税号"]', 'input[placeholder*="识别号"]', '#taxNumber', 'input[name="buyerTaxNo"]']:
                try:
                    await page.fill(sel, config["tax_id"], timeout=1000)
                    filled_count += 1
                    break
                except: pass
            
            # 邮箱
            for sel in ['input[placeholder*="邮箱"]', 'input[type="email"]', '#email', 'input[name="buyerEmail"]']:
                try:
                    await page.fill(sel, config["email"], timeout=1000)
                    filled_count += 1
                    break
                except: pass
            
            # 手机号（可选）
            if config.get("phone"):
                for sel in ['input[placeholder*="手机"]', 'input[type="tel"]', '#phone', 'input[name="buyerPhone"]']:
                    try:
                        await page.fill(sel, config["phone"], timeout=1000)
                        break
                    except: pass
            
            result["steps"].append(f"已填写 {filled_count} 项信息")
            await page.wait_for_timeout(500)
            
            # 3. 提交 - 使用 JavaScript 直接触发
            result["steps"].append("提交申请...")
            await page.evaluate('''() => {
                const findAndClick = (text) => {
                    const elements = document.querySelectorAll('*');
                    for (const el of elements) {
                        if (el.textContent.trim() === text && !el.children.length) {
                            el.click();
                            return true;
                        }
                    }
                    return false;
                };
                findAndClick('提交申请');
            }''')
            
            await page.wait_for_timeout(3000)
            
            # 4. 检查结果
            content = await page.content()
            if "成功" in content:
                result["success"] = True
                result["steps"].append("✅ 开票成功")
                
                # 提取金额
                import re
                match = re.search(r'(\d+\.?\d*)\s*元', content)
                if match:
                    result["amount"] = match.group(1)
                
                # 提取日期
                match = re.search(r'(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})', content)
                if match:
                    result["date"] = match.group(1)
            else:
                result["steps"].append("检查结果...")
            
        except Exception as e:
            result["error"] = str(e)
            result["steps"].append(f"错误: {str(e)}")
        
        finally:
            await browser.close()
    
    return result

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: python3 fast_invoice.py <invoice_url>"}))
        sys.exit(1)
    
    url = sys.argv[1]
    
    config = require_config()
    result = asyncio.run(fast_invoice(url, config))
    print(json.dumps(result, ensure_ascii=False, indent=2))
