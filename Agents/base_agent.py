"""
基础代理类模块
定义所有智能代理共有的基础功能和接口，包括：
- 大语言模型API调用
- 工具调用解析
- 多指令解析
- 会话历史管理
"""
import json
import re
import time
import os
import sys
from typing import Dict, List, Any, Optional, Tuple
import requests
# 假设 config 模块在相同目录下
# 如果 config.py 不存在，需要创建或调整导入方式

class BaseAgent:
    """
    基础代理类 - 所有智能代理的基类
    
    提供所有代理共有的核心功能，包括：
    - 大语言模型API通信
    - 工具调用解析与格式化
    - 用户指令解析
    - 会话状态管理
    """
    
    def __init__(self):
        """初始化基础代理"""
        self.conversation_history = []  # 会话历史记录
        self.current_plan = []          # 当前执行计划
        self.completed_steps = []       # 已完成步骤
        
    def call_llm(self, messages: List[Dict]) -> Dict[str, Any]:
        """
        调用大语言模型API
        
        Args:
            messages (List[Dict]): 消息列表，格式符合OpenAI API要求
            
        Returns:
            Dict[str, Any]: API响应数据
            
        Raises:
            Exception: API调用失败时抛出异常
        """
        # Mac平台推荐使用环境变量或配置文件
        # 这里使用假定的config模块，实际使用时需要调整
        try:
            from config import config
            api_key = config.llm_api_key
            base_url = config.llm_base_url
            model = config.llm_model
        except ImportError:
            # 如果config模块不存在，使用环境变量（Mac平台推荐）
            api_key = os.environ.get("LLM_API_KEY", "your-api-key-here")
            base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
            model = os.environ.get("LLM_MODEL", "gpt-3.5-turbo")
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.1,      # 低温度确保确定性输出
            "max_tokens": 2000       # 最大输出令牌数
        }
        
        # 构建完整的API URL
        # Mac平台通常不需要特殊处理，但确保URL格式正确
        api_url = f"{base_url.rstrip('/')}/chat/completions"
        
        try:
            # 增加Mac平台特定的超时和重试逻辑
            response = requests.post(
                api_url,
                headers=headers,
                json=payload,
                timeout=30,  # Mac平台建议较短的超时时间
                verify=True  # 确保SSL验证
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            raise Exception(f"LLM API 调用超时（30秒）")
        except requests.exceptions.SSLError as e:
            # Mac平台SSL证书处理
            raise Exception(f"SSL证书验证失败: {e}")
        except Exception as e:
            raise Exception(f"LLM API 调用失败: {e}")
    
    def parse_tool_call(self, llm_response: str) -> Tuple[Optional[str], Optional[Dict], Optional[str]]:
        """
        解析大语言模型响应，提取工具调用信息
        
        期望的响应格式：
        THOUGHT: 思考过程...
        ACTION: 工具名称
        ACTION_INPUT: {"param1": "value1", "param2": "value2"}
        """
        # 使用正则表达式提取各个部分
        thought_match = re.search(r'THOUGHT:\s*(.+?)(?=ACTION:|$)', llm_response, re.DOTALL)
        action_match = re.search(r'ACTION:\s*(\w+)', llm_response)
        
        thought = thought_match.group(1).strip() if thought_match else None
        action = action_match.group(1) if action_match else None
        action_input = {}
        
        # 改进的 ACTION_INPUT 提取逻辑
        input_match = re.search(r'ACTION_INPUT:\s*(\{)', llm_response)
        if input_match:
            # 找到起始位置
            start_pos = input_match.end() - 1  # -1 因为我们要包含 {
            
            # 使用栈匹配完整的 JSON 对象
            json_str = self._extract_json_object(llm_response[start_pos:])
            
            if json_str:
                try:
                    # 首先尝试标准JSON解析
                    action_input = json.loads(json_str)
                    print("✅ JSON解析成功")
                except json.JSONDecodeError as e:
                    print(f"⚠️  ACTION_INPUT JSON 解析失败: {e}")
                    print(f"原始JSON字符串前200字符: {json_str[:200]}...")
                    
                    # 尝试修复常见的JSON格式问题
                    try:
                        fixed_json = self._fix_json_string(json_str)
                        action_input = json.loads(fixed_json)
                        print("✅ 已修复JSON格式问题")
                    except json.JSONDecodeError as e2:
                        print(f"❌ 无法修复JSON格式: {e2}")
                        # 如果还是失败，尝试手动解析简单的键值对
                        try:
                            action_input = self._parse_simple_json(json_str)
                            if action_input:
                                print("✅ 使用简单解析方法成功")
                            else:
                                print("❌ 简单解析方法返回空结果")
                        except Exception as e3:
                            print(f"❌ 所有JSON解析方法都失败: {e3}")
                            return None, None, thought
        
        return action, action_input, thought
    
    def _extract_json_object(self, text: str) -> Optional[str]:
        """
        从文本中提取完整的JSON对象
        使用栈匹配来找到完整的 {} 对
        
        Args:
            text (str): 从 { 开始的文本
            
        Returns:
            Optional[str]: 提取的完整JSON字符串，如果失败返回None
        """
        if not text or text[0] != '{':
            return None
        
        stack = []
        in_string = False
        escape_next = False
        
        for i, char in enumerate(text):
            if escape_next:
                escape_next = False
                continue
            
            if char == '\\':
                escape_next = True
                continue
            
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            
            if in_string:
                continue
            
            if char == '{':
                stack.append(char)
            elif char == '}':
                if stack:
                    stack.pop()
                    if not stack:
                        # 找到完整的JSON对象
                        return text[:i+1]
        
        # 如果栈不为空，说明JSON对象不完整，返回整个文本
        print(f"⚠️  JSON对象不完整，栈中剩余: {len(stack)} 个括号")
        return text
    
    def _fix_json_string(self, json_str: str) -> str:
        """
        修复JSON字符串中的常见格式问题
        
        Args:
            json_str (str): 原始JSON字符串
            
        Returns:
            str: 修复后的JSON字符串
        """
        # 1. 处理值中的未转义控制字符（但要保护已经转义的内容）
        # 先保护已转义的内容
        protected = json_str.replace('\\n', '\x00')  # 临时占位符
        protected = protected.replace('\\r', '\x01')
        protected = protected.replace('\\t', '\x02')
        protected = protected.replace('\\\\', '\x03')
        protected = protected.replace('\\"', '\x04')
        
        # 转义未转义的控制字符
        protected = protected.replace('\n', '\\n')
        protected = protected.replace('\r', '\\r')
        protected = protected.replace('\t', '\\t')
        
        # 恢复已转义的内容
        protected = protected.replace('\x00', '\\n')
        protected = protected.replace('\x01', '\\r')
        protected = protected.replace('\x02', '\\t')
        protected = protected.replace('\x03', '\\\\')
        protected = protected.replace('\x04', '\\"')
        
        return protected
    
    def _parse_simple_json(self, json_str: str) -> Dict:
        """
        手动解析简单的JSON字符串 - 增强版
        
        当标准JSON解析失败时，使用更智能的方法解析键值对
        特别处理多行MATLAB代码的content字段
        
        Args:
            json_str (str): 待解析的JSON格式字符串
            
        Returns:
            Dict: 解析后的键值对字典
        """
        result = {}
        try:
            print(f"🔍 开始简单JSON解析，输入长度: {len(json_str)}")
            
            # 移除外层花括号
            content = json_str.strip()
            if content.startswith('{') and content.endswith('}'):
                content = content[1:-1].strip()
            
            # 智能解析键值对
            i = 0
            while i < len(content):
                # 跳过空白字符
                while i < len(content) and content[i].isspace():
                    i += 1
                
                if i >= len(content):
                    break
                
                # 查找键的开始引号
                if content[i] == '"':
                    key_start = i + 1
                    i += 1
                    # 查找键的结束引号
                    while i < len(content) and content[i] != '"':
                        if content[i] == '\\' and i + 1 < len(content):
                            i += 2  # 跳过转义字符
                        else:
                            i += 1
                    
                    if i >= len(content):
                        break
                    
                    key = content[key_start:i]
                    i += 1  # 跳过结束引号
                    
                    # 跳过空白字符和冒号
                    while i < len(content) and (content[i].isspace() or content[i] == ':'):
                        i += 1
                    
                    if i >= len(content):
                        break
                    
                    # 查找值的开始引号
                    if content[i] == '"':
                        value_start = i + 1
                        i += 1
                        # 查找值的结束引号，支持转义
                        while i < len(content):
                            if content[i] == '\\' and i + 1 < len(content):
                                i += 2  # 跳过转义字符
                            elif content[i] == '"':
                                break
                            else:
                                i += 1
                        
                        if i >= len(content):
                            # 值一直到字符串末尾都没有结束引号
                            # 取到最后一个字符（通常是}）之前
                            end_pos = len(content)
                            while end_pos > value_start and content[end_pos - 1] in ['}', ' ', '\n', '\r', '\t']:
                                end_pos -= 1
                            value = content[value_start:end_pos]
                        else:
                            value = content[value_start:i]
                            i += 1  # 跳过结束引号
                        
                        # 处理转义字符
                        value = value.replace('\\n', '\n').replace('\\r', '\r').replace('\\t', '\t')
                        value = value.replace('\\"', '"').replace('\\\\', '\\')
                        result[key] = value
                        
                        # 跳过逗号和空白字符
                        while i < len(content) and (content[i].isspace() or content[i] == ','):
                            i += 1
                    else:
                        # 值不是字符串，跳过
                        while i < len(content) and content[i] not in [',', '}']:
                            i += 1
                        if i < len(content) and content[i] == ',':
                            i += 1
                else:
                    # 不是以引号开始的键，跳过
                    while i < len(content) and content[i] not in [',', '}']:
                        i += 1
                    if i < len(content) and content[i] == ',':
                        i += 1
            
            if result:
                print(f"✅ 智能解析成功，找到 {len(result)} 个键值对: {list(result.keys())}")
                return result
            
            print("❌ 所有解析方法都失败")
            return {}
            
        except Exception as e:
            print(f"❌ 简单JSON解析失败: {e}")
            import traceback
            traceback.print_exc()
            return {}
    
    def parse_multiple_queries(self, user_query: str) -> List[str]:
        """
        解析用户输入的多条指令
        
        支持多种分隔方式：
        - 换行符分隔
        - 分号分隔
        - 数字编号（如 "1. 指令1\n2. 指令2"）
        
        Args:
            user_query (str): 用户输入的原始查询文本
            
        Returns:
            List[str]: 解析后的独立指令列表
        """
        # 清理输入文本
        query = user_query.strip()
        
        # 按换行符分割
        lines = query.split('\n')
        
        # 进一步按分号分割
        queries = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 按分号分割
            sub_queries = line.split(';')
            for sub_query in sub_queries:
                sub_query = sub_query.strip()
                if sub_query and len(sub_query) > 0:
                    # 移除开头的数字编号和点（如 "1. "）
                    cleaned_query = re.sub(r'^\d+\.\s*', '', sub_query)
                    if cleaned_query:
                        queries.append(cleaned_query)
        
        return queries

