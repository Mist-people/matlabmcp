"""
会话管理模块
负责管理分析会话和目录结构
"""

import os
import datetime
from typing import Optional


class SessionManager:
    """会话管理器类"""
    
    def __init__(self):
        self.current_session_dir = None
    
    def create_session_directory(self, file_path: str) -> str:
        """为每个数据文件创建独立的会话目录"""
        # 获取文件名（不含扩展名）
        file_name = os.path.splitext(os.path.basename(file_path))[0]
        # 获取当前时间
        current_time = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        # 创建会话目录名
        session_dir_name = f"{file_name}_{current_time}"
        # 完整路径
        self.current_session_dir = os.path.join("matlab-mcp-folder", session_dir_name)
        
        # 创建目录结构
        subdirs = ["matlab-mcp-mfile", "matlab-mcp-log", "matlab-mcp-result", "matlab-mcp-tmp", "matlab-mcp-images"]
        for subdir in subdirs:
            os.makedirs(os.path.join(self.current_session_dir, subdir), exist_ok=True)
        
        print(f"📁 创建会话目录: {self.current_session_dir}")
        return self.current_session_dir

    def get_current_session_dir(self) -> Optional[str]:
        """获取当前会话目录"""
        return self.current_session_dir

    def set_current_session_dir(self, session_dir: str):
        """设置当前会话目录"""
        self.current_session_dir = session_dir
