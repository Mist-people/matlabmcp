import os
import uuid
import time
import re
from flask import Blueprint, request, jsonify
from config import config
from .. import get_session_service
from Agents.external_data_analysis_agent import ExternalDataAnalysisAgent

upload_routes = Blueprint('upload', __name__)

# 使用全局服务实例
session_service = get_session_service()

@upload_routes.route('/upload', methods=['POST'])
def upload_file():
    """处理文件上传"""
    if 'file' not in request.files:
        return jsonify({'error': '没有选择文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    # 创建基于文件名的会话ID（避免中文路径问题）
    # 使用文件名和时间戳创建会话ID
    safe_filename = re.sub(r'[^\w\-_.]', '_', file.filename)
    timestamp = int(time.time() * 1000)
    session_id = f"{safe_filename}_{timestamp}"
    
    # 保存上传的文件 - 使用配置中的上传目录
    upload_dir = os.path.join(config.uploads_dir, session_id)
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, file.filename)
    file.save(file_path)
    
    # 初始化会话
    session_service.create_session(session_id, {
        'file_path': file_path,
        'filename': file.filename,
        'status': 'ready',
        'agent': None,
        'output_redirector': None,
        'start_time': None,
        'end_time': None,
        'total_time': None,
        'current_step': 0,
        'total_steps': 0
    })
    
    # 立即加载数据预览
    try:
        print(f"📊 开始生成数据预览: {file_path}")
        agent = ExternalDataAnalysisAgent()
        
        # 创建会话目录用于数据预览 - 使用已导入的config
        session_mcp_dir = config.get_session_mcp_dir(session_id)
        
        data_preview = agent.get_data_preview(file_path, session_mcp_dir)
        print(f"✅ 数据预览生成成功: {len(data_preview.get('columns', []))} 个变量")
        
        return jsonify({
            'session_id': session_id,
            'filename': file.filename,
            'message': '文件上传成功',
            'data_preview': data_preview
        })
    except Exception as e:
        # 如果预览失败，返回错误信息
        print(f"❌ 数据预览生成失败: {str(e)}")
        return jsonify({
            'session_id': session_id,
            'filename': file.filename,
            'message': '文件上传成功，但数据预览加载失败',
            'data_preview': {'error': str(e)}
        })
