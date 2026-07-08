"""
app/services/compile_service.py

功能：将传入的 TikZ 代码包装到最小 LaTeX 文档中，调用系统 `pdflatex` 编译为 PDF，
并尝试生成前端预览（优先 SVG，通过 `pdftocairo` 或 `pdf2svg`；如不可用并安装了 PyMuPDF，则生成 PNG）。

依赖（系统/可选）：
- TeX 发行版（包含 `pdflatex`）
- 可选：`poppler` （提供 `pdftocairo`）或 `pdf2svg`
- 可选：Python 包 `PyMuPDF`（用于在没有系统工具时生成 PNG 预览）

返回值（dict）：
{
  "success": bool,
  "pdf_path": str | None,         # 服务器文件系统路径
  "preview_svg_path": str | None,# 如果生成了 svg，则返回 svg 路径
  "preview_png_path": str | None,# 如果生成了 png 预览，则返回 png 路径
    "tex_path": str | None,         # 始终写出的 tex 文件
    "dependency_missing": bool,     # 是否缺少系统依赖
  "log": str                      # 编译与转换日志
}
"""
from __future__ import annotations

import os
import shutil
import subprocess
import uuid
import re
from pathlib import Path
from typing import Optional, Sequence


# Prefer Unicode-capable engines so Chinese labels in TikZ nodes work out of the box.
# Fallback to pdflatex only when xelatex/lualatex is unavailable.
PDFLATEX_CANDIDATES: Sequence[str] = ("xelatex", "lualatex", "pdflatex")


def _looks_like_full_latex_document(source: str) -> bool:
    if not source:
        return False
    lower = source.lower()
    return "\\documentclass" in lower or ("\\begin{document}" in lower and "\\end{document}" in lower)


def _write_full_tex(tex_path: Path, tex_source: str) -> None:
    tex_path.write_text(tex_source, encoding="utf-8")


def compile_latex_document_to_pdf(
    tex_source: str,
    output_dir: str,
    filename_prefix: Optional[str] = None,
    timeout: int = 30,
) -> dict:
    """Compile a full LaTeX document (already includes documentclass + document env)."""
    out_dir = Path(output_dir)
    uid = filename_prefix or uuid.uuid4().hex
    run_dir = out_dir / uid
    _ensure_dir(run_dir)

    tex_fname = "main.tex"
    pdf_fname = "main.pdf"

    tex_path = run_dir / tex_fname
    pdf_path = run_dir / pdf_fname

    log_parts: list[str] = []
    try:
        _write_full_tex(tex_path, tex_source)
        log_parts.append(f"Wrote tex to {tex_path.as_posix()}")

        pdflatex_bin, pdflatex_diag = _pick_binary("PDFLATEX_BIN", PDFLATEX_CANDIDATES)
        if not pdflatex_bin:
            log_parts.append(
                "Missing TeX compiler. Install TeX Live/MiKTeX or set PDFLATEX_BIN env variable."
            )
            log_parts.extend(pdflatex_diag)
            structured_error = {
                "error_type": "MISSING_DEPENDENCY",
                "error_message": "TeX compiler not found",
                "error_line_hint": None,
            }
            return {
                "success": False,
                "pdf_path": None,
                "preview_svg_path": None,
                "preview_png_path": None,
                "tex_path": tex_path.as_posix(),
                "dependency_missing": True,
                "log": "\n".join(log_parts),
                **structured_error,
            }
        log_parts.append(f"Using LaTeX compiler: {pdflatex_bin}")

        cmd = [pdflatex_bin, "-interaction=nonstopmode", tex_fname]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=run_dir)
        if proc.stdout:
            log_parts.append(proc.stdout)
        if proc.returncode != 0:
            if proc.stderr:
                log_parts.append(proc.stderr)
            structured_error = _parse_latex_error("\n".join(log_parts))
            return {
                "success": False,
                "pdf_path": None,
                "preview_svg_path": None,
                "preview_png_path": None,
                "log": "\n".join(log_parts),
                "tex_path": tex_path.as_posix(),
                "dependency_missing": False,
                **structured_error,
            }

        if not pdf_path.exists():
            log_parts.append("pdf not produced")
            structured_error = _parse_latex_error("\n".join(log_parts))
            return {
                "success": False,
                "pdf_path": None,
                "preview_svg_path": None,
                "preview_png_path": None,
                "log": "\n".join(log_parts),
                "tex_path": tex_path.as_posix(),
                "dependency_missing": False,
                **structured_error,
            }

        # Reuse the existing preview conversion logic by delegating to compile_tikz_to_pdf's tail.
        # For full documents we still want previews in the same run_dir.
        # We'll try the same converters as compile_tikz_to_pdf.
        preview_svg = None
        preview_png = None

        pdftocairo = shutil.which("pdftocairo")
        pdf2svg = shutil.which("pdf2svg")
        if pdftocairo:
            try:
                outbase = str(run_dir / "main")
                cmd = [pdftocairo, "-svg", str(pdf_path), outbase]
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                if p.stdout:
                    log_parts.append(f"pdftocairo stdout: {p.stdout}")
                if p.returncode == 0:
                    cand1 = run_dir / "main.svg"
                    cand2 = run_dir / "main-1.svg"
                    if cand2.exists() and not cand1.exists():
                        try:
                            cand2.replace(cand1)
                        except Exception:
                            pass
                    if cand1.exists():
                        preview_svg = str(cand1)
                    elif cand2.exists():
                        preview_svg = str(cand2)
                else:
                    if p.stderr:
                        log_parts.append(f"pdftocairo failed: {p.stderr}")
            except Exception as e:
                log_parts.append(f"pdftocairo exception: {e}")

        if not preview_svg and pdf2svg:
            try:
                svg_path = run_dir / "main.svg"
                cmd = [pdf2svg, str(pdf_path), str(svg_path), "1"]
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                if p.stdout:
                    log_parts.append(f"pdf2svg stdout: {p.stdout}")
                if p.returncode == 0 and svg_path.exists():
                    preview_svg = str(svg_path)
                else:
                    if p.stderr:
                        log_parts.append(f"pdf2svg failed: {p.stderr}")
            except Exception as e:
                log_parts.append(f"pdf2svg exception: {e}")
        elif not preview_svg:
            log_parts.append("Neither pdftocairo nor pdf2svg is available; skipping SVG preview.")

        if not preview_svg:
            try:
                import fitz  # PyMuPDF

                png_path = run_dir / "main.png"
                doc = fitz.open(str(pdf_path))
                page = doc.load_page(0)
                pix = page.get_pixmap(dpi=150)
                pix.save(str(png_path))
                preview_png = str(png_path)
                log_parts.append("Generated PNG via PyMuPDF")
            except Exception as e:
                log_parts.append(f"PyMuPDF/png fallback unavailable: {e}")

        return {
            "success": True,
            "pdf_path": pdf_path.as_posix(),
            "preview_svg_path": preview_svg,
            "preview_png_path": preview_png,
            "tex_path": tex_path.as_posix(),
            "dependency_missing": False,
            "log": "\n".join(log_parts),
            "error_type": None,
            "error_message": None,
            "error_line_hint": None,
        }
    except subprocess.TimeoutExpired as t:
        return {
            "success": False,
            "pdf_path": None,
            "preview_svg_path": None,
            "preview_png_path": None,
            "tex_path": str(tex_path) if 'tex_path' in locals() else None,
            "dependency_missing": False,
            "log": f"Timeout: {t}",
            "error_type": "TIMEOUT",
            "error_message": str(t),
            "error_line_hint": None,
        }
    except Exception as e:
        return {
            "success": False,
            "pdf_path": None,
            "preview_svg_path": None,
            "preview_png_path": None,
            "tex_path": str(tex_path) if 'tex_path' in locals() else None,
            "dependency_missing": False,
            "log": str(e),
            "error_type": "RUNTIME_ERROR",
            "error_message": str(e),
            "error_line_hint": None,
        }


class CompileService:
    """Backwards-compatible compile service used by older tests/clients."""

    def compile_tikz(self, tikz_code: str, output_dir: str, timeout: int = 30) -> dict:
        try:
            if not tikz_code or not str(tikz_code).strip():
                return {"success": False, "error": "empty tikz code"}

            # Some callers provide a full LaTeX document; compile it as-is.
            if _looks_like_full_latex_document(str(tikz_code)):
                raw = compile_latex_document_to_pdf(
                    tex_source=str(tikz_code),
                    output_dir=str(output_dir),
                    filename_prefix=uuid.uuid4().hex,
                    timeout=int(timeout),
                )
            else:
                raw = compile_tikz_to_pdf(
                    tikz_code=str(tikz_code),
                    output_dir=str(output_dir),
                    filename_prefix=uuid.uuid4().hex,
                    timeout=int(timeout),
                )

            out: dict = {
                "success": bool(raw.get("success")),
            }
            if raw.get("pdf_path"):
                out["pdf_path"] = raw.get("pdf_path")
            if raw.get("preview_svg_path"):
                out["svg_path"] = raw.get("preview_svg_path")
            if raw.get("preview_png_path"):
                out["png_path"] = raw.get("preview_png_path")

            if not out["success"]:
                err = raw.get("error_message") or raw.get("log") or "compile failed"
                out["error"] = err
            return out
        except Exception as e:
            return {"success": False, "error": str(e)}


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _pick_binary(env_var: str, candidates: Sequence[str]) -> tuple[str | None, list[str]]:
    """Resolve executable path via env override or PATH lookup, collecting diagnostics."""
    diagnostics: list[str] = []
    override = os.getenv(env_var)
    if override:
        candidate_path = Path(override)
        if candidate_path.exists():
            return str(candidate_path), diagnostics
        diagnostics.append(f"{env_var}={override} does not exist")

    for cand in candidates:
        located = shutil.which(cand)
        if located:
            return located, diagnostics
        diagnostics.append(f"{cand} not found in PATH")

    return None, diagnostics


def _write_tex_file(tex_path: Path, tikz_code: str) -> None:
    # Include UTF-8 support and common TikZ libraries to avoid "Unknown function" errors
    # when generated TikZ code uses positioning (below=of), arrows, shapes, or calc
    tex_content = f"""\\documentclass[tikz,border=2pt]{{standalone}}
\\usepackage{{ctex}}
\\usepackage{{tikz}}
\\usetikzlibrary{{positioning,arrows.meta,shapes,shapes.geometric,calc}}
\\begin{{document}}
{tikz_code}
\\end{{document}}
"""
    tex_path.write_text(tex_content, encoding="utf-8")

def _parse_latex_error(log: str) -> dict[str, Optional[str]]:
    """Extract a structured LaTeX error summary for downstream consumers."""
    error_type: Optional[str] = "LATEX_COMPILATION_ERROR"
    error_message: Optional[str] = None
    error_line_hint: Optional[str] = None

    lines = log.splitlines()

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("!"):
            error_message = stripped.lstrip("! ") or stripped
            break

    for line in lines:
        match = re.search(r"l\.\s*(\d+)", line)
        if match:
            error_line_hint = line.strip()
            break

    if not error_message:
        error_message = next((ln.strip() for ln in lines if ln.strip()), None)

    return {
        "error_type": error_type,
        "error_message": error_message,
        "error_line_hint": error_line_hint,
    }


def compile_tikz_to_pdf(
    tikz_code: str,
    output_dir: str = "app/static/outputs",
    filename_prefix: Optional[str] = None,
    timeout: int = 30,
) -> dict:
    """Compile TikZ code to PDF and try to produce a preview for frontend.

    - `output_dir` is a relative path inside the project by default.
    - Function returns absolute paths; adapt to your frontend routing (e.g., strip leading `app/` to expose via `/static/outputs`).
    """
    out_dir = Path(output_dir)
    uid = filename_prefix or uuid.uuid4().hex
    run_dir = out_dir / uid
    _ensure_dir(run_dir)

    tex_fname = "main.tex"
    pdf_fname = "main.pdf"
    svg_fname = "main.svg"
    png_fname = "main.png"

    tex_path = run_dir / tex_fname
    pdf_path = run_dir / pdf_fname
    svg_path = run_dir / svg_fname
    png_path = run_dir / png_fname

    log_parts = []

    try:
        _write_tex_file(tex_path, tikz_code)
        log_parts.append(f"Wrote tex to {tex_path.as_posix()}")

        pdflatex_bin, pdflatex_diag = _pick_binary("PDFLATEX_BIN", PDFLATEX_CANDIDATES)
        if not pdflatex_bin:
            log_parts.append(
                "Missing TeX compiler. Install TeX Live/MiKTeX or set PDFLATEX_BIN env variable."
            )
            log_parts.extend(pdflatex_diag)
            structured_error = {
                "error_type": "MISSING_DEPENDENCY",
                "error_message": "TeX compiler not found",
                "error_line_hint": None,
            }
            return {
                "success": False,
                "pdf_path": None,
                "preview_svg_path": None,
                "preview_png_path": None,
                "tex_path": tex_path.as_posix(),
                "dependency_missing": True,
                "log": "\n".join(log_parts),
                **structured_error,
            }
        log_parts.append(f"Using LaTeX compiler: {pdflatex_bin}")

        # Run pdflatex with requested interaction mode on main.tex inside per-task run_dir
        cmd = [
            pdflatex_bin,
            "-interaction=nonstopmode",
            tex_fname,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=run_dir)
        if proc.stdout:
            log_parts.append(proc.stdout)
        if proc.returncode != 0:
            if proc.stderr:
                log_parts.append(proc.stderr)
            structured_error = _parse_latex_error("\n".join(log_parts))
            return {
                "success": False,
                "pdf_path": None,
                "preview_svg_path": None,
                "preview_png_path": None,
                "log": "\n".join(log_parts),
                "tex_path": tex_path.as_posix(),
                "dependency_missing": False,
                **structured_error,
            }

        if not pdf_path.exists():
            log_parts.append("pdf not produced")
            structured_error = _parse_latex_error("\n".join(log_parts))
            return {
                "success": False,
                "pdf_path": None,
                "preview_svg_path": None,
                "preview_png_path": None,
                "log": "\n".join(log_parts),
                "tex_path": tex_path.as_posix(),
                "dependency_missing": False,
                **structured_error,
            }

        # Try SVG conversion: prefer pdftocairo, then pdf2svg
        preview_svg = None
        preview_png = None

        pdftocairo = shutil.which("pdftocairo")
        pdf2svg = shutil.which("pdf2svg")
        if pdftocairo:
            try:
                # pdftocairo -svg <in.pdf> <outbase> will create <outbase>.svg or <outbase>-1.svg
                # Write into the task's run_dir to keep outputs together and make cleanup predictable.
                outbase = str(run_dir / "main")
                # 清理旧的预览文件：避免 pdftocairo 输出 main-1.svg 而旧 main.svg 仍被沿用
                try:
                    cand1 = run_dir / "main.svg"
                    cand2 = run_dir / "main-1.svg"
                    if cand1.exists():
                        cand1.unlink()
                    if cand2.exists():
                        cand2.unlink()
                except Exception:
                    pass
                cmd = [pdftocairo, "-svg", str(pdf_path), outbase]
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                if p.stdout:
                    log_parts.append(f"pdftocairo stdout: {p.stdout}")
                if p.returncode == 0:
                    # pdftocairo may produce files like main.svg or main-1.svg depending on version
                    cand1 = run_dir / "main.svg"
                    cand2 = run_dir / "main-1.svg"
                    # 优先把 main-1.svg 规范化为 main.svg（覆盖式），确保预览 URL 稳定且内容最新
                    if cand2.exists():
                        try:
                            if cand1.exists():
                                cand1.unlink()
                            cand2.replace(cand1)
                        except Exception:
                            # 若 replace 失败，则退回直接使用 main-1.svg
                            pass
                    if cand1.exists():
                        preview_svg = str(cand1)
                    elif cand2.exists():
                        preview_svg = str(cand2)
                else:
                    if p.stderr:
                        log_parts.append(f"pdftocairo failed: {p.stderr}")
            except Exception as e:
                log_parts.append(f"pdftocairo exception: {e}")

        if not preview_svg and pdf2svg:
            try:
                # pdf2svg <in.pdf> <out.svg> <page>
                cmd = [pdf2svg, str(pdf_path), str(svg_path), "1"]
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                if p.stdout:
                    log_parts.append(f"pdf2svg stdout: {p.stdout}")
                if p.returncode == 0 and svg_path.exists():
                    preview_svg = str(svg_path)
                else:
                    if p.stderr:
                        log_parts.append(f"pdf2svg failed: {p.stderr}")
            except Exception as e:
                log_parts.append(f"pdf2svg exception: {e}")
        elif not preview_svg:
            log_parts.append("Neither pdftocairo nor pdf2svg is available; skipping SVG preview.")

        # 如果没有生成 svg，尝试用 PyMuPDF 渲染 PNG（可选依赖）
        if not preview_svg:
            try:
                import fitz  # PyMuPDF

                doc = fitz.open(str(pdf_path))
                page = doc.load_page(0)
                pix = page.get_pixmap(dpi=150)
                pix.save(str(png_path))
                preview_png = str(png_path)
                log_parts.append("Generated PNG via PyMuPDF")
            except Exception as e:
                log_parts.append(f"PyMuPDF/png fallback unavailable: {e}")

        return {
            "success": True,
            "pdf_path": pdf_path.as_posix(),
            "preview_svg_path": preview_svg,
            "preview_png_path": preview_png,
            "tex_path": tex_path.as_posix(),
            "dependency_missing": False,
            "log": "\n".join(log_parts),
            "error_type": None,
            "error_message": None,
            "error_line_hint": None,
        }

    except subprocess.TimeoutExpired as t:
        return {
            "success": False,
            "pdf_path": None,
            "preview_svg_path": None,
            "preview_png_path": None,
            "tex_path": str(tex_path) if 'tex_path' in locals() else None,
            "dependency_missing": False,
            "log": f"Timeout: {t}",
            "error_type": "TIMEOUT",
            "error_message": str(t),
            "error_line_hint": None,
        }
    except Exception as e:
        return {
            "success": False,
            "pdf_path": None,
            "preview_svg_path": None,
            "preview_png_path": None,
            "tex_path": str(tex_path) if 'tex_path' in locals() else None,
            "dependency_missing": False,
            "log": str(e),
            "error_type": "RUNTIME_ERROR",
            "error_message": str(e),
            "error_line_hint": None,
        }
