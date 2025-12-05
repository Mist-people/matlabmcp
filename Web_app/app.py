import os
import sys

def create_app():
    """
    创建并配置Flask应用实例
    
    该函数负责：
    1. 设置Python路径以正确导入项目模块
    2. 加载配置信息
    3. 初始化Flask应用和SocketIO实例
    4. 配置模板目录
    
    Returns:
        tuple: (Flask应用实例, SocketIO实例)
    """
    # 将项目根目录添加到Python路径，确保模块导入正确
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    
    # 导入配置模块
    from config import config
    
    # 导入Web应用主模块
    from Web_app import app, socketio
    
    # 设置模板路径为配置中的模板目录
    app.template_folder = config.templates_dir
    
    # 目录已在config中自动创建，此处无需重复创建
    
    return app, socketio

def run_app(port=8081):
    """
    启动Flask Web应用
    
    Args:
        port (int): 应用监听的端口号，默认为8081
    """
    app, socketio = create_app()
    print(f"🚀 启动数据分析Web应用...")
    print(f"📱 访问地址: http://localhost:{port}")
    
    # 使用Flask 3.x兼容的启动方式
    if __name__ == '__main__':
        socketio.run(app, host='0.0.0.0', port=port, debug=False, allow_unsafe_werkzeug=True)
    else:
        # 当从其他模块导入时，返回app和socketio实例
        return app, socketio

if __name__ == '__main__':
    """
    应用主入口点
    
    支持命令行参数：
    --port <端口号>: 指定应用监听的端口
    """
    # 默认端口
    port = 8081
    
    # 解析命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == '--port':
        port = int(sys.argv[2])
    
    # 启动应用
    run_app(port)
