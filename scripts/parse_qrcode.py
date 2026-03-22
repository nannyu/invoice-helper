#!/usr/bin/env python3
"""
发票二维码解析脚本
用法: python3 parse_qrcode.py <image_path>
输出: JSON 格式的二维码内容
"""

import sys
import json
import os

try:
    import cv2
except ImportError as e:
    print(json.dumps({"error": f"缺少依赖: {e}"}))
    sys.exit(1)

def parse_qrcode(image_path):
    """解析图片中的二维码"""
    if not os.path.exists(image_path):
        return {"error": f"图片不存在: {image_path}"}
    
    try:
        # 读取图片
        img = cv2.imread(image_path)
        if img is None:
            return {"error": "无法读取图片"}
        
        # 使用 OpenCV QRCodeDetector
        detector = cv2.QRCodeDetector()
        data, bbox, _ = detector.detectAndDecode(img)
        
        if not data:
            # 尝试使用 WeChatQRCode（更准确）
            try:
                wechat_detector = cv2.wechat_qrcode_WeChatQRCode()
                results = wechat_detector.detectAndDecode(img)
                if results:
                    data = results[0]
            except:
                pass
        
        if not data:
            return {"error": "未检测到二维码"}
        
        return {
            "success": True,
            "count": 1,
            "qrcodes": [{
                "type": "QRCODE",
                "data": data,
                "rect": {
                    "left": int(bbox[0][0][0]) if bbox is not None and len(bbox) > 0 else 0,
                    "top": int(bbox[0][0][1]) if bbox is not None and len(bbox) > 0 else 0,
                    "width": int(bbox[0][2][0] - bbox[0][0][0]) if bbox is not None and len(bbox) > 0 else 0,
                    "height": int(bbox[0][2][1] - bbox[0][0][1]) if bbox is not None and len(bbox) > 0 else 0
                }
            }]
        }
        
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "用法: python3 parse_qrcode.py <image_path>"}))
        sys.exit(1)
    
    result = parse_qrcode(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
