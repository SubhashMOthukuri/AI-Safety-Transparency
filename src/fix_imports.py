#!/usr/bin/env python3
"""
Script to fix all relative imports in API router files
"""

import os
import re

def fix_imports_in_file(file_path):
    """Fix relative imports in a file"""
    print(f"Fixing imports in {file_path}")
    
    with open(file_path, 'r') as f:
        content = f.read()
    
    # Fix relative imports
    content = re.sub(r'from \.\.([a-zA-Z_][a-zA-Z0-9_]*)', r'from \1', content)
    content = re.sub(r'from \.\.([a-zA-Z_][a-zA-Z0-9_]*)\s+import', r'from \1 import', content)
    
    with open(file_path, 'w') as f:
        f.write(content)
    
    print(f"✅ Fixed {file_path}")

def main():
    """Fix all API router files"""
    api_dir = "api"
    
    # List of files to fix
    files_to_fix = [
        "api/data_management_router.py",
        "api/user_experience_router.py", 
        "api/system_management_router.py"
    ]
    
    for file_path in files_to_fix:
        if os.path.exists(file_path):
            fix_imports_in_file(file_path)
        else:
            print(f"⚠️  File not found: {file_path}")
    
    print("\n🎉 All imports fixed!")

if __name__ == "__main__":
    main()
