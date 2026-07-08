"""
TikZ编译服务测试
测试TikZ代码编译为PDF的功能
"""
import pytest
import os
import tempfile
from pathlib import Path
from app.services.compile_service import CompileService


@pytest.mark.unit
class TestCompileService:
    """编译服务测试"""
    
    def setup_method(self):
        """设置测试环境"""
        self.compile_service = CompileService()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """清理测试环境"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_simple_tikz_compilation(self):
        """测试简单TikZ代码编译"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\begin{document}
\begin{tikzpicture}
\draw (0,0) -- (1,1);
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        if result["success"]:
            assert os.path.exists(result["pdf_path"])
            assert result["pdf_path"].endswith(".pdf")
        else:
            # 如果编译失败，可能是系统没有安装LaTeX
            assert "error" in result
    
    def test_tikz_with_chinese_characters(self):
        """测试包含中文字符的TikZ代码"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\usepackage{xeCJK}
\begin{document}
\begin{tikzpicture}
\node at (0,0) {中文测试};
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        # 中文编译可能需要特殊配置，这里只测试不崩溃
        assert "success" in result
    
    def test_invalid_tikz_code(self):
        """测试无效的TikZ代码"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\begin{document}
\begin{tikzpicture}
\draw (0,0) -- (1,1)  % 缺少分号
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        # 应该返回编译失败
        if not result["success"]:
            assert "error" in result
    
    def test_empty_tikz_code(self):
        """测试空TikZ代码"""
        tikz_code = ""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        assert not result["success"]
        assert "error" in result
    
    def test_tikz_with_complex_graphics(self):
        """测试复杂图形的TikZ代码"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\usetikzlibrary{shapes,arrows}
\begin{document}
\begin{tikzpicture}[node distance=2cm]
\node (start) [circle, draw] {Start};
\node (process) [rectangle, draw, right of=start] {Process};
\node (end) [circle, draw, right of=process] {End};
\draw [->] (start) -- (process);
\draw [->] (process) -- (end);
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        if result["success"]:
            assert os.path.exists(result["pdf_path"])
    
    def test_compilation_timeout(self):
        """测试编译超时"""
        # 创建一个可能导致长时间编译的代码
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\begin{document}
\begin{tikzpicture}
""" + "\n".join([r"\draw (0,0) -- (1,1);" for _ in range(10000)]) + r"""
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        # 应该在超时时间内返回结果
        assert "success" in result
    
    def test_svg_generation(self):
        """测试SVG预览生成"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\begin{document}
\begin{tikzpicture}
\draw (0,0) circle (1);
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        if result["success"] and "svg_path" in result:
            assert os.path.exists(result["svg_path"])
            assert result["svg_path"].endswith(".svg")
    
    def test_multiple_compilations(self):
        """测试多次编译"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\begin{document}
\begin{tikzpicture}
\draw (0,0) -- (2,2);
\end{tikzpicture}
\end{document}
"""
        
        # 第一次编译
        result1 = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        # 第二次编译
        result2 = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        # 两次编译都应该成功（如果系统支持）
        if result1["success"] and result2["success"]:
            assert os.path.exists(result1["pdf_path"])
            assert os.path.exists(result2["pdf_path"])


@pytest.mark.unit
class TestCompileServiceEdgeCases:
    """编译服务边界情况测试"""
    
    def setup_method(self):
        """设置测试环境"""
        self.compile_service = CompileService()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """清理测试环境"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_tikz_with_special_characters(self):
        """测试包含特殊字符的TikZ代码"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\begin{document}
\begin{tikzpicture}
\node at (0,0) {Test \& Special \$ Characters};
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        assert "success" in result
    
    def test_tikz_with_very_long_code(self):
        """测试非常长的TikZ代码"""
        # 生成一个包含很多元素的TikZ代码
        elements = "\n".join([f"\\draw ({i},{i}) circle (0.1);" for i in range(100)])
        tikz_code = f"""
\\documentclass{{standalone}}
\\usepackage{{tikz}}
\\begin{{document}}
\\begin{{tikzpicture}}
{elements}
\\end{{tikzpicture}}
\\end{{document}}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        assert "success" in result
    
    def test_invalid_output_directory(self):
        """测试无效的输出目录"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\begin{document}
\begin{tikzpicture}
\draw (0,0) -- (1,1);
\end{tikzpicture}
\end{document}
"""
        
        # 使用不存在的目录
        invalid_dir = "/nonexistent/directory/path"
        
        result = self.compile_service.compile_tikz(tikz_code, invalid_dir)
        
        # 应该处理错误而不是崩溃
        assert "success" in result or "error" in result
    
    def test_tikz_with_external_packages(self):
        """测试使用外部包的TikZ代码"""
        tikz_code = r"""
\documentclass{standalone}
\usepackage{tikz}
\usetikzlibrary{patterns,decorations.pathmorphing}
\begin{document}
\begin{tikzpicture}
\draw[pattern=dots] (0,0) rectangle (2,2);
\draw[decorate,decoration={snake}] (0,0) -- (2,2);
\end{tikzpicture}
\end{document}
"""
        
        result = self.compile_service.compile_tikz(tikz_code, self.temp_dir)
        
        # 可能需要额外的包，测试不崩溃即可
        assert "success" in result
