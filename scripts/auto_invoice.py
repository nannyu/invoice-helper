#!/usr/bin/env python3
"""
自动开票脚本
用法: python3 auto_invoice.py <invoice_url> [--auto-submit]
使用 Playwright 自动填写发票信息并提交
"""

import sys
import json
import os
import asyncio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_utils import require_config

async def auto_fill_invoice(url, config, auto_submit=True):
    """使用 Playwright 自动填写发票信息"""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {"error": "需要安装 playwright: pip install playwright && playwright install"}
    
    result = {
        "success": False,
        "url": url,
        "steps": [],
        "screenshots": []
    }
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)  # 无头模式，更快
        context = await browser.new_context(
            viewport={"width": 375, "height": 812},  # 手机尺寸
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15"
        )
        page = await context.new_page()
        
        try:
            # 1. 打开页面
            result["steps"].append(f"正在打开页面...")
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2000)
            
            # 2. 截图初始状态
            await page.screenshot(path="/tmp/invoice_01_initial.png")
            result["screenshots"].append("/tmp/invoice_01_initial.png")
            result["steps"].append("页面加载完成")
            
            # 3. 选择"企业"发票类型（如果需要）
            try:
                enterprise_selectors = [
                    'text=企业',
                    'text=单位',
                    '[value="company"]',
                    '[value="enterprise"]',
                    '.invoice-type-company',
                    '#invoiceType2',
                    'label:has-text("企业")'
                ]
                for selector in enterprise_selectors:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            await element.click()
                            result["steps"].append(f"已选择企业发票类型")
                            await page.wait_for_timeout(500)
                            break
                    except:
                        continue
            except Exception as e:
                result["steps"].append(f"选择发票类型: {str(e)}")
            
            # 4. 填写企业名称
            name_filled = False
            name_selectors = [
                'input[placeholder*="名称"]',
                'input[placeholder*="抬头"]',
                'input[placeholder*="企业"]',
                'input[placeholder*="公司"]',
                '#companyName',
                '#invoiceTitle',
                'input[name="title"]',
                'input[name="companyName"]',
                'input[name="buyerName"]'
            ]
            for selector in name_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        await element.fill(config["company_name"])
                        result["steps"].append(f"已填写企业名称: {config['company_name']}")
                        name_filled = True
                        await page.wait_for_timeout(300)
                        break
                except:
                    continue
            if not name_filled:
                result["steps"].append("警告: 未找到企业名称输入框")
            
            # 5. 填写税号
            tax_filled = False
            tax_selectors = [
                'input[placeholder*="税号"]',
                'input[placeholder*="纳税人"]',
                'input[placeholder*="识别号"]',
                '#taxNumber',
                'input[name="taxNo"]',
                'input[name="taxNumber"]',
                'input[name="buyerTaxNo"]'
            ]
            for selector in tax_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        await element.fill(config["tax_id"])
                        result["steps"].append(f"已填写税号: {config['tax_id']}")
                        tax_filled = True
                        await page.wait_for_timeout(300)
                        break
                except:
                    continue
            if not tax_filled:
                result["steps"].append("警告: 未找到税号输入框")
            
            # 6. 填写邮箱
            email_filled = False
            email_selectors = [
                'input[placeholder*="邮箱"]',
                'input[placeholder*="Email"]',
                'input[placeholder*="email"]',
                'input[type="email"]',
                '#email',
                'input[name="email"]',
                'input[name="buyerEmail"]'
            ]
            for selector in email_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        await element.fill(config["email"])
                        result["steps"].append(f"已填写邮箱: {config['email']}")
                        email_filled = True
                        await page.wait_for_timeout(300)
                        break
                except:
                    continue
            if not email_filled:
                result["steps"].append("警告: 未找到邮箱输入框")
            
            # 7. 填写手机号（如果有）
            if config.get("phone"):
                phone_selectors = [
                    'input[placeholder*="手机"]',
                    'input[placeholder*="电话"]',
                    'input[type="tel"]',
                    '#phone',
                    'input[name="phone"]',
                    'input[name="mobile"]',
                    'input[name="buyerPhone"]'
                ]
                for selector in phone_selectors:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            await element.fill(config["phone"])
                            result["steps"].append(f"已填写手机号: {config['phone']}")
                            await page.wait_for_timeout(300)
                            break
                    except:
                        continue
            
            # 8. 截图填写后状态
            await page.screenshot(path="/tmp/invoice_02_filled.png")
            result["screenshots"].append("/tmp/invoice_02_filled.png")
            result["steps"].append("信息填写完成")
            
            # 9. 自动提交
            if auto_submit:
                submit_success = False
                submit_selectors = [
                    'text=提交申请',
                    'text=提交',
                    'text=确认提交',
                    'button:has-text("提交")',
                    '.submit-btn',
                    '#submitBtn',
                    'button[type="submit"]'
                ]
                for selector in submit_selectors:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            await element.click()
                            result["steps"].append(f"已点击提交按钮")
                            submit_success = True
                            await page.wait_for_timeout(3000)
                            break
                    except:
                        continue
                
                if submit_success:
                    # 等待结果页面
                    await page.wait_for_timeout(2000)
                    await page.screenshot(path="/tmp/invoice_03_result.png")
                    result["screenshots"].append("/tmp/invoice_03_result.png")
                    
                    # 检查是否成功
                    page_content = await page.content()
                    if "成功" in page_content or "success" in page_content.lower():
                        result["steps"].append("✅ 发票开具成功")
                        result["success"] = True
                    elif "失败" in page_content or "error" in page_content.lower():
                        result["steps"].append("❌ 发票开具失败")
                    else:
                        result["steps"].append("📋 已提交，请检查结果")
                        result["success"] = True
                else:
                    result["steps"].append("警告: 未找到提交按钮")
            else:
                result["steps"].append("自动提交已禁用，请手动提交")
                result["success"] = True
            
        except Exception as e:
            result["error"] = str(e)
            result["steps"].append(f"错误: {str(e)}")
            # 截图错误状态
            try:
                await page.screenshot(path="/tmp/invoice_error.png")
                result["screenshots"].append("/tmp/invoice_error.png")
            except:
                pass
        
        finally:
            await browser.close()
    
    return result

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: python3 auto_invoice.py <invoice_url> [--auto-submit]"}))
        sys.exit(1)
    
    url = sys.argv[1]
    auto_submit = "--no-submit" not in sys.argv
    config = require_config()
    
    result = asyncio.run(auto_fill_invoice(url, config, auto_submit))
    print(json.dumps(result, ensure_ascii=False, indent=2))
