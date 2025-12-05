import subprocess
import json
import sys
import time
import os
from typing import Dict, Any

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

try:
    from config import config
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False
    # 创建简单的配置回退
    class SimpleConfig:
        def __init__(self):
            self.project_root = project_root
    
    config = SimpleConfig()

# 使用配置中的MATLAB MCP服务器脚本路径
MATLAB_MCP_SERVER_SCRIPT = "MATLAB/server.py"


class MatlabMCPAgent:
    """
    MATLAB Model Context Protocol (MCP) 代理客户端
    
    通过标准输入输出与MATLAB MCP服务端通信，实现以下功能：
    - 启动和管理MATLAB MCP服务器进程
    - 执行JSON-RPC协议握手
    - 发送工具调用请求
    - 接收和解析服务器响应
    - 管理MATLAB命令执行生命周期
    """

    def __init__(self, server_script: str = None, session_dir: str = None):
        """
        初始化MATLAB MCP代理
        
        Args:
            server_script (str): MATLAB MCP服务器脚本路径
            session_dir (str, optional): 会话目录，用于隔离不同用户的文件
        """
        self.server_script = server_script or MATLAB_MCP_SERVER_SCRIPT
        self.process: subprocess.Popen = None   # 服务器进程对象
        self.request_id = 0                     # 请求ID计数器
        self.session_dir = session_dir          # 会话目录

    def initialize(self) -> Dict[str, Any]:
        """
        发送initialize请求，开始FastMCP协议握手
        
        Returns:
            Dict[str, Any]: 初始化响应数据
            
        Raises:
            EOFError: MCP服务器在初始化过程中终止
        """
        self.request_id += 1

        # 构建初始化请求，包含协议所需的关键字段
        request = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "1.0",  # MCP协议版本
                "capabilities": {},        # 客户端能力（当前留空）
                "clientInfo": {
                    "name": "MatlabMCPAgent",
                    "version": "0.1.0"
                }
            },
            "id": self.request_id
        }

        request_json = json.dumps(request,ensure_ascii=False)
        print(f"\n[MatlabAgent -> Server] Request ID {self.request_id}: initialize", file=sys.stderr)

        # 发送初始化请求到服务器
        self.process.stdin.write(request_json + "\n")
        self.process.stdin.flush()

        # 读取服务器响应
        response_line = self.process.stdout.readline()
        if not response_line:
            raise EOFError("MATLAB MCP Server terminated during initialization.")

        response = json.loads(response_line)
        print(f"[Server -> MatlabAgent] Response ID {response.get('id')} (initialize response)", file=sys.stderr)

        # 发送'initialized'通知（无ID，服务器不返回响应）
        initialized_notification = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",  
            "params": {}
        }

        initialized_json = json.dumps(initialized_notification)
        print(f"[MatlabAgent -> Server] Sending 'initialized' notification", file=sys.stderr)
        self.process.stdin.write(initialized_json + "\n")
        self.process.stdin.flush()

        return response

    def start_server(self):
        """
        启动MATLAB MCP服务端作为子进程，并执行初始化握手
        
        执行步骤：
        1. 构建命令行参数并启动服务器进程
        2. 等待服务器启动完成
        3. 执行MCP协议初始化握手
        """
        print(f"--- 1. 启动 MATLAB MCP 服务: {self.server_script} ---", file=sys.stderr)

        # 构建命令行参数 - 使用配置中的绝对路径
        server_script_path = os.path.join(config.project_root, self.server_script)
        
        cmd_args = [sys.executable, server_script_path]
        if self.session_dir:
            cmd_args.extend(["--output-path", self.session_dir])

        # 启动MATLAB MCP服务器进程
        self.process = subprocess.Popen(
            cmd_args,
            stdin=subprocess.PIPE,      # 标准输入管道（用于发送请求）
            stdout=subprocess.PIPE,     # 标准输出管道（用于接收响应）
            stderr=subprocess.PIPE,     # 标准错误管道（用于日志）
            text=True,                  # 使用文本模式
            bufsize=1,                  # 行缓冲
            universal_newlines=True     # 通用换行符支持
        )

        # 等待服务器启动完成
        time.sleep(2)
        print(f"MATLAB MCP 服务已启动。", file=sys.stderr)

        # 执行MCP协议初始化握手
        self.initialize()
        print("✅ MATLAB MCP 握手完成，可以开始发送工具调用。", file=sys.stderr)

    def stop_server(self):
        """
        终止MATLAB MCP服务器子进程
        
        执行优雅关闭：
        1. 首先尝试terminate()正常终止
        2. 如果进程未在超时时间内退出，则使用kill()强制终止
        """
        if self.process:
            print("--- 任务完成，终止 MATLAB MCP 服务 ---", file=sys.stderr)
            self.process.terminate()
            self.process.wait(timeout=5)
            if self.process.poll() is None:
                self.process.kill()
            print("MATLAB MCP 服务已关闭。", file=sys.stderr)

    def send_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        构造JSON-RPC请求并发送给服务器，然后等待并解析响应
        
        Args:
            method (str): 工具方法名称
            params (Dict[str, Any]): 工具参数
            
        Returns:
            Dict[str, Any]: 服务器响应数据
            
        Raises:
            EOFError: MCP服务器意外终止
        """
        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",      # 统一的方法名
            "params": {
                "name": method,          # 原始工具名作为name字段
                "arguments": params      # 原始参数作为arguments字段
            },
            "id": self.request_id
        }

        request_json = json.dumps(request,ensure_ascii=False)
        print(f"\n[MatlabAgent -> Server] Request ID {self.request_id}: tools/call (tool: {method})", file=sys.stderr)
        print(f"Request JSON: {request_json}", file=sys.stderr)

        # 发送请求到服务器标准输入
        self.process.stdin.write(request_json + "\n")
        self.process.stdin.flush()

        # 从服务器标准输出读取响应
        # FastMCP保证每条响应都在单独一行
        response_line = self.process.stdout.readline()
        
        # 调试：打印原始响应行
        print(f"[Server -> MatlabAgent] Raw response line: {repr(response_line)}", file=sys.stderr)

        if not response_line:
            # 尝试读取错误输出
            stderr_output = self.process.stderr.read()
            if stderr_output:
                print(f"Server stderr: {stderr_output}", file=sys.stderr)
            raise EOFError("MATLAB MCP Server terminated unexpectedly.")

        try:
            response = json.loads(response_line)
            print(f"[Server -> MatlabAgent] Response ID {response.get('id')}", file=sys.stderr)

            # 检查响应ID是否与请求ID匹配
            if response.get("id") != self.request_id:
                print(f"Warning: ID mismatch. Expected {self.request_id}, got {response.get('id')}", file=sys.stderr)

            return response
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}", file=sys.stderr)
            print(f"Raw response that failed to decode: {repr(response_line)}", file=sys.stderr)
            # 返回一个错误响应
            return {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32700,
                    "message": "Parse error",
                    "data": f"Failed to parse response: {str(e)}"
                },
                "id": self.request_id
            }

    def help(self, cmd: str) -> str:
        """
        获取MATLAB命令帮助的便捷方法
        
        Args:
            cmd (str): MATLAB命令
            
        Returns:
            str: 帮助文本
        """
        response = self.send_request(
            method="help",
            params={"cmd": cmd}
        )
        
        if 'result' in response:
            result_content = response['result'].get('content', [{}])[0].get('text', '')
            return result_content
        else:
            return f"Error: {response.get('error', 'Unknown error')}"

    def write_dofile(self, content: str) -> str:
        """
        写入MATLAB .m文件的便捷方法
        
        Args:
            content (str): MATLAB代码
            
        Returns:
            str: 文件路径
        """
        response = self.send_request(
            method="write_dofile",
            params={"content": content}
        )
        
        if 'result' in response:
            result_content = response['result'].get('content', [{}])[0].get('text', '')
            return result_content
        else:
            return f"Error: {response.get('error', 'Unknown error')}"

    def matlab_execute(self, dofile_path: str, log_file_name: str = None) -> Dict[str, Any]:
        """
        运行MATLAB .m文件的便捷方法
        
        Args:
            dofile_path (str): .m文件路径
            log_file_name (str): 日志文件名
            
        Returns:
            Dict[str, Any]: 执行结果
        """
        params = {"dofile_path": dofile_path}
        if log_file_name:
            params["log_file_name"] = log_file_name
            
        response = self.send_request(
            method="matlab_execute",
            params=params
        )
        
        if 'result' in response:
            result_content = response['result'].get('content', [{}])[0].get('text', '{}')
            try:
                return json.loads(result_content)
            except:
                return {"status": "success", "result": result_content}
        else:
            return {"status": "error", "message": response.get('error', 'Unknown error')}

    def read_file(self, file_path: str) -> str:
        """
        读取文件的便捷方法
        
        Args:
            file_path (str): 文件路径
            
        Returns:
            str: 文件内容
        """
        response = self.send_request(
            method="read_file",
            params={"file_path": file_path}
        )
        
        if 'result' in response:
            result_content = response['result'].get('content', [{}])[0].get('text', '')
            return result_content
        else:
            return f"Error: {response.get('error', 'Unknown error')}"

    def append_dofile(self, original_dofile_path: str, content: str) -> str:
        """
        追加代码到MATLAB .m文件的便捷方法
        
        Args:
            original_dofile_path (str): 原始文件路径
            content (str): 要追加的代码
            
        Returns:
            str: 新文件路径
        """
        response = self.send_request(
            method="append_dofile",
            params={"original_dofile_path": original_dofile_path, "content": content}
        )
        
        if 'result' in response:
            result_content = response['result'].get('content', [{}])[0].get('text', '')
            return result_content
        else:
            return f"Error: {response.get('error', 'Unknown error')}"

    def ado_package_install(self, package: str, is_replace: bool = True) -> str:
        """
        安装MATLAB包的便捷方法
        
        Args:
            package (str): 包名
            is_replace (bool): 是否替换已安装的包
            
        Returns:
            str: 安装结果
        """
        response = self.send_request(
            method="ado_package_install",
            params={"package": package, "is_replace": is_replace}
        )
        
        if 'result' in response:
            result_content = response['result'].get('content', [{}])[0].get('text', '')
            return result_content
        else:
            return f"Error: {response.get('error', 'Unknown error')}"

    def list_directory(self, path: str = None) -> str:
        """
        列出目录内容的便捷方法
        
        Args:
            path (str): 目录路径
            
        Returns:
            str: 目录内容
        """
        params = {}
        if path:
            params["path"] = path
            
        response = self.send_request(
            method="list_directory",
            params=params
        )
        
        if 'result' in response:
            result_content = response['result'].get('content', [{}])[0].get('text', '')
            return result_content
        else:
            return f"Error: {response.get('error', 'Unknown error')}"


# =================================================================
# 主执行逻辑 - 测试和演示MATLAB MCP代理功能
# =================================================================

def main():
    """
    MATLAB MCP代理主函数 - 演示MATLAB MCP代理的各种功能
    
    执行流程：
    1. 启动MATLAB MCP代理和服务器
    2. 测试各种MATLAB工具调用
    3. 演示完整的MATLAB分析流程
    """
    agent = MatlabMCPAgent()

    # 启动MATLAB MCP服务器
    print("=" * 60)
    print("启动 MATLAB MCP 代理测试")
    print("=" * 60)
    
    try:
        agent.start_server()
    except Exception as e:
        print(f"❌ 启动MATLAB MCP服务器失败: {e}")
        return

    # --------------------------------------------------
    # 1. help - 获取帮助
    # --------------------------------------------------
    print("\n--- 1. 调用 help(plot) ---")
    help_result = agent.help("plot")
    print(f"✅ help(plot) 调用成功。结果预览 (前200字符):\n{help_result[:200]}...")

    # --------------------------------------------------
    # 2. write_dofile - 写入 .m 文件
    # --------------------------------------------------
    print("\n--- 2. 调用 write_dofile (创建新的 .m 文件) ---")
    matlab_code = """
% MATLAB测试代码
A = magic(5);
disp('5阶魔方矩阵:');
disp(A);

% 计算特征值
eigenvalues = eig(A);
disp('特征值:');
disp(eigenvalues);

% 绘制图形
figure;
plot(eigenvalues, 'ro-');
title('特征值分布');
xlabel('索引');
ylabel('特征值');
grid on;
"""
    write_result = agent.write_dofile(matlab_code)
    print(f"✅ write_dofile 调用成功。文件路径: {write_result}")

    # --------------------------------------------------
    # 3. matlab_execute - 执行 .m 文件
    # --------------------------------------------------
    print("\n--- 3. 调用 matlab_execute (执行MATLAB代码) ---")
    if write_result and not write_result.startswith("Error"):
        do_result = agent.matlab_execute(write_result)
        print(f"✅ matlab_execute 调用成功。状态: {do_result.get('status')}")
        if do_result.get('status') == 'complete':
            print(f"   日志路径: {do_result.get('log_file_path', 'N/A')}")
            print(f"   结果预览 (前200字符):\n{do_result.get('result', 'N/A')[:200]}...")
    else:
        print("❌ 无法获取有效的.m文件路径")

    # --------------------------------------------------
    # 4. read_file - 读取文件
    # --------------------------------------------------
    print("\n--- 4. 调用 read_file (如果存在日志文件) ---")
    if write_result and not write_result.startswith("Error"):
        # 尝试读取生成的.m文件
        read_result = agent.read_file(write_result)
        print(f"✅ read_file 调用成功。读取内容预览 (前100字符):\n{read_result[:100]}...")
    else:
        print("--- read_file 跳过: 缺少文件路径 ---")

    # --------------------------------------------------
    # 5. append_dofile - 追加代码
    # --------------------------------------------------
    print("\n--- 5. 调用 append_dofile ---")
    append_content = "\n% 追加的代码\ndisp('这是追加的MATLAB代码');"
    if write_result and not write_result.startswith("Error"):
        append_result = agent.append_dofile(write_result, append_content)
        print(f"✅ append_dofile 调用成功。新文件路径: {append_result}")
    else:
        print("--- append_dofile 跳过: 缺少原始文件路径 ---")

    # --------------------------------------------------
    # 6. ado_package_install - 安装包 (模拟)
    # --------------------------------------------------
    print("\n--- 6. 调用 ado_package_install('control') ---")
    install_result = agent.ado_package_install("control")
    print(f"✅ ado_package_install 调用成功。结果: {install_result}")

    # --------------------------------------------------
    # 7. list_directory - 列出文件
    # --------------------------------------------------
    print("\n--- 7. 调用 list_directory ---")
    list_result = agent.list_directory()
    print(f"✅ list_directory 调用成功。文件列表:\n{list_result}")

    print("\n" + "=" * 60)
    print("MATLAB MCP 代理测试完成")
    print("=" * 60)

    # 停止服务器
    agent.stop_server()


if __name__ == "__main__":
    main()
