#!/usr/bin/env python3
"""
跨平台启动脚本

功能概述：
1. 自动检测Python依赖
2. 检查端口占用并自动切换
3. 启动Flask Web应用
4. 自动打开浏览器访问应用
5. 实时显示应用日志
6. 支持优雅停止应用

跨平台兼容性：
- Windows: 支持
- macOS: 支持  
- Linux: 支持
"""

import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

def get_project_root():
    """
    获取项目根目录路径
    
    Returns:
        Path: 项目根目录的Path对象
    """
    # 基于当前脚本位置解析项目根目录
    script_dir = Path(__file__).parent.absolute()
    return script_dir

def check_dependencies():
    """
    检查必要的Python依赖
    
    Returns:
        bool: 依赖检查是否通过
    """
    try:
        import flask
        import flask_socketio
        print("✅ Flask依赖检查通过")
        return True
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install -r requirements.txt")
        return False

def start_flask_app(port=8081):
    """
    启动Flask Web应用
    
    Args:
        port (int): 应用监听的端口号
        
    Returns:
        subprocess.Popen: Flask应用进程对象，如果启动失败则返回None
    """
    project_root = get_project_root()
    app_path = project_root / "Web_app" / "app.py"
    
    if not app_path.exists():
        print(f"❌ 找不到应用文件: {app_path}")
        return None
    
    print(f"🚀 启动Web应用...")
    print(f"📁 项目路径: {project_root}")
    print(f"🔧 应用文件: {app_path}")
    
    # 设置Python路径以确保模块导入正确
    env = os.environ.copy()
    env['PYTHONPATH'] = str(project_root) + os.pathsep + env.get('PYTHONPATH', '')
    
    # 启动Flask应用进程
    try:
        # 使用subprocess启动应用，以便同时控制进程和打开浏览器
        cmd = [sys.executable, str(app_path), "--port", str(port)]
        process = subprocess.Popen(
            cmd,
            cwd=str(project_root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        # 等待应用启动完成
        print(f"⏳ 等待应用启动在端口 {port}...")
        time.sleep(3)
        
        return process
    except Exception as e:
        print(f"❌ 启动应用失败: {e}")
        return None

def open_browser(port=8081):
    """
    自动打开浏览器访问应用
    
    Args:
        port (int): 应用监听的端口号
    """
    url = f"http://localhost:{port}"
    print(f"🌐 打开浏览器: {url}")
    
    try:
        # 尝试使用系统默认浏览器打开
        webbrowser.open(url)
        print("✅ 浏览器已打开")
    except Exception as e:
        print(f"⚠️  无法自动打开浏览器: {e}")
        print(f"请手动访问: {url}")

def check_port_available(port=8081):
    """
    检查端口是否可用（未被占用）
    
    Args:
        port (int): 要检查的端口号
        
    Returns:
        bool: 端口是否可用（True表示可用）
    """
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        return result != 0  # 连接失败说明端口可用
    except:
        return True

def main():
    """
    主函数 - 启动脚本的入口点
    
    执行流程：
    1. 检查依赖
    2. 检查端口占用
    3. 启动Flask应用
    4. 打开浏览器
    5. 实时显示应用日志
    6. 处理用户中断
    """
    print("=" * 60)
    print("智能数据分析平台")
    print("=" * 60)
    
    # 检查Python依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 设置默认端口
    port = 8081
    
    # 检查端口是否被占用
    if not check_port_available(port):
        print(f"⚠️  端口 {port} 已被占用，尝试其他端口...")
        # 尝试其他常用端口
        for alt_port in [8082, 8083, 8080, 8888]:
            if check_port_available(alt_port):
                port = alt_port
                print(f"✅ 使用端口: {port}")
                break
        else:
            print("❌ 找不到可用端口")
            sys.exit(1)
    
    # 启动Flask应用
    process = start_flask_app(port)
    if not process:
        sys.exit(1)
    
    # 打开浏览器访问应用
    open_browser(port)
    
    print("\n" + "=" * 60)
    print("应用已启动！")
    print(f"访问地址: http://localhost:{port}")
    print("按 Ctrl+C 停止应用")
    print("=" * 60)
    
    try:
        # 实时输出应用日志
        for line in iter(process.stdout.readline, ''):
            if line:
                print(f"[APP] {line}", end='')
    except KeyboardInterrupt:
        print("\n\n🛑 正在停止应用...")
        process.terminate()
        process.wait()
        print("✅ 应用已停止")
    except Exception as e:
        print(f"\n❌ 应用异常: {e}")
        process.terminate()
        sys.exit(1)

if __name__ == "__main__":
    main()
