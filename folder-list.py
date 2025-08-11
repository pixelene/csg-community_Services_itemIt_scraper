import os
import csv

def save_folder_names_to_csv(start_folder, csv_path):
    """
    Reads all folder names inside 'start_folder' and writes them to 'csv_path'.
    """
    try:
        # Get only folders (directories)
        folder_names = [
            name for name in os.listdir(start_folder)
            if os.path.isdir(os.path.join(start_folder, name))
        ]

        # Write to CSV
        with open(csv_path, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(["Folder Name"])  # Header row
            for folder in folder_names:
                writer.writerow([folder])

        print(f"✅ CSV created successfully at: {csv_path}")
        print(f"📂 {len(folder_names)} folders found.")
    
    except Exception as e:
        print(f"❌ Error: {e}")

# --- Example usage ---
if __name__ == "__main__":
    # Change these paths to your needs
    start_folder = r"C:\Development\Repos-work\csg-Community-Services-Itemit-recovery\page\output"
    csv_save_path = r"C:\Development\Repos-work\csg-Community-Services-Itemit-recovery\page\output\folder_list.csv"

    save_folder_names_to_csv(start_folder, csv_save_path)
