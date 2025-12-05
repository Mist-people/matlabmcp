from flask import Blueprint, request, jsonify, send_file
import os
from .. import get_session_service, get_report_service

report_routes = Blueprint('report', __name__)

# 使用全局服务实例
session_service = get_session_service()
report_service = get_report_service()

@report_routes.route('/reports/<path:file_path>', methods=['GET'])
def serve_report_file(file_path):
    """提供报告文件访问"""
    try:
        # 构建完整的文件路径
        full_path = os.path.join(file_path)
        
        # 安全检查：确保路径在允许的目录内
        if not os.path.exists(full_path):
            return jsonify({'error': '文件不存在'}), 404
        
        # 发送文件
        return send_file(full_path)
        
    except Exception as e:
        return jsonify({'error': f'文件访问失败: {str(e)}'}), 500

@report_routes.route('/session/<session_id>/report', methods=['GET'])
def get_session_report(session_id):
    """获取会话报告"""
    if not session_service.session_exists(session_id):
        return jsonify({'error': '会话不存在'}), 404
    
    session = session_service.get_session(session_id)
    
    # 返回会话的基本信息和报告状态
    return jsonify({
        'session_id': session_id,
        'filename': session.get('filename'),
        'status': session.get('status'),
        'start_time': session.get('start_time'),
        'end_time': session.get('end_time'),
        'total_time': session.get('total_time'),
        'current_step': session.get('current_step'),
        'total_steps': session.get('total_steps')
    })

@report_routes.route('/session/<session_id>/download', methods=['GET'])
def download_session_data(session_id):
    """下载会话数据"""
    if not session_service.session_exists(session_id):
        return jsonify({'error': '会话不存在'}), 404
    
    session = session_service.get_session(session_id)
    file_path = session.get('file_path')
    
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': '数据文件不存在'}), 404
    
    # 发送文件下载
    return send_file(file_path, as_attachment=True, download_name=session.get('filename'))
