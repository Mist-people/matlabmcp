"""
工具执行模块
负责执行MCP工具调用
"""

from MATLAB.agent import MatlabMCPAgent
from typing import Dict, Any
from config import config


class ToolExecutor:
    """工具执行器类"""
    
    def __init__(self):
        self.mcp_agent = None
        self.current_dofile_path = None
    
    def initialize_mcp(self, session_dir: str = None) -> bool:
        """初始化 MCP 连接"""
        try:
            self.mcp_agent = MatlabMCPAgent(config.mcp_server_script, session_dir)
            self.mcp_agent.start_server()
            print("✅ MCP 服务初始化成功")
            return True
        except Exception as e:
            print(f"❌ MCP 服务初始化失败: {e}")
            return False

    def execute_tool(self, tool_name: str, parameters: Dict) -> str:
        """执行 MCP 工具"""
        try:
            response = self.mcp_agent.send_request(tool_name, parameters)

            # 解析响应格式
            if 'result' in response:
                result_content = response['result'].get('content', [{}])
                if result_content and 'text' in result_content[0]:
                    return result_content[0]['text']
                else:
                    return str(response['result'])
            elif 'error' in response:
                return f"工具执行错误: {response['error']}"
            else:
                return str(response)

        except Exception as e:
            return f"工具调用异常: {str(e)}"

    def stop_server(self):
        """停止MCP服务器"""
        if self.mcp_agent:
            self.mcp_agent.stop_server()
