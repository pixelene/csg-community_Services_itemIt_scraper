from pathlib import Path
# Define your prefix and suffix
prefix = "https://web.itemit.com/items/"

# Path to your input text file
file_path = "C:/Development/Repos-work/csg-Community-Services-Itemit-recovery/extracted_item_links/item_links_short.txt"

# Open and process the file
with open(file_path, 'r', encoding='utf-8') as file:
    for line in file:
        # Strip the line to remove trailing newline/whitespace
        clean_line = line.strip()
        
        # Append prefix and suffix
        modified_line = f"{prefix}{clean_line}"
        
        # Output the result to the terminal
        print(modified_line)
