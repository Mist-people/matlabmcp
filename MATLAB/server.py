import os
import subprocess
import sys
import logging
import platform
import logging.handlers
import threading
import argparse
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Union, Any

# 导入 mcp 库
from mcp.server.fastmcp import FastMCP, Context, Image

# 尝试导入MATLAB引擎
try:
    import matlab.engine
    import numpy as np
    MATLAB_ENGINE_AVAILABLE = True
except ImportError:
    logging.warning("matlab.engine module not available. MATLAB functionality will be limited.")
    MATLAB_ENGINE_AVAILABLE = False
    matlab = None
    np = None


class MatlabFinder:
    """查找 MATLAB 命令行接口 (CLI) 的实际路径"""
    def __init__(self):
        # 自动检测MATLAB路径
        self.MATLAB_CLI = self._find_matlab_cli()
        if not Path(self.MATLAB_CLI).exists():
            raise FileNotFoundError(f"MATLAB executable not found at: {self.MATLAB_CLI}")
        logging.info(f"MATLAB CLI found: {self.MATLAB_CLI}")
    
    def _find_matlab_cli(self):
        """自动检测MATLAB CLI路径"""
        import platform
        system = platform.system()
        
        # macOS路径
        if system == "Darwin":
            possible_paths = [
                "/Applications/MATLAB_R2024b.app/bin/matlab",
                "/Applications/MATLAB_R2024a.app/bin/matlab",
                "/Applications/MATLAB_R2023b.app/bin/matlab",
                "/Applications/MATLAB_R2023a.app/bin/matlab",
                "/Applications/MATLAB_R2022b.app/bin/matlab",
                "/usr/local/MATLAB/*/bin/matlab"
            ]
            for path in possible_paths:
                if '*' in path:
                    import glob
                    matches = glob.glob(path)
                    if matches:
                        return matches[0]
                elif Path(path).exists():
                    return path
        
        # Windows路径
        elif system == "Windows":
            possible_paths = [
                r"C:\Program Files\MATLAB\R2024b\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2024a\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2023b\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2023a\bin\matlab.exe",
                r"C:\Program Files\MATLAB\R2022b\bin\matlab.exe"
            ]
            for path in possible_paths:
                if Path(path).exists():
                    return path
        
        # Linux路径
        elif system == "Linux":
            possible_paths = [
                "/usr/local/MATLAB/*/bin/matlab",
                "/opt/MATLAB/*/bin/matlab",
                "/usr/local/bin/matlab"
            ]
            for path in possible_paths:
                if '*' in path:
                    import glob
                    matches = glob.glob(path)
                    if matches:
                        return matches[0]
                elif Path(path).exists():
                    return path
        
        # 如果自动检测失败，尝试从环境变量获取
        env_path = os.getenv("MATLAB_PATH")
        if env_path and Path(env_path).exists():
            return env_path
        
        # 最后尝试使用matlab命令
        try:
            import subprocess
            result = subprocess.run(["which", "matlab"], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        
        raise FileNotFoundError("无法自动检测MATLAB安装路径，请手动设置MATLAB_PATH环境变量")


class Help:
    """通过 MATLAB 命令行获取帮助文档"""

    def __init__(self, cli):
        self.matlab_cli = cli

    def help(self, cmd: str) -> str:
        """运行 MATLAB 命令获取帮助内容"""
        # MATLAB的帮助可以通过命令行获取
        command = [self.matlab_cli, '-batch', f"help {cmd}"]

        # 捕获输出，确保不污染stdout
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False
        )

        if result.returncode != 0:
            return f"Error executing MATLAB help command (Code: {result.returncode}): {result.stderr or result.stdout}"

        # 简单返回标准输出
        return result.stdout

class MatlabExecutor:
    """修复版 MATLAB 执行器"""
    
    def __init__(self, matlab_cli: str, log_file_path: str, mfile_base_path: str, sys_os: str):
        self.matlab_cli = matlab_cli
        self.log_file_path = Path(log_file_path)
        self.sys_os = sys_os
        self.eng = None
        self.use_cli_mode = False
        
        # 尝试连接MATLAB引擎
        if MATLAB_ENGINE_AVAILABLE:
            try:
                names = matlab.engine.find_matlab()
                if names:
                    self.eng = matlab.engine.connect_matlab(names[0])
                    logging.info(f"Connected to shared MATLAB session: {names[0]}")
                else:
                    self.eng = matlab.engine.start_matlab()
                    logging.info("Started new MATLAB session")
                
                # 测试引擎（不输出到stdout）
                try:
                    # 使用eval但不输出
                    import io
                    out = io.StringIO()
                    err = io.StringIO()
                    self.eng.eval("1+1", nargout=0, stdout=out, stderr=err)
                    logging.info("MATLAB engine tested successfully")
                except Exception as e:
                    logging.warning(f"MATLAB engine test failed: {e}")
                
            except Exception as e:
                logging.warning(f"Failed to connect to MATLAB engine: {e}")
                self.eng = None
                self.use_cli_mode = True
        else:
            self.use_cli_mode = True

    def execute_mfile(self, mfile_path: str, log_file_name: Optional[str] = None) -> Dict[str, Any]:
        """执行.m文件并返回日志路径 - 修复版"""
        mfile_path = Path(mfile_path)
        
        # 引擎模式 - 修复输出捕获
        if self.eng:
            try:
                # 读取代码
                with open(mfile_path, 'r', encoding='utf-8') as f:
                    matlab_code = f.read()
                
                # 正确的输出捕获方式
                import io
                out = io.StringIO()
                err = io.StringIO()
                
                try:
                    # 传递stdout和stderr参数
                    self.eng.eval(matlab_code, nargout=0, stdout=out, stderr=err)
                except Exception as eval_error:
                    # 捕获MATLAB执行错误
                    err.write(f"\nMATLAB Execution Error: {str(eval_error)}")
                
                # 获取输出
                output = out.getvalue()
                error = err.getvalue()
                full_output = output + ("\n" + error if error else "")
                
                if not full_output.strip():
                    full_output = "MATLAB code executed successfully (no output generated)."
                
                # 保存日志
                log_full_path = self.log_file_path / (log_file_name or f"{mfile_path.stem}_engine.log")
                # 确保日志目录存在
                log_full_path.parent.mkdir(parents=True, exist_ok=True)
                with open(log_full_path, "w", encoding="utf-8") as f:
                    f.write(full_output)
                
                logging.info(f"MATLAB execution completed via engine. Log: {log_full_path}")
                return {
                    "status": "complete",
                    "log_file_path": str(log_full_path),
                    "result": full_output
                }
                
            except Exception as e:
                error_msg = f"MATLAB engine execution failed: {str(e)}"
                logging.error(error_msg, exc_info=True)
                return {
                    "status": "error",
                    "result": error_msg
                }
        
        # CLI模式 - 修复命令构建
        else:
            matlab_cwd = mfile_path.parent
            log_full_path = self.log_file_path / (log_file_name or f"{mfile_path.stem}_cli.log")
            
            # 转换路径为MATLAB兼容格式
            matlab_path = str(mfile_path.absolute()).replace('\\', '/')
            
            # 修复后的命令
            command = [
                self.matlab_cli,
                '-nodisplay',
                '-nosplash',
                '-batch',  # 使用-batch而非-r
                f"try, cd('{str(matlab_cwd).replace(chr(92), '/')}'); run('{matlab_path}'); "
                f"catch ME, disp(getReport(ME, 'extended')); exit(1); end"
            ]
            
            logging.info(f"Executing command: {' '.join(command)}")
            
            try:
                result = subprocess.run(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding='utf-8',
                    timeout=600,  # 增加超时时间到10分钟
                    cwd=matlab_cwd
                )
                
                full_output = result.stdout
                if result.stderr:
                    full_output += "\n=== STDERR ===\n" + result.stderr
                
                # 写入日志
                with open(log_full_path, 'w', encoding='utf-8') as f:
                    f.write(full_output)
                
                logging.info(f"MATLAB execution completed. Log: {log_full_path}")
                
                if result.returncode != 0:
                    return {
                        "status": "error",
                        "log_file_path": str(log_full_path),
                        "result": full_output
                    }
                
                return {
                    "status": "complete",
                    "log_file_path": str(log_full_path),
                    "result": full_output
                }
                
            except subprocess.TimeoutExpired:
                error_msg = f"MATLAB execution timed out after 10 minutes"
                logging.error(error_msg)
                return {"status": "error", "result": error_msg}
            except Exception as e:
                error_msg = f"Failed to execute: {str(e)}"
                logging.error(error_msg, exc_info=True)
                return {"status": "error", "result": error_msg}

    def read_log(self, log_file_path: str) -> str:
        """读取 MATLAB 命令行生成的日志文件内容"""
        path = Path(log_file_path)
        if not path.exists():
            logging.warning(f"Log file not found at: {path}. MATLAB might have failed silently.")
            return f"[ERROR] MATLAB execution completed, but log file was not found at {path}."

        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            return content
        except Exception as e:
            logging.error(f"Failed to read log file {path}: {str(e)}")
            return f"[ERROR] Failed to read log file: {str(e)}"

    def execute_code(self, code: str) -> Dict[str, Any]:
        """直接执行MATLAB代码"""
        if self.eng:
            try:
                # 使用MATLAB引擎执行代码
                result = self.eng.eval(code, nargout=0)
                return {
                    "status": "complete",
                    "result": "Code executed successfully via MATLAB engine"
                }
            except Exception as e:
                return {
                    "status": "error",
                    "result": f"MATLAB engine execution failed: {str(e)}"
                }
        else:
            # 使用临时文件执行
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.m', delete=False) as tmp:
                tmp.write(code)
                tmp_path = tmp.name
            
            try:
                return self.execute_mfile(tmp_path)
            finally:
                os.unlink(tmp_path)


class PackageInstaller:
    """MATLAB包安装器"""
    def __init__(self, cli, replace):
        self.matlab_cli = cli
        self.replace = replace
    
    def install(self, pkg):
        """安装MATLAB包"""
        # MATLAB包安装通常通过Add-On Explorer或手动安装
        # 这里提供一个简单的实现
        code = f"""
        try
            % 尝试通过Add-On Explorer安装
            matlab.addons.install('{pkg}');
            disp('Package installed successfully');
        catch
            % 如果失败，尝试其他方法
            disp('Please install package manually through MATLAB Add-On Explorer');
        end
        """
        return code
    
    @staticmethod
    def check_installed_from_msg(msg):
        """检查是否安装成功"""
        return "installed successfully" in msg.lower() or "add-on" in msg.lower()


# ==========================================
# 系统初始化与日志配置
# ==========================================

# 初始化 FastMCP 服务
mcp = FastMCP("MATLAB Agent")

# 获取系统信息
SYSTEM_OS = platform.system()
if SYSTEM_OS not in ["Darwin", "Linux", "Windows"]:
    sys.exit("Unknown System: MATLAB MCP only supports macOS, Linux, and Windows.")

# 初始化 MATLAB 环境
try:
    finder = MatlabFinder()
    MATLAB_CLI = finder.MATLAB_CLI
except Exception as e:
    sys.exit(f"Critical Error: MATLAB executable not found. {str(e)}")

# 解析命令行参数
parser = argparse.ArgumentParser(description='MATLAB MCP Server')
parser.add_argument('--output-path', type=str, help='Custom output path for MATLAB files')
args = parser.parse_args()

# 路径配置
cwd = os.getenv("MATLAB_MCP_CWD", Path.cwd())
cwd = Path(cwd)

# 使用命令行参数或默认路径
if args.output_path:
    output_base_path = Path(args.output_path)
else:
    output_base_path = cwd / "matlab-mcp-folder"

output_base_path.mkdir(parents=True, exist_ok=True)

# 创建子目录（如果不存在）
log_base_path = output_base_path / "matlab-mcp-log"
mfile_base_path = output_base_path / "matlab-mcp-mfile"
result_doc_path = output_base_path / "matlab-mcp-result"
tmp_base_path = output_base_path / "matlab-mcp-tmp"
image_base_path = output_base_path / "matlab-mcp-images"  # 新增图片目录

for p in [log_base_path, mfile_base_path, result_doc_path, tmp_base_path, image_base_path]:
    p.mkdir(parents=True, exist_ok=True)

# 设置当前工作目录为输出基础路径
os.chdir(output_base_path)

# 配置日志
matlab_mcp_log_file = os.getenv("MATLAB_MCP_LOG_FILE", (Path.home() / ".matlabmcp.log").as_posix())

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stderr),  # 输出到 stderr 以避免干扰 MCP 的 stdio 通信
        logging.handlers.RotatingFileHandler(
            matlab_mcp_log_file, maxBytes=10_000_000, backupCount=5, encoding='utf-8'
        )
    ]
)

logging.info(f"MATLAB MCP Server started. Output path: {output_base_path}")

# 初始化帮助类
help_cls = Help(MATLAB_CLI)


# ==========================================
# MCP 工具定义 (Tools) - 保持与MCP相同的接口
# ==========================================

@mcp.tool(name="help", description="Get help for a MATLAB command")
def help(cmd: str) -> str:
    """获取 MATLAB 命令的帮助文档"""
    logging.info(f"Tool invoked: help({cmd})")
    try:
        help_result = help_cls.help(cmd)
        logging.info(f"Successfully retrieved help for: {cmd}")
        # 去除多余的空格和换行符
        return help_result.strip()
    except Exception as e:
        error_msg = f"Failed to retrieve help for command: {cmd}. Error: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


@mcp.tool(name="read_file", description="Reads a file and returns its content")
def read_file(file_path: str, encoding: str = "utf-8") -> str:
    """读取文件内容"""
    logging.info(f"Tool invoked: read_file({file_path})")
    path = Path(file_path)
    if not path.exists():
        logging.error(f"File not found: {file_path}")
        return f"Error: The file at {file_path} does not exist."

    try:
        with open(path, "r", encoding=encoding) as file:
            content = file.read()
        logging.info(f"Successfully read file: {file_path}")
        return content
    except Exception as e:
        error_msg = f"Failed to read file {file_path}: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


@mcp.tool(name="write_dofile", description="Write MATLAB code to a .m file")
def write_dofile(content: str, encoding: str = "utf-8") -> str:
    """将代码写入 .m 文件"""
    logging.info("Tool invoked: write_dofile")
    import time
    file_path = mfile_base_path / f"{int(time.time() * 1000)}.m"
    try:
        # 确保目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 检测是否需要添加图片保存代码
        enhanced_content = content
        graphic_keywords = ['figure', 'plot', 'surf', 'mesh', 'imagesc', 'contour', 'scatter', 'bar', 'hist', 'pie']
        
        has_graphics = any(keyword in content.lower() for keyword in graphic_keywords)
        if has_graphics:
            # 添加图片保存代码
            timestamp = int(time.time() * 1000)
            image_filename = f"figure_{timestamp}.png"
            image_path = image_base_path / image_filename
            
            save_code = f"""
            %% 自动添加的图片保存代码
            try
                % 保存当前图形
                saveas(gcf, '{image_path}');
                fprintf('图形已保存到: %s\\n', '{image_path}');
                close(gcf);  % 关闭图形窗口
            catch ME
                fprintf('保存图形时出错: %s\\n', ME.message);
            end
            """
            enhanced_content = content.rstrip() + "\n" + save_code
            logging.info(f"检测到图形命令，已添加图片保存代码。图片将保存到: {image_path}")
        
        with open(file_path, "w", encoding=encoding) as f:
            f.write(enhanced_content)
        logging.info(f"Successfully wrote mfile to {file_path}")
        return str(file_path)
    except Exception as e:
        error_msg = f"Failed to write mfile: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


@mcp.tool(name="append_dofile", description="Append MATLAB code to an existing .m file")
def append_dofile(original_dofile_path: str, content: str, encoding: str = "utf-8") -> str:
    """追加代码到现有的 .m 文件"""
    logging.info(f"Tool invoked: append_dofile to {original_dofile_path}")
    import time
    new_file_path = mfile_base_path / f"{int(time.time() * 1000)}.m"

    try:
        original_content = ""
        if original_dofile_path and Path(original_dofile_path).exists():
            with open(original_dofile_path, "r", encoding=encoding) as f:
                original_content = f.read()

        with open(new_file_path, "w", encoding=encoding) as f:
            if original_content:
                f.write(original_content)
                if not original_content.endswith("\n"):
                    f.write("\n")
            f.write(content)

        logging.info(f"Successfully appended/wrote to {new_file_path}")
        return str(new_file_path)
    except Exception as e:
        error_msg = f"Failed to append mfile: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


@mcp.tool(name="matlab_execute", description="Run a MATLAB .m file and return logs")
def matlab_execute(dofile_path: str, log_file_name: Optional[str] = None, is_read_log: bool = True) -> Dict[str, Any]:
    """运行 MATLAB .m 文件并返回结果"""
    logging.info(f"Tool invoked: matlab_execute({dofile_path})")

    matlab_executor = MatlabExecutor(
        matlab_cli=MATLAB_CLI,
        log_file_path=str(log_base_path),
        mfile_base_path=str(mfile_base_path),
        sys_os=SYSTEM_OS
    )

    try:
        execution_result = matlab_executor.execute_mfile(dofile_path, log_file_name)
        logging.info(f"Execution successful. Result: {execution_result}")
        
        # 如果执行成功，直接返回执行结果
        if isinstance(execution_result, dict) and 'status' in execution_result:
            if execution_result['status'] == 'complete':
                # 如果 is_read_log 为 True，则读取日志文件内容
                if is_read_log and 'log_file_path' in execution_result:
                    log_file_path = execution_result['log_file_path']
                    log_content = matlab_executor.read_log(log_file_path)
                    execution_result['result'] = log_content
                
                # 确保返回格式符合MCP要求
                result_dict = {
                    "status": "complete",
                    "log_file_path": execution_result.get('log_file_path', ''),
                    "result": execution_result.get('result', '执行完成')
                }
                return result_dict
            else:
                # 执行失败
                return {
                    "status": "error",
                    "result": execution_result.get('result', '执行失败')
                }
        else:
            # 执行结果格式不正确
            return {
                "status": "error",
                "result": f"执行结果格式不正确: {execution_result}"
            }

    except Exception as e:
        error_msg = f"Failed to execute {dofile_path}. Error: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return {
            "status": "error",
            "result": error_msg
        }

@mcp.tool(name="ado_package_install", description="Install MATLAB package from Add-On Explorer")
def ado_package_install(package: str, is_replace: bool = True) -> str:
    """安装 MATLAB 包"""
    logging.info(f"Tool invoked: ado_package_install({package})")
    try:
        installer = PackageInstaller(MATLAB_CLI, is_replace)
        msg = installer.install(package)
        if installer.check_installed_from_msg(msg):
            logging.info(f"Package {package} installed successfully")
            return f"Success: {msg}"
        else:
            logging.error(f"Package {package} install failed. Msg: {msg}")
            return f"Failed: {msg}"
    except Exception as e:
        error_msg = f"Exception during installation of {package}: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


@mcp.tool(name="list_directory", description="List files in a directory to check outputs")
def list_directory(path: str = None) -> str:
    """辅助工具：列出目录文件，方便查错"""
    target_path = Path(path) if path else output_base_path
    try:
        if not target_path.exists():
            return f"Path does not exist: {target_path}"
        files = [f.name for f in target_path.iterdir()]
        return f"Files in {target_path}:\n" + "\n".join(files)
    except Exception as e:
        return f"Error listing directory: {e}"


@mcp.tool(name="list_images", description="List generated MATLAB images")
def list_images() -> str:
    """列出生成的MATLAB图片"""
    logging.info("Tool invoked: list_images")
    try:
        if not image_base_path.exists():
            return "图片目录不存在，尚未生成任何图片。"
        
        image_files = []
        for ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.fig']:
            image_files.extend(image_base_path.glob(f"*{ext}"))
        
        if not image_files:
            return "尚未生成任何图片。"
        
        result = f"在 {image_base_path} 中找到 {len(image_files)} 张图片:\n"
        for i, img_file in enumerate(sorted(image_files, key=lambda x: x.stat().st_mtime, reverse=True), 1):
            size = img_file.stat().st_size
            result += f"{i}. {img_file.name} ({size:,} bytes)\n"
        
        logging.info(f"Found {len(image_files)} images")
        return result
    except Exception as e:
        error_msg = f"Failed to list images: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


@mcp.tool(name="get_image_info", description="Get information about a MATLAB image")
def get_image_info(filename: str) -> str:
    """获取MATLAB图片信息"""
    logging.info(f"Tool invoked: get_image_info({filename})")
    try:
        image_path = image_base_path / filename
        if not image_path.exists():
            return f"Error: 图片文件不存在: {image_path}"
        
        import os
        from PIL import Image
        
        try:
            with Image.open(image_path) as img:
                info = {
                    "filename": filename,
                    "path": str(image_path),
                    "size_bytes": os.path.getsize(image_path),
                    "format": img.format,
                    "mode": img.mode,
                    "width": img.width,
                    "height": img.height,
                    "created": os.path.getctime(image_path),
                    "modified": os.path.getmtime(image_path)
                }
            
            result = f"图片信息 - {filename}:\n"
            result += f"  路径: {info['path']}\n"
            result += f"  大小: {info['size_bytes']:,} bytes\n"
            result += f"  格式: {info['format']}\n"
            result += f"  模式: {info['mode']}\n"
            result += f"  尺寸: {info['width']} x {info['height']} pixels\n"
            result += f"  创建时间: {datetime.fromtimestamp(info['created']).strftime('%Y-%m-%d %H:%M:%S')}\n"
            result += f"  修改时间: {datetime.fromtimestamp(info['modified']).strftime('%Y-%m-%d %H:%M:%S')}\n"
            
            logging.info(f"Retrieved image info for: {filename}")
            return result
            
        except ImportError:
            # 如果PIL不可用，返回基本信息
            info = {
                "filename": filename,
                "path": str(image_path),
                "size_bytes": os.path.getsize(image_path),
                "created": os.path.getctime(image_path),
                "modified": os.path.getmtime(image_path)
            }
            
            result = f"图片信息 - {filename}:\n"
            result += f"  路径: {info['path']}\n"
            result += f"  大小: {info['size_bytes']:,} bytes\n"
            result += f"  创建时间: {datetime.fromtimestamp(info['created']).strftime('%Y-%m-%d %H:%M:%S')}\n"
            result += f"  修改时间: {datetime.fromtimestamp(info['modified']).strftime('%Y-%m-%d %H:%M:%S')}\n"
            
            logging.info(f"Retrieved basic image info for: {filename}")
            return result
            
    except Exception as e:
        error_msg = f"Failed to get image info for {filename}: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


@mcp.tool(name="read_image", description="Read MATLAB image file as base64 encoded string")
def read_image(filename: str) -> str:
    """读取MATLAB图片文件（base64编码）"""
    logging.info(f"Tool invoked: read_image({filename})")
    try:
        image_path = image_base_path / filename
        if not image_path.exists():
            return f"Error: 图片文件不存在: {image_path}"
        
        import base64
        
        with open(image_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        
        # 返回base64编码的图片数据
        result = f"data:image/png;base64,{encoded_string[:100]}..." if len(encoded_string) > 100 else f"data:image/png;base64,{encoded_string}"
        
        logging.info(f"Read image {filename}, base64 length: {len(encoded_string)}")
        return result
    except Exception as e:
        error_msg = f"Failed to read image {filename}: {str(e)}"
        logging.error(error_msg, exc_info=True)
        return f"Error: {error_msg}"


# ==========================================
# 启动入口
# ==========================================

if __name__ == "__main__":
    # 使用 FastMCP 运行
    logging.info("Starting MATLAB MCP Server via Stdio...")
    mcp.run()
