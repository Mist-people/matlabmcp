from flask import Blueprint, render_template, send_from_directory
import os

# 创建主路由蓝图
main_routes = Blueprint('main', __name__)

@main_routes.route('/')
def index():
    """
    应用主页面路由
    
    Returns:
        Response: 渲染后的index.html模板
    """
    return render_template('index.html')

@main_routes.route('/static/img/<path:filename>')
def serve_img(filename):
    """
    提供静态图片文件服务
    
    Args:
        filename (str): 图片文件名
        
    Returns:
        Response: 图片文件或404错误
    """
    # 计算项目根目录路径
    current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    img_dir = os.path.join(current_dir, 'img')
    
    # 确保图片目录存在
    if not os.path.exists(img_dir):
        return "Image directory not found", 404
    
    # 发送图片文件
    return send_from_directory(img_dir, filename)
