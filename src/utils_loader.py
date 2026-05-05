import os
from typing import List

def load_utilities(utils_dir: str) -> List[str]:
    """Loads all .vm files from the utils directory and returns them as a list of lines."""
    all_code = []
    if not os.path.exists(utils_dir):
        return []
    
    for filename in sorted(os.listdir(utils_dir)):
        if filename.endswith(".vm"):
            path = os.path.join(utils_dir, filename)
            with open(path, "r", encoding="utf-8") as f:
                all_code.append(f"\n// --- Utility: {filename} ---")
                all_code.extend([line.strip() for line in f.readlines()])
    
    return all_code
