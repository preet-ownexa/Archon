"""
Archon Pipeline: LaTeX Manuscript to PDF Compiler.
Leverages Tectonic compiler to build the final publication PDF document.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional, Tuple


class PaperCompiler:
    """Compiles governed_artifacts_survey.tex into governed_artifacts_survey.pdf."""

    def __init__(self, tex_path: str = "governed_artifacts_survey.tex", pdf_path: str = "governed_artifacts_survey.pdf"):
        self.tex_path = Path(tex_path)
        self.pdf_path = Path(pdf_path)

    def find_compiler(self) -> Optional[Tuple[str, str]]:
        extra_paths = [
            "/opt/homebrew/bin",
            "/usr/local/bin",
            "/Library/TeX/texbin",
        ]
        search_path = os.pathsep.join(extra_paths + [os.environ.get("PATH", "")])

        for name in ("tectonic", "latexmk", "pdflatex", "xelatex"):
            exe = shutil.which(name, path=search_path)
            if exe:
                return name, exe
        return None

    def compile(self) -> bool:
        if not self.tex_path.exists():
            raise FileNotFoundError(f"LaTeX file not found: {self.tex_path}")

        compiler_info = self.find_compiler()
        if not compiler_info:
            raise RuntimeError("No LaTeX compiler found on PATH (checked tectonic, latexmk, pdflatex).")

        name, exe = compiler_info
        print(f"[compiler] Compiling {self.tex_path.name} -> {self.pdf_path.name} using {name} ({exe})...")

        if name == "tectonic":
            cmd = [exe, "-k", "--keep-logs", "--synctex", str(self.tex_path)]
        elif name == "latexmk":
            cmd = [exe, "-pdf", "-interaction=nonstopmode", str(self.tex_path)]
        else:
            cmd = [exe, "-interaction=nonstopmode", str(self.tex_path)]

        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            print(f"[compiler] Error during compilation:\nSTDOUT:\n{proc.stdout[-800:]}\nSTDERR:\n{proc.stderr[-800:]}")
            return False

        if self.pdf_path.exists() and self.pdf_path.stat().st_size > 0:
            size_kb = self.pdf_path.stat().st_size / 1024.0
            print(f"[compiler] Compilation SUCCESS: {self.pdf_path.name} ({size_kb:.1f} KB)")
            return True
        else:
            print("[compiler] PDF file not generated or empty.")
            return False
