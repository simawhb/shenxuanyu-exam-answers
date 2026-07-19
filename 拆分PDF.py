import pypdf
import os
from pathlib import Path

PDF_PATH = Path("C:/Users/whb/.claude/projects/沈轩宇答题/高一期末语文答题卡.pdf")
OUTPUT_DIR = Path("C:/Users/whb/.claude/projects/沈轩宇答题/拆分结果")
MAX_SIZE = 10 * 1024 * 1024  # 10 MB

OUTPUT_DIR.mkdir(exist_ok=True)

reader = pypdf.PdfReader(str(PDF_PATH))
total_pages = len(reader.pages)

# Greedily group pages into files under MAX_SIZE.
# We write the current group to a temporary byte buffer to get the actual size,
# because page byte sizes in the original file are not directly exposed.
groups = []
current_group = []

def group_size(pages):
    writer = pypdf.PdfWriter()
    for p in pages:
        writer.add_page(p)
    import io
    buf = io.BytesIO()
    writer.write(buf)
    return buf.tell()

for i, page in enumerate(reader.pages):
    candidate = current_group + [page]
    size = group_size(candidate)
    if size > MAX_SIZE and current_group:
        # Start new group with current page
        groups.append(current_group)
        current_group = [page]
    else:
        current_group = candidate

if current_group:
    groups.append(current_group)

# Write each group as a separate PDF
output_files = []
for idx, group in enumerate(groups, start=1):
    writer = pypdf.PdfWriter()
    for page in group:
        writer.add_page(page)
    out_path = OUTPUT_DIR / f"高一期末语文答题卡_第{idx:02d}部分.pdf"
    with open(out_path, "wb") as f:
        writer.write(f)
    output_files.append(out_path)
    print(f"第 {idx:02d} 部分：页 {sum(len(g) for g in groups[:idx-1])+1}-{sum(len(g) for g in groups[:idx])}，共 {len(group)} 页，大小 {out_path.stat().st_size/1024/1024:.2f} MB")

print(f"\n总计：{total_pages} 页 -> {len(output_files)} 个文件")
print(f"输出目录：{OUTPUT_DIR}")

# Verify all files are under 10MB
for f in output_files:
    size = f.stat().st_size
    if size > MAX_SIZE:
        print(f"⚠️ 警告：{f.name} 超过 10MB ({size/1024/1024:.2f} MB)")
    else:
        print(f"✓ {f.name}: {size/1024/1024:.2f} MB")
