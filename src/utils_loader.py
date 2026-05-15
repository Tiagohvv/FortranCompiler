import os
from typing import List
from context import Context

def load_utilities(utils_dir: str, context: Context) -> List[str]:
    """Loads manual VM utilities before falling back to compiling .f90 utilities."""
    all_code = []
    if not os.path.exists(utils_dir):
        return []

    manual_stems = set()
    for filename in sorted(os.listdir(utils_dir)):
        path = os.path.join(utils_dir, filename)
        if filename.endswith((".vm")):
            stem = filename.removesuffix(".vm").upper()
            manual_stems.add(stem)
            with open(path, "r", encoding="utf-8") as f:
                all_code.append(f"\n// --- Utility: {filename} (Manual VM) ---")
                all_code.extend([line.strip() for line in f.readlines()])

    parse_file = None
    for filename in sorted(os.listdir(utils_dir)):
        path = os.path.join(utils_dir, filename)
        if filename.endswith(".f90"):
            stem = os.path.splitext(filename)[0].upper()
            if stem in manual_stems:
                continue
            if parse_file is None:
                # Lazy import to avoid circular dependencies unless a Fortran utility is needed.
                from yaccer import parse_file
            ast = parse_file(path)
            if ast:
                code = ast.to_vm(context)
                all_code.append(f"\n// --- Utility: {filename} (Compiled from Fortran) ---")
                all_code.append(code)

    return all_code
