from .main_routes import main_routes
from .upload_routes import upload_routes
from .analysis_routes import analysis_routes
from .report_routes import report_routes

# 注册所有蓝图
def register_routes(app):
    app.register_blueprint(main_routes)
    app.register_blueprint(upload_routes)
    app.register_blueprint(analysis_routes)
    app.register_blueprint(report_routes)