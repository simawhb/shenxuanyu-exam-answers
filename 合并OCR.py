"""
合并5个 Worker 的输出为按部分（10部分）和汇总文件
"""
from pathlib import Path

OUTPUT_DIR = Path("C:/Users/whb/.claude/projects/沈轩宇答题/OCR结果")
PAGE_DIR = OUTPUT_DIR / "按页"
PART_DIR = OUTPUT_DIR / "按部分"
PART_DIR.mkdir(exist_ok=True)

# 拆分映射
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

total_chars = 0

# 合并每部分
for part_num, start, end in PARTS:
    part_lines = []
    part_chars = 0
    for page_num in range(start, end + 1):
        page_file = PAGE_DIR / f"第{page_num:03d}页.txt"
        if page_file.exists():
            text = page_file.read_text(encoding="utf-8")
            part_lines.append(text)
            part_chars += len(text)
    
    part_file = PART_DIR / f"第{part_num:02d}部分_全文.txt"
    part_file.write_text("\n\n".join(part_lines), encoding="utf-8")
    total_chars += part_chars
    print(f"第{part_num:02d}部分: {end-start+1}页, {part_chars}字")

# 合并全部
print(f"\n总计: {total_chars}字")

# 全部汇总
all_lines = []
for part_num, _, _ in PARTS:
    part_file = PART_DIR / f"第{part_num:02d}部分_全文.txt"
    if part_file.exists():
        all_lines.append(part_file.read_text(encoding="utf-8"))

all_file = OUTPUT_DIR / "全部OCR文本.txt"
all_file.write_text("\n\n".join(all_lines), encoding="utf-8")
print(f"汇总: {all_file} ({all_file.stat().st_size/1024:.0f} KB)")

# 清理 worker 文件
for w in ['A','B','C','D','E']:
    wf = OUTPUT_DIR / f"worker_{w}.txt"
    if wf.exists():
        wf.unlink()
print("Worker临时文件已清理")
