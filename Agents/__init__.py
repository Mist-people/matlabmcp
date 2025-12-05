"""
智能代理系统包

该包包含平台的核心智能代理模块，用于实现：
- 数据分析流程自动化
- 大语言模型交互
- 工具执行与调度
- 会话管理与报告生成

模块说明：
- BaseAgent: 所有代理的基类，定义通用接口
- ExternalDataAnalysisAgent: 外部数据分析代理，负责协调分析流程
- DataLoader: 数据加载器，支持多种数据格式
- LLMClient: 大语言模型客户端，封装API调用
- ToolExecutor: 工具执行器，负责运行命令
- SessionManager: 会话管理器，维护用户会话状态
- ReportGenerator: 报告生成器，创建分析报告
"""

from .base_agent import BaseAgent
from .external_data_analysis_agent import ExternalDataAnalysisAgent
from .data_loader import DataLoader
from .llm_client import LLMClient
from .tool_executor import ToolExecutor
from .session_manager import SessionManager
from .report_generator import ReportGenerator

__all__ = [
    'BaseAgent',
    'ExternalDataAnalysisAgent', 
    'DataLoader',
    'LLMClient',
    'ToolExecutor',
    'SessionManager',
    'ReportGenerator'
]
