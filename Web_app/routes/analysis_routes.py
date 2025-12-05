import threading
import datetime
from flask import Blueprint, request, jsonify
from .. import get_session_service, get_analysis_service, socketio

analysis_routes = Blueprint('analysis', __name__)

# 使用全局服务实例
session_service = get_session_service()
analysis_service = get_analysis_service()

@analysis_routes.route('/analyze', methods=['POST'])
def analyze_data():
    """分析数据"""
    data = request.json
    session_id = data.get('session_id')
    user_query = data.get('query', '请对数据集进行描述性统计分析')
    step_mode = data.get('step_mode', False)
    auto_mode = data.get('auto_mode', False)
    
    if not session_service.session_exists(session_id):
        return jsonify({'error': '会话不存在'}), 404
    
    # 重置会话状态
    session_service.reset_session(session_id)
    
    # 记录开始时间
    session_service.update_session(session_id, {
        'start_time': datetime.datetime.now()
    })
    
    # 发送开始时间到前端
    session = session_service.get_session(session_id)
    socketio.emit('analysis_started', {
        'session_id': session_id,
        'start_time': session['start_time'].strftime("%Y-%m-%d %H:%M:%S")
    }, room=session_id)
    
    # 在后台线程中运行分析
    def run_analysis():
        analysis_service.run_analysis(session_id, user_query, step_mode, auto_mode)
    
    # 启动分析线程
    thread = threading.Thread(target=run_analysis)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': '分析已开始'})

@analysis_routes.route('/reanalyze', methods=['POST'])
def reanalyze_data():
    """重新分析数据"""
    data = request.json
    session_id = data.get('session_id')
    user_query = data.get('query', '请对数据集进行描述性统计分析')
    step_mode = data.get('step_mode', False)
    auto_mode = data.get('auto_mode', False)
    
    if not session_service.session_exists(session_id):
        return jsonify({'error': '会话不存在'}), 404
    
    # 重置会话状态
    session_service.reset_session(session_id)
    
    # 记录开始时间
    session_service.update_session(session_id, {
        'start_time': datetime.datetime.now()
    })
    
    # 发送开始时间到前端
    session = session_service.get_session(session_id)
    socketio.emit('analysis_started', {
        'session_id': session_id,
        'start_time': session['start_time'].strftime("%Y-%m-%d %H:%M:%S")
    }, room=session_id)
    
    # 在后台线程中运行分析
    def run_analysis():
        analysis_service.run_analysis(session_id, user_query, step_mode, auto_mode)
    
    # 启动分析线程
    thread = threading.Thread(target=run_analysis)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': '分析已开始'})

@analysis_routes.route('/continue_analysis', methods=['POST'])
def continue_analysis():
    """继续执行下一步分析"""
    data = request.json
    session_id = data.get('session_id')
    
    if not session_service.session_exists(session_id):
        return jsonify({'error': '会话不存在'}), 404
    
    session = session_service.get_session(session_id)
    if 'agent' not in session or session['agent'] is None:
        return jsonify({'error': '没有正在进行的分析'}), 400
    
    # 在后台线程中继续分析
    def run_continue_analysis():
        analysis_service.continue_analysis(session_id)
    
    thread = threading.Thread(target=run_continue_analysis)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': '继续执行下一步'})

@analysis_routes.route('/reanalyze_current_step', methods=['POST'])
def reanalyze_current_step():
    """重新分析当前步骤"""
    data = request.json
    session_id = data.get('session_id')
    
    if not session_service.session_exists(session_id):
        return jsonify({'error': '会话不存在'}), 404
    
    session = session_service.get_session(session_id)
    if 'agent' not in session or session['agent'] is None:
        return jsonify({'error': '没有正在进行的分析'}), 400
    
    # 在后台线程中重新分析当前步骤
    def run_reanalyze_current_step():
        analysis_service.reanalyze_current_step(session_id)
    
    thread = threading.Thread(target=run_reanalyze_current_step)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': '重新分析当前步骤'})
