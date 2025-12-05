"""
MATLAB Model Context Protocol (MCP) 模块

该模块包含MATLAB MCP服务的服务器端和客户端实现，用于：
- 与MATLAB数学软件进行进程间通信
- 执行MATLAB命令和脚本
- 管理MATLAB会话和资源
- 提供标准化的MCP接口

主要组件：
- server.py: MCP服务器实现
- agent.py: MCP代理客户端
"""

from .server import mcp
from .agent import MatlabMCPAgent

__all__ = ['mcp', 'MatlabMCPAgent']
__version__ = '0.1.0'
