from pathlib import Path
from bs4 import BeautifulSoup

# Setup paths
input_dir = Path(r"C:\Development\Repos-work\csg-Community-Services-Itemit-recovery\html_files_last")
output_dir = Path("extracted_item_links")
output_file = output_dir / "item_links.txt"
output_dir.mkdir(parents=True, exist_ok=True)

# Collect HTML files
html_files = list(input_dir.glob("*.html"))
print(f"🔍 Found {len(html_files)} HTML files in: {input_dir}")

all_items = []

# Process each HTML file
for html_path in html_files:
    print(f"\n📄 Processing file: {html_path.name}")
    
    html_content = html_path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html_content, "lxml")

    table = soup.select_one("table.all-item-report-table")
    if not table:
        print("❌ No table with class 'all-item-report-table' found.")
        continue

    print("✅ Found target table.")

    tbody = table.find("tbody")
    if not tbody:
        print("❌ No <tbody> found in table.")
        continue

    rows = tbody.find_all("tr")
    print(f"🔢 Found {len(rows)} rows in <tbody>.")

    for i, row in enumerate(rows, 1):
        print(f"  🔎 Row {i}:")
        
        archived_span = row.find("span", attrs={
            "data-tooltip-id": lambda x: x and x.startswith("item-archived")
        })

        tooltip_id = archived_span["data-tooltip-id"] if archived_span else None

        if tooltip_id:
            print(f"    🆔 Found tooltip ID: {tooltip_id}")
            item_id = tooltip_id.replace("item-archived-", "")
            all_items.append(item_id)
        else:
            print("    ⚠️ No 'item-archived' tooltip ID found.")

# Write results
if all_items:
    with output_file.open("w", encoding="utf-8") as f:
        for item_id in all_items:
            f.write(f"{item_id}\n")
    print(f"\n✅ Extracted {len(all_items)} items. Saved to: {output_file}")
else:
    print("\n❌ No items extracted. Check HTML structure or logs above.")
