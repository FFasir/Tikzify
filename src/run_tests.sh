#!/bin/bash

# 测试运行脚本
# 用于运行项目的所有测试

set -e

echo "=========================================="
echo "TikZify 测试套件"
echo "=========================================="
echo ""

# 检查是否在虚拟环境中
if [ -z "$VIRTUAL_ENV" ]; then
    echo "警告: 未检测到虚拟环境"
    echo "建议先激活虚拟环境: source venv/bin/activate"
    echo ""
fi

# 进入src目录
cd "$(dirname "$0")"

# 安装测试依赖
echo "1. 检查测试依赖..."
pip install -q pytest pytest-asyncio pytest-cov pytest-mock faker 2>/dev/null || {
    echo "安装测试依赖失败，请手动运行: pip install -r requirements.txt"
    exit 1
}
echo "✓ 测试依赖已就绪"
echo ""

# 运行所有测试
echo "2. 运行所有测试..."
echo "=========================================="
pytest tests/ -v --tb=short

echo ""
echo "=========================================="
echo "3. 生成测试覆盖率报告..."
echo "=========================================="
pytest tests/ --cov=app --cov-report=html --cov-report=term-missing

echo ""
echo "=========================================="
echo "测试完成！"
echo "=========================================="
echo ""
echo "覆盖率报告已生成到: htmlcov/index.html"
echo "可以在浏览器中打开查看详细报告"
echo ""

# 运行特定类型的测试
echo "=========================================="
echo "可用的测试命令："
echo "=========================================="
echo "运行所有测试:        pytest tests/"
echo "运行单元测试:        pytest tests/ -m unit"
echo "运行集成测试:        pytest tests/ -m integration"
echo "运行特定文件:        pytest tests/test_user.py"
echo "运行特定测试:        pytest tests/test_user.py::TestUserRegistration::test_register_success"
echo "查看覆盖率:          pytest tests/ --cov=app --cov-report=html"
echo "详细输出:            pytest tests/ -v"
echo "显示打印输出:        pytest tests/ -s"
echo ""
