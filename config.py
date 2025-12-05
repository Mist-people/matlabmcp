import os
import sys
import platform
from typing import Optional
from pathlib import Path
from dotenv import load_dotenv


class Config:
    """
    全局配置类 - 支持跨平台路径识别和自动检测
    
    该类负责管理应用程序的所有配置设置，包括：
    - MATLAB路径自动检测
    - 项目目录结构管理
    - 环境变量加载
    """
    
    # 加载环境变量文件
    load_dotenv()
    
    def __init__(self):
        """初始化配置实例，加载所有配置项"""
        # 大语言模型API配置
        self.llm_api_key = os.getenv("LLM_API_KEY", "")
        self.llm_base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.llm_model = os.getenv("LLM_MODEL", "gpt-4")

        # MCP服务器配置
        self.mcp_server_script = "MATLAB/server.py"

        # 工作目录 - 自动识别项目根目录
        self.work_dir = self._get_work_dir()
        
        # MATLAB路径 - 自动检测系统安装
        self.matlab_path = self._detect_matlab_path()

        # 项目目录配置
        self.project_root = self._get_project_root()
        self.uploads_dir = os.path.join(self.project_root, "uploads")           # 文件上传目录
        self.templates_dir = os.path.join(self.project_root, "templates")       # HTML模板目录
        self.mcp_base_dir = os.path.join(self.project_root, "matlab-mcp-folder") # MCP基础目录
        self.mcp_dofile_dir = os.path.join(self.mcp_base_dir, "matlab-mcp-mfile") # MATLAB脚本目录
        self.mcp_log_dir = os.path.join(self.mcp_base_dir, "matlab-mcp-log")     # 日志目录
        self.mcp_result_dir = os.path.join(self.mcp_base_dir, "matlab-mcp-result") # 结果目录
        self.mcp_tmp_dir = os.path.join(self.mcp_base_dir, "matlab-mcp-tmp")     # 临时文件目录
        self.mcp_image_dir = os.path.join(self.mcp_base_dir, "matlab-mcp-images") # 图片目录

        # 最大迭代次数（用于AI代理循环）
        self.max_iterations = int(os.getenv("MAX_ITERATIONS", "10"))
        
        # 创建必要的目录结构
        self._create_directories()

    def _get_project_root(self) -> str:
        """
        获取项目根目录的绝对路径
        
        Returns:
            str: 项目根目录的绝对路径
        """
        # 基于当前文件位置解析项目根目录
        current_file = Path(__file__).resolve()
        return str(current_file.parent)

    def _get_work_dir(self) -> str:
        """
        获取工作目录，支持环境变量和自动检测
        
        Returns:
            str: 工作目录路径
        """
        work_dir = os.getenv("WORK_DIR", ".")
        if work_dir == ".":
            # 默认使用项目根目录作为工作目录
            return self._get_project_root()
        return work_dir

    def _detect_matlab_path(self) -> str:
        """
        自动检测MATLAB安装路径
        
        检测逻辑：
        1. 首先检查MATLAB_PATH环境变量
        2. 如果未设置或设置为"auto"，则自动检测各平台常见安装路径
        3. 返回第一个有效的MATLAB可执行文件路径
        
        Returns:
            str: MATLAB可执行文件路径，如果未找到则返回空字符串
        """
        # 首先检查环境变量
        matlab_env_path = os.getenv("MATLAB_PATH")
        if matlab_env_path and matlab_env_path != "auto":
            if self._is_valid_matlab_path(matlab_env_path):
                return matlab_env_path
        
        # 根据操作系统自动检测常见安装路径
        system = platform.system().lower()
        
        if system == "windows":
            # Windows平台常见安装路径
            possible_paths = [
                r"C:\Program Files\MATLAB\R2024b\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2024a\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2023b\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2023a\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2022b\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2022a\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2021b\bin\matlab.exe",
            ]
            
        elif system == "darwin":  # macOS
            possible_paths = [
                "/Applications/MATLAB_R2024b.app/bin/matlab",
                "/Applications/MATLAB_R2024a.app/bin/matlab",
                "/Applications/MATLAB_R2023b.app/bin/matlab",
                "/Applications/MATLAB_R2023a.app/bin/matlab",
                "/Applications/MATLAB_R2022b.app/bin/matlab",
                "/Applications/MATLAB_R2022a.app/bin/matlab",
                "/Applications/MATLAB_R2021b.app/bin/matlab",
                "/usr/local/MATLAB/*/bin/matlab",
            ]
            
        else:  # Linux
            possible_paths = [
                "/usr/local/MATLAB/*/bin/matlab",
                "/opt/MATLAB/*/bin/matlab",
                "/usr/local/bin/matlab",
            ]
        
        # 遍历所有可能的路径，检查第一个有效的
        for path in possible_paths:
            if '*' in path:
                import glob
                matches = glob.glob(path)
                if matches and self._is_valid_matlab_path(matches[0]):
                    print(f"✅ 自动检测到MATLAB路径: {matches[0]}")
                    return matches[0]
            elif self._is_valid_matlab_path(path):
                print(f"✅ 自动检测到MATLAB路径: {path}")
                return path
        
        # 如果未找到有效路径，返回空字符串
        print("⚠️  未检测到MATLAB安装路径，请手动设置MATLAB_PATH环境变量")
        return ""

    def _is_valid_matlab_path(self, path: str) -> bool:
        """
        检查MATLAB路径是否有效
        
        Args:
            path (str): 待检查的路径
            
        Returns:
            bool: 路径是否有效
        """
        if not path:
            return False
        
        # 检查是否为普通文件
        if os.path.isfile(path):
            return True
        
        # 对于macOS的.app应用程序包，检查目录结构
        if platform.system().lower() == "darwin" and ".app" in path:
            return os.path.isdir(path)
        
        return False

    def _create_directories(self):
        """
        创建项目运行所需的目录结构
        
        确保以下目录存在：
        - 文件上传目录
        - 模板目录
        - MCP相关目录（脚本、日志、结果、临时文件、图片）
        """
        directories = [
            self.uploads_dir,
            self.templates_dir,
            self.mcp_dofile_dir,
            self.mcp_log_dir,
            self.mcp_result_dir,
            self.mcp_tmp_dir,
            self.mcp_image_dir,
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            
    def get_session_mcp_dir(self, session_id: str) -> str:
        """
        获取会话特定的MCP目录
        
        为每个用户会话创建独立的目录结构，避免文件冲突
        
        Args:
            session_id (str): 会话ID
            
        Returns:
            str: 会话目录路径
        """
        session_dir = os.path.join(self.mcp_base_dir, session_id)
        sub_dirs = [
            os.path.join(session_dir, "matlab-mcp-mfile"),   # 会话专用MATLAB脚本目录
            os.path.join(session_dir, "matlab-mcp-log"),     # 会话专用日志目录
            os.path.join(session_dir, "matlab-mcp-result"),  # 会话专用结果目录
            os.path.join(session_dir, "matlab-mcp-tmp"),     # 会话专用临时目录
            os.path.join(session_dir, "matlab-mcp-images"),  # 会话专用图片目录
        ]
        
        for sub_dir in sub_dirs:
            os.makedirs(sub_dir, exist_ok=True)
            
        return session_dir


# 全局配置实例
config = Config()
