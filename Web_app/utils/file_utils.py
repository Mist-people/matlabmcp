import os
import uuid

def ensure_directory(path):
    """确保目录存在"""
    os.makedirs(path, exist_ok=True)
    return path

def save_uploaded_file(file, session_id):
    """保存上传的文件"""
    upload_dir = ensure_directory(os.path.join('uploads', session_id))
    file_path = os.path.join(upload_dir, file.filename)
    file.save(file_path)
    return file_path

def get_latest_report_file(report_dir):
    """获取最新的报告文件"""
    if not os.path.exists(report_dir):
        return None, None
    
    report_files = [f for f in os.listdir(report_dir) if f.endswith('.md')]
    if not report_files:
        return None, None
    
    report_files.sort(reverse=True)
    latest_report = report_files[0]
    report_path = os.path.join(report_dir, latest_report)
    
    return report_path, latest_report

def generate_session_id():
    """生成会话ID"""
    return str(uuid.uuid4())