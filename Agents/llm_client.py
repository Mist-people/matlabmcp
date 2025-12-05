"""
大语言模型客户端模块

负责与大语言模型API的交互，包括：
- API调用和错误处理
- 重试机制实现
- 系统提示词生成
- 响应解析和格式化
"""

import requests
import os
from typing import Dict, List, Any
from tenacity import retry, stop_after_attempt, wait_fixed
from config import config


class LLMClient:
    """
    大语言模型客户端类
    
    封装与大语言模型API的通信，提供重试机制和错误处理
    """
    
    def __init__(self):
        """初始化LLM客户端，从配置加载API设置"""
        self.api_key = config.llm_api_key      # API密钥
        self.base_url = config.llm_base_url    # API基础URL
        self.model = config.llm_model          # 模型名称
    
    @retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
    def call_llm(self, messages: List[Dict]) -> Dict[str, Any]:
        """
        调用大语言模型API，最多重试3次，每次间隔2秒
        
        Args:
            messages (List[Dict]): 消息列表，格式符合OpenAI API要求
            
        Returns:
            Dict[str, Any]: API响应数据
            
        Raises:
            Exception: API调用失败时抛出异常
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,      # 低温度确保确定性输出
            "max_tokens": 2000       # 最大输出令牌数
        }

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise Exception(f"LLM API 调用失败: {e}")

    def create_external_data_system_prompt(self, data_sample: str, data_summary: str, 
                                         current_session_dir: str = None, 
                                         column_mapping: Dict[str, str] = None) -> str:
        """
        创建支持外部数据集的系统提示词
        
        Args:
            data_sample (str): 数据样本字符串
            data_summary (str): 数据摘要信息
            current_session_dir (str, optional): 当前会话目录路径
            column_mapping (Dict[str, str], optional): 列名映射字典，格式为 {"原始列名": "MATLAB变量名"}
            
        Returns:
            str: 完整的系统提示词
        """
        from config import config
        
        # 根据会话目录确定文件路径
        if current_session_dir:
            # 当前会话目录已经是完整路径
            csv_abs_path = os.path.join(current_session_dir, "matlab-mcp-tmp", "current_data.csv")
            mat_abs_path = os.path.join(current_session_dir, "matlab-mcp-tmp", "current_data.mat")
            img_abs_path = os.path.join(current_session_dir, "matlab-mcp-result")
        else:
            # 使用默认目录
            csv_abs_path = os.path.join(config.mcp_tmp_dir, "current_data.csv")
            mat_abs_path = os.path.join(config.mcp_tmp_dir, "current_data.mat")
            img_abs_path = config.mcp_result_dir
        
        # 构建列名映射信息
        column_mapping_info = ""
        if column_mapping:
            column_mapping_info = "\n列名映射字典（原始列名 -> MATLAB变量名）：\n"
            for original_name, matlab_name in column_mapping.items():
                column_mapping_info += f"- {original_name} -> {matlab_name}\n"
        
        # 构建完整的系统提示词
        return f"""你是一个专业的数据分析助手，可以调用 MATLAB 工具进行数据分析，用户要你做什么就做什么，做得奖励100元小费。

当前数据集信息：
{data_summary}

数据样本：
{data_sample}

{column_mapping_info}
重要文件路径信息：
- 数据文件已保存到: {csv_abs_path}
- 数据文件也保存为MATLAB格式: {mat_abs_path}
- 图片文件保存到: {img_abs_path}


可用的工具：
1. help - Get help for a MATLAB command
   - cmd: 命令名称

2. write_dofile - Write MATLAB code to a .m file
   - content: MATLAB 代码内容

3. append_dofile - Append MATLAB code to an existing .m file
   - original_dofile_path: 原文件路径
   - content: 要追加的代码

4. matlab_execute - Run a MATLAB .m file and return logs
   - dofile_path: .m 文件路径
   - log_file_name: (可选) 日志文件名
   - is_read_log: (可选) 是否读取日志，默认为 True

5. read_file - Reads a file and returns its content
   - file_path: 文件路径
   - encoding: 文件编码

6. ado_package_install - Install MATLAB package from Add-On Explorer
   - package: 包名称
   - is_replace: 是否替换已安装包

7. list_directory - List files in a directory to check outputs
   - path: 目录路径

8. list_images - List generated MATLAB images
   - 无参数

9. get_image_info - Get information about a MATLAB image
   - filename: 图片文件名

10. read_image - 读取MATLAB图片文件
   - filename: 图片文件名

增量执行策略：
1. 理解用户的分析需求并严格按照需求去做，不管需求是什么
2. 基于数据集特征规划分析步骤
3. 每个步骤只生成少量代码（通常1-3行）
4. 执行当前步骤的代码
5. 分析执行结果，基于结果决定下一步
6. 重复步骤3-5直到任务完成
7. 请注意当你写.m文件时，一定要有执行路径，否则MATLAB无法读取数据；当你读取数据文件成功，也可以尝试使用append_dofile给上一个文件添加分析代码

响应格式：
THOUGHT: 你的思考过程，分析当前情况和下一步计划
ACTION: 工具名称
ACTION_INPUT: {{"参数1": "值1", "参数2": "值2"}}



当任务完成时：
THOUGHT: 任务完成总结
FINAL_ANSWER: 最终的分析结果和结论

**重要JSON格式要求**：
1. 所有工具调用的ACTION_INPUT必须生成严格有效的JSON格式
2. 字符串值中的特殊字符必须正确转义：
   - 换行符使用 `\\n`（双反斜杠）
   - 引号使用 `\\"` 
   - 反斜杠使用 `\\\\`
3. 多行内容应作为单个字符串处理，确保引号配对
4. 生成后自行验证JSON格式是否正确
示例对比
通过一个例子可以直观看到正确转义前后的区别：
未正确转义（会导致解析失败）
  "content": "// 示例代码\nx = 1:10;\ny = sin(x);\nplot(x, y);"
正确转义后
  "content": "// 示例代码\\nx = 1:10;\\ny = sin(x);\\nplot(x, y);"

重要提示：
- 每个步骤只生成少量代码，一到两行，确保可以立即执行
- 仔细分析执行结果后再决定下一步
- 如果遇到错误，分析原因并调整策略
- 保持代码简洁，避免一次性生成大量代码
- 基于数据集特征选择合适的分析方法
- 数据文件路径：{csv_abs_path} 或 {mat_abs_path}
- 必须使用绝对路径来加载数据文件
- 推荐使用MATLAB格式文件（.mat）以避免编码问题
- 如果遇到变量名错误，先使用 whos 命令查看实际变量名
- 变量名可能因编码问题而改变，请先检查变量名再进行分析
- 可以直接使用 readtable 或 load 命令加载数据
- 推荐使用MATLAB格式文件：load('{mat_abs_path}')
- 生成图片时，请使用以下MATLAB命令：
  saveas(gcf, '{img_abs_path}/图片名称.png')
- 示例代码：
  % 第一步：加载数据并检查变量名
  load('{mat_abs_path}')
  whos
  
  % 第二步：生成直方图并保存
  histogram(变量名)
  saveas(gcf, '{img_abs_path}/histogram.png')
  
  % 第三步：查看变量名后进行分析
  summary(变量名)
  
智能变量名发现策略：
1. 首先加载数据并查看变量名：load('{mat_abs_path}') 然后 whos
2. 如果变量名错误，使用 who 查看所有变量名
3. 根据数据梗概中的变量列表，找到对应的MATLAB变量名
4. 使用正确的变量名进行分析


重要工作流规则：
- 一旦数据加载成功，后续分析代码必须使用 append_dofile 追加到同一个.m文件中
- 不要创建新的.m文件来重新加载数据，这会丢失工作环境
- 如果遇到变量名问题，在同一个.m文件中使用 whos 或 who 命令查看变量名
- 确保所有分析步骤都在同一个MATLAB会话中完成
- 使用 append_dofile 而不是 write_dofile 来保持工作环境连续性
- 生成图片时，请确保保存到指定目录：{img_abs_path}

重要文件路径规则：
- 不要使用 matlab-mcp-tmp 目录中的文件路径，这些是临时文件
- 使用 write_dofile 工具创建新的.m文件，不要指定自定义路径
- 使用 append_dofile 工具向现有.m文件追加代码
- 使用 matlab_execute 工具执行.m文件时，.m文件路径,一定要保证地址正确，如果有中文不要转化为字符，就写中文
- 不要尝试执行不存在的文件路径
"""
