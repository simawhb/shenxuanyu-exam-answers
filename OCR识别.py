"""
PDF OCR 脚本：将扫描版答题卡 PDF 逐页 OCR 为文本
使用百炼 qwen-vl-max 视觉模型，识别手写+印刷中文
输出：每页一个 .txt 文件 + 每部分一个合并 .txt 文件
"""
import fitz
import base64
import json
import urllib.request
import urllib.error
import time
import os
from pathlib import Path

# 配置
PDF_PATH = Path("C:/Users/whb/.claude/projects/沈轩宇答题/高一期末语文答题卡.pdf")
OUTPUT_DIR = Path("C:/Users/whb/.claude/projects/沈轩宇答题/OCR结果")
API_URL = "https://ws-228fipkifi4otj82.cn-beijing.maas.aliyuncs.com/compatible-mode/v1/chat/completions"
API_KEY = "sk-5c8e174992f74375a1605f339788dff2"
MODEL = "qwen-vl-max"

# 拆分映射（与之前拆分PDF一致）
PARTS = [
    (1, 1, 12),
    (2, 13, 27),
    (3, 28, 44),
    (4, 45, 68),
    (5, 69, 88),
    (6, 89, 103),
    (7, 104, 118),
    (8, 119, 134),
    (9, 135, 152),
    (10, 153, 164),
]

OUTPUT_DIR.mkdir(exist_ok=True)
(OUTPUT_DIR / "按页").mkdir(exist_ok=True)
(OUTPUT_DIR / "按部分").mkdir(exist_ok=True)

OCR_PROMPT = (
    "请仔细识别并转录这张图片中的所有文字内容，包括手写文字。"
    "保持原始格式和顺序，不要遗漏任何内容。"
    "如果是答题卡，请识别姓名、考号、班级、题目和答案。"
    "如果是试卷，请识别题目和选项。"
    "只输出识别到的文字，不要添加额外说明。"
)


def ocr_page(img_b64: str, max_retries: int = 3) -> str:
    """调用 qwen-vl-max 识别单页图片"""
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"},
                    },
                    {"type": "text", "text": OCR_PROMPT},
                ],
            }
        ],
        "max_tokens": 4096,
    }

    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(
                API_URL,
                data=json.dumps(payload).encode("utf-8"),
                method="POST",
            )
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", f"Bearer {API_KEY}")

            with urllib.request.urlopen(req, timeout=90) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                return result["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8") if e.fp else ""
            if e.code == 429:
                wait = min(10 * (attempt + 1), 30)
                print(f"  ⏳ 限流，等待 {wait}s...")
                time.sleep(wait)
                continue
            print(f"  ❌ HTTP {e.code}: {err_body[:200]}")
            if attempt < max_retries - 1:
                time.sleep(3)
                continue
            return f"[OCR失败 HTTP {e.code}]"
        except Exception as e:
            print(f"  ❌ {e}")
            if attempt < max_retries - 1:
                time.sleep(3)
                continue
            return f"[OCR失败: {e}]"

    return "[OCR失败: 超过重试次数]"


def main():
    doc = fitz.open(str(PDF_PATH))
    total_pages = len(doc)
    print(f"开始 OCR：共 {total_pages} 页\n")

    # 用于存储每部分文本
    part_texts = {p[0]: [] for p in PARTS}

    for i in range(total_pages):
        page_num = i + 1
        print(f"[{page_num}/{total_pages}] 正在识别...", end=" ", flush=True)

        # 渲染页面为 JPEG
        page = doc[i]
        mat = fitz.Matrix(2.0, 2.0)  # 2x ≈ 144 DPI
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("jpeg", jpg_quality=85)
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")

        # OCR
        text = ocr_page(img_b64)

        # 保存单页文本
        page_file = OUTPUT_DIR / "按页" / f"第{page_num:03d}页.txt"
        page_file.write_text(f"=== 第 {page_num} 页 ===\n\n{text}\n", encoding="utf-8")

        # 找到所属部分
        for part_num, start, end in PARTS:
            if start <= page_num <= end:
                part_texts[part_num].append(f"=== 第 {page_num} 页 ===\n\n{text}\n")
                break

        print(f"✓ ({len(text)} 字)")

        # 小延迟避免限流
        if page_num % 10 == 0:
            time.sleep(1)

    doc.close()

    # 保存每部分合并文本
    print("\n保存合并文件...")
    for part_num, _, _ in PARTS:
        texts = part_texts[part_num]
        part_file = OUTPUT_DIR / "按部分" / f"第{part_num:02d}部分_全文.txt"
        part_file.write_text("\n\n".join(texts), encoding="utf-8")
        print(f"  第{part_num:02d}部分: {len(texts)} 页, {sum(len(t) for t in texts)} 字")

    # 保存总汇总
    all_file = OUTPUT_DIR / "全部OCR文本.txt"
    all_text = "\n\n".join(
        "\n\n".join(part_texts[p[0]]) for p in PARTS
    )
    all_file.write_text(all_text, encoding="utf-8")
    print(f"\n全部完成！")
    print(f"  按页文件: {OUTPUT_DIR / '按页'} ({total_pages} 个文件)")
    print(f"  按部分文件: {OUTPUT_DIR / '按部分'} ({len(PARTS)} 个文件)")
    print(f"  汇总文件: {all_file}")


if __name__ == "__main__":
    main()
