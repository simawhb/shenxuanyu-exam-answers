"""
并行 OCR Worker：处理指定页码范围
用法: python OCR_worker.py <start_page> <end_page> <worker_id>
"""
import fitz
import base64
import json
import urllib.request
import urllib.error
import time
import sys
import os
from pathlib import Path

PDF_PATH = Path("C:/Users/whb/.claude/projects/沈轩宇答题/高一期末语文答题卡.pdf")
OUTPUT_DIR = Path("C:/Users/whb/.claude/projects/沈轩宇答题/OCR结果")
API_URL = "https://ws-228fipkifi4otj82.cn-beijing.maas.aliyuncs.com/compatible-mode/v1/chat/completions"
API_KEY = "sk-5c8e174992f74375a1605f339788dff2"
MODEL = "qwen-vl-max"

start_page = int(sys.argv[1])
end_page = int(sys.argv[2])
worker_id = sys.argv[3]

page_dir = OUTPUT_DIR / "按页"
page_dir.mkdir(parents=True, exist_ok=True)

OCR_PROMPT = (
    "请仔细识别并转录这张图片中的所有文字内容，包括手写文字。"
    "保持原始格式和顺序，不要遗漏任何内容。"
    "如果是答题卡，请识别姓名、考号、班级、题目和答案。"
    "如果是试卷，请识别题目和选项。"
    "只输出识别到的文字，不要添加额外说明。"
)


def ocr_page(img_b64, max_retries=5):
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    {"type": "text", "text": OCR_PROMPT},
                ],
            }
        ],
        "max_tokens": 4096,
    }

    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(API_URL, data=json.dumps(payload).encode("utf-8"), method="POST")
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", f"Bearer {API_KEY}")
            with urllib.request.urlopen(req, timeout=90) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = min(10 * (attempt + 1), 60)
                print(f"  W{worker_id} ⏳ 限流 p{start_page+attempt}, 等{wait}s", flush=True)
                time.sleep(wait)
                continue
            err = e.read().decode("utf-8")[:200] if e.fp else ""
            print(f"  W{worker_id} ❌ HTTP {e.code}: {err}", flush=True)
            if attempt < max_retries - 1:
                time.sleep(3)
                continue
            return f"[OCR失败 HTTP {e.code}]"
        except Exception as e:
            print(f"  W{worker_id} ❌ {e}", flush=True)
            if attempt < max_retries - 1:
                time.sleep(3)
                continue
            return f"[OCR失败: {e}]"
    return "[OCR失败: 超过重试次数]"


def main():
    doc = fitz.open(str(PDF_PATH))
    results = []

    for i in range(start_page - 1, end_page):
        page_num = i + 1
        print(f"  W{worker_id} [{page_num}/{end_page}]", end=" ", flush=True)

        page = doc[i]
        mat = fitz.Matrix(2.0, 2.0)
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("jpeg", jpg_quality=85)
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")

        text = ocr_page(img_b64)

        page_file = page_dir / f"第{page_num:03d}页.txt"
        page_file.write_text(f"=== 第 {page_num} 页 ===\n\n{text}\n", encoding="utf-8")

        results.append((page_num, text))
        print(f"✓ ({len(text)}字)", flush=True)

    doc.close()

    # 写该 worker 的合并文件
    worker_file = OUTPUT_DIR / f"worker_{worker_id}.txt"
    with open(worker_file, "w", encoding="utf-8") as f:
        for page_num, text in results:
            f.write(f"=== 第 {page_num} 页 ===\n\n{text}\n\n")
    
    print(f"  W{worker_id} 完成: {len(results)}页 -> {worker_file}", flush=True)


if __name__ == "__main__":
    main()
