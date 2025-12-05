from flask import Flask
from flask_socketio import SocketIO

# 创建Flask应用
app = Flask(__name__)
app.config['SECRET_KEY'] = 'matlab-agent-secret-key'

# 创建SocketIO实例 - 使用Flask 3.x兼容的方式
socketio = SocketIO()
socketio.init_app(app, cors_allowed_origins="*")

# 全局会话存储
sessions = {}

# 延迟导入服务以避免循环导入
def _init_services():
    """延迟初始化服务"""
    from .services.session_service import SessionService
    from .services.analysis_service import AnalysisService
    from .services.report_service import ReportService
    
    global session_service, analysis_service, report_service
    session_service = SessionService()
    analysis_service = AnalysisService(session_service, socketio)
    report_service = ReportService()

def get_session_service():
    """获取会话服务实例"""
    if 'session_service' not in globals():
        _init_services()
    return session_service

def get_analysis_service():
    """获取分析服务实例"""
    if 'analysis_service' not in globals():
        _init_services()
    return analysis_service

def get_report_service():
    """获取报告服务实例"""
    if 'report_service' not in globals():
        _init_services()
    return report_service

# 导入并注册路由
from .routes import register_routes
register_routes(app)

# 导入并注册Socket事件
from .websocket import register_socket_events
register_socket_events(socketio)
