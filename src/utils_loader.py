import os
from typing import List

def load_utilities(utils_dir: str) -> List[str]:
    """Loads all .vm and .f90 files from the utils directory."""
    all_code = []
    if not os.path.exists(utils_dir):
        return []
    
    # Lazy imports to avoid circular dependencies
    from yaccer import parse_file
    
    for filename in sorted(os.listdir(utils_dir)):
        path = os.path.join(utils_dir, filename)
        
        if filename.endswith(".vm"):
            with open(path, "r", encoding="utf-8") as f:
                all_code.append(f"\n// --- Utility: {filename} (Manual VM) ---")
                all_code.extend([line.strip() for line in f.readlines()])
                
        elif filename.endswith(".f90"):
            from translator import Translator
            ast = parse_file(path)
            if ast:
                t = Translator()
                t.visit(ast)
                all_code.append(f"\n// --- Utility: {filename} (Compiled from Fortran) ---")
                all_code.extend(t.code)
    
    return all_code
