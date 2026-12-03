"""
One command after adding or removing skills or plugins:  python refresh.py
Copies at-risk skills to books/, rebuilds catalog and index, then checks the library.
"""
import os, subprocess, sys
LIB = os.path.dirname(os.path.abspath(__file__))
for step in (["restore_books.py", "--apply"], ["build_catalog.py"], ["build_index.py"], ["check_library.py"]):
    print(f"\n=== {' '.join(step)}", flush=True)
    if subprocess.run([sys.executable, os.path.join(LIB, step[0]), *step[1:]]).returncode and step[0] != "check_library.py":
        sys.exit(f"Stopped at {step[0]}; later steps were not run.")
