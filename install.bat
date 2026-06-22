@echo off
REM Windows 一键安装脚本（后端）
setlocal
echo [1/3] 创建虚拟环境...
python -m venv .venv
call .venv\Scripts\activate.bat
echo [2/3] 安装依赖...
python -m pip install -U pip
pip install -e ".[dev,vec]"
echo [3/3] 完成。运行: uvicorn finagent.api.app:app --reload
endlocal
