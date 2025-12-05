import os
import json
import re
import time
from typing import Dict, List, Any, Optional
import requests
from config import config


class LogAnalysisAgent:
    """
    Log分析Agent - 使用AI分析执行日志文件并生成综合报告
    """

    def __init__(self):
        self.llm_api_key = config.llm_api_key
        self.llm_base_url = config.llm_base_url
        self.llm_model = config.llm_model

    def call_llm(self, messages: List[Dict], max_retries: int = 3) -> Dict[str, Any]:
        """增强的LLM调用方法，包含重试机制和超时优化"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.llm_api_key}"
        }
        
        # 优化请求参数，减少token使用
        payload = {
            "model": self.llm_model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 4000,  # 限制输出长度
            "stream": False  # 确保完整响应
        }
        
        for attempt in range(max_retries):
            try:
                # 动态超时设置：根据内容长度调整
                base_timeout = 30
                content_length = len(str(messages))
                dynamic_timeout = min(120, base_timeout + (content_length // 1000))
                
                response = requests.post(
                    f"{self.llm_base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=dynamic_timeout
                )
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.Timeout:
                print(f"⚠️ 请求超时，第{attempt+1}次重试...")
                if attempt == max_retries - 1:
                    raise Exception(f"API调用超时，已重试{max_retries}次")
                time.sleep(2 ** attempt)  # 指数退避
                
            except requests.exceptions.RequestException as e:
                print(f"⚠️ 网络错误: {e}，第{attempt+1}次重试...")
                if attempt == max_retries - 1:
                    raise Exception(f"API调用失败: {e}")
                time.sleep(1)
        
        raise Exception("API调用失败，超过最大重试次数")

    def read_all_files(self, directory_path: str) -> Dict[str, str]:
        """读取指定目录下的所有文件（包括.do和.log文件）"""
        all_files = {}
        
        if not os.path.exists(directory_path):
            print(f"❌ 目录不存在: {directory_path}")
            return all_files
        
        print(f"📁 读取目录: {directory_path}")
        
        # 读取目录下的所有文件
        for filename in os.listdir(directory_path):
            file_path = os.path.join(directory_path, filename)
            
            # 只读取文件，不读取子目录
            if os.path.isfile(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    # 保留完整内容，不限制长度
                    all_files[filename] = content
                    print(f"✅ 读取文件: {filename} ({len(content)} 字符)")
                except Exception as e:
                    print(f"❌ 读取文件失败 {filename}: {e}")
                    all_files[filename] = f"读取失败: {str(e)}"
        
        print(f"📋 总共读取 {len(all_files)} 个文件")
        return all_files

    def read_log_files(self, session_dir: str) -> Dict[str, str]:
        """读取指定会话目录中的所有log文件"""
        log_dir = os.path.join(session_dir, "matlab-mcp-log")
        log_files = {}
        
        if not os.path.exists(log_dir):
            return log_files
        
        # 读取所有log文件
        for filename in os.listdir(log_dir):
            if filename.endswith('.log') or not filename.endswith('.m'):
                file_path = os.path.join(log_dir, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    # 只保留前5000字符以避免token限制
                    log_files[filename] = content[:5000]
                except Exception as e:
                    print(f"❌ 读取log文件失败 {filename}: {e}")
                    log_files[filename] = f"读取失败: {str(e)}"
        
        return log_files

    def read_result_files(self, session_dir: str) -> Dict[str, str]:
        """读取结果目录中的文件"""
        result_dir = os.path.join(session_dir, "matlab-mcp-result")
        result_files = {}
        
        if not os.path.exists(result_dir):
            return result_files
        
        # 读取CSV文件
        for filename in os.listdir(result_dir):
            if filename.endswith('.csv') or filename.endswith('.png') or filename.endswith('.jpg'):
                file_path = os.path.join(result_dir, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    result_files[filename] = content[:2000]  # 限制长度
                except Exception as e:
                    print(f"❌ 读取结果文件失败 {filename}: {e}")
        
        return result_files

    def analyze_logs_with_ai(self, log_files: Dict[str, str], result_files: Dict[str, str], 
                           user_queries: List[str], completed_steps: List[Dict]) -> str:
        """使用AI分析log文件并生成综合报告（优化版本：分块处理）"""
        print("🔄 开始增量分析log文件...")
        
        try:
            # 使用增量分析方法
            return self.analyze_logs_incrementally(log_files, result_files, user_queries, completed_steps)
        except Exception as e:
            print(f"❌ 增量分析失败，回退到批量分析: {str(e)}")
            # 如果增量分析失败，回退到原来的批量分析方法
            return self.analyze_logs_batch(log_files, result_files, user_queries, completed_steps)

    def analyze_logs_incrementally(self, log_files: Dict[str, str], result_files: Dict[str, str], 
                                 user_queries: List[str], completed_steps: List[Dict]) -> str:
        """增量分析log文件，避免一次性处理所有内容"""
        print("🔄 开始增量分析log文件...")
        
        # 存储每个文件的独立分析结果
        file_analyses = {}
        
        # 逐个分析log文件
        log_items = list(log_files.items())
        for i, (filename, content) in enumerate(log_items):
            print(f"📊 分析log文件 {i+1}/{len(log_items)}: {filename}")
            
            # 单个文件分析
            analysis = self.analyze_single_file(
                filename, content, 
                user_queries, 
                completed_steps,
                current_file_index=i,
                total_files=len(log_items)
            )
            file_analyses[filename] = analysis
            
            # 添加延迟避免API频率限制
            import time
            time.sleep(1)
        
        # 增量分析结果文件
        result_analyses = {}
        result_items = list(result_files.items())
        for i, (filename, content) in enumerate(result_items):
            print(f"📊 分析结果文件 {i+1}/{len(result_items)}: {filename}")
            analysis = self.analyze_single_result_file(filename, content)
            result_analyses[filename] = analysis
            time.sleep(1)
        
        # 生成综合报告
        final_report = self.synthesize_analyses(file_analyses, result_analyses, user_queries)
        return final_report

    def analyze_single_file(self, filename: str, content: str, user_queries: List[str],
                          completed_steps: List[Dict], current_file_index: int, total_files: int) -> str:
        """分析单个log文件"""
        # 提取关键信息（限制内容长度）
        key_content = self.extract_key_lines(content)
        if len(key_content) > 1500:
            key_content = key_content[:1500] + "...[截断]"
        
        system_prompt = """你是一个数据分析专家。请分析单个MATLAB log文件的关键内容，提取重要统计信息和执行结果。"""
        
        user_prompt = f"""请分析以下log文件的部分内容（文件 {current_file_index+1}/{total_files} - {filename}）：

文件内容摘要：
{key_content}

当前分析任务：{user_queries[-1] if user_queries else '通用分析'}

请提供：
1. 文件主要内容和执行命令
2. 关键统计发现（如均值、回归结果等）
3. 任何错误或警告信息
4. 与整体分析任务的相关性

保持分析简洁专业，控制在300字以内。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            response = self.call_llm(messages)
            return response['choices'][0]['message']['content']
        except Exception as e:
            return f"分析失败: {str(e)}"

    def analyze_single_result_file(self, filename: str, content: str) -> str:
        """分析单个结果文件"""
        # 限制内容长度
        if len(content) > 1000:
            content = content[:1000] + "...[截断]"
        
        system_prompt = """你是一个数据分析专家。请分析单个结果文件的内容，提取关键数据发现。"""
        
        user_prompt = f"""请分析以下结果文件的内容（{filename}）：

文件内容：
{content}

请提供：
1. 文件主要内容和格式
2. 关键数据发现
3. 数据质量评估

保持分析简洁专业，控制在200字以内。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            response = self.call_llm(messages)
            return response['choices'][0]['message']['content']
        except Exception as e:
            return f"分析失败: {str(e)}"

    def synthesize_analyses(self, file_analyses: Dict, result_analyses: Dict, 
                          user_queries: List[str]) -> str:
        """综合各文件分析结果生成最终报告"""
        system_prompt = """你是一个高级数据分析专家。请基于多个文件的独立分析结果，生成一份综合报告。"""
        
        # 准备汇总信息
        analyses_summary = "各文件分析结果汇总：\n\n"
        for filename, analysis in file_analyses.items():
            analyses_summary += f"=== {filename} ===\n{analysis}\n\n"
        
        user_prompt = f"""基于以下各文件的独立分析结果，生成一份完整的数据分析报告：

原始分析任务：{user_queries}

各文件分析结果：
{analyses_summary}

请整合以上分析，提供：
1. 整体分析流程总结
2. 关键统计发现汇总
3. 数据质量评估
4. 结论与建议

确保报告专业、连贯，突出最重要的发现。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            response = self.call_llm(messages)
            return response['choices'][0]['message']['content']
        except Exception as e:
            # 降级方案：生成基础汇总报告
            return self.generate_fallback_report(file_analyses, result_analyses, user_queries)

    def generate_fallback_report(self, file_analyses: Dict, result_analyses: Dict, 
                               user_queries: List[str]) -> str:
        """生成降级报告（当综合分析失败时）"""
        import datetime
        
        report = f"""# 📊 数据分析综合报告（降级版）

## 📋 报告信息
- **生成时间**: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **分析任务**: {', '.join(user_queries)}
- **分析文件数量**: {len(file_analyses)} 个log文件，{len(result_analyses)} 个结果文件

## 🔍 各文件分析结果

### Log文件分析
"""
        
        for filename, analysis in file_analyses.items():
            report += f"\n**{filename}**:\n{analysis[:300]}...\n"
        
        report += f"\n### 结果文件分析\n"
        for filename, analysis in result_analyses.items():
            report += f"\n**{filename}**:\n{analysis[:200]}...\n"
        
        report += f"""
## 💡 说明
由于综合分析服务暂时不可用，此报告基于各文件的独立分析结果生成。
建议检查网络连接后重新生成完整的综合报告。
"""
        
        return report

    def analyze_logs_batch(self, log_files: Dict[str, str], result_files: Dict[str, str], 
                         user_queries: List[str], completed_steps: List[Dict]) -> str:
        """批量分析log文件（原方法，作为回退方案）"""
        print("⚠️ 使用批量分析方法（回退方案）...")
        
        # 准备所有文件内容（不限制长度，让AI阅读所有内容）
        all_files_content = ""
        
        # 添加log文件内容
        for filename, content in log_files.items():
            all_files_content += f"\n\n=== Log文件: {filename} ===\n"
            all_files_content += content  # 不限制长度，让AI阅读所有内容
        
        # 添加结果文件内容
        for filename, content in result_files.items():
            all_files_content += f"\n\n=== 结果文件: {filename} ===\n"
            all_files_content += content  # 不限制长度，让AI阅读所有内容
        
        # 准备步骤信息
        steps_summary = ""
        for i, step in enumerate(completed_steps):
            steps_summary += f"\n步骤 {i+1}: {step.get('action', '未知')}\n"
            steps_summary += f"思考: {step.get('thought', '无')}\n"
            steps_summary += f"结果: {step.get('result', '无')}\n"
        
        # 构建AI提示词
        system_prompt = """你是一个专业的数据分析专家。请基于以下MATLAB执行日志、结果文件和执行步骤，生成一份综合的数据分析报告。

报告要求：
1. 执行过程总结 - 简要描述整个分析流程
2. 关键发现 - 从log文件中提取的重要统计结果和发现
3. 数据分析结果 - 基于结果文件总结主要分析结果
4. 模型建立与验证 - 如果有统计模型，总结模型结果和验证
5. 结论与建议 - 基于所有分析给出综合结论和实际建议

请使用专业、清晰的语言，确保报告易于理解。"""

        user_prompt = f"""请基于以下所有文件内容生成综合数据分析报告：

用户分析任务：
{user_queries}

执行步骤概览：
{steps_summary}

所有文件内容：
{all_files_content}

请生成一份完整、专业的最终分析报告。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        try:
            response = self.call_llm(messages)
            report = response['choices'][0]['message']['content']
            return report
        except Exception as e:
            print(f"❌ AI分析失败: {str(e)}")
            # 如果AI分析失败，生成一个基本的报告
            return self.generate_basic_report(log_files, result_files, user_queries, completed_steps, all_files_content, "")

    def extract_key_lines(self, log_content: str) -> str:
        """从log文件中提取关键信息行"""
        key_lines = []
        lines = log_content.split('\n')
        
        # 定义关键模式
        key_patterns = [
            r'^\s*\.\s+',  # 命令
            r'Number of obs',  # 观测数量
            r'R-squared',  # R方
            r'Coefficient',  # 系数
            r'P>|t|',  # P值
            r'Mean',  # 均值
            r'Std\. dev',  # 标准差
            r'Min',  # 最小值
            r'Max',  # 最大值
            r'F\(.*\)',  # F统计量
            r'Prob > F',  # F检验P值
            r'graph export',  # 图表导出
            r'histogram',  # 直方图
            r'twoway',  # 双变量图
            r'regress',  # 回归
            r'summarize',  # 描述统计
            r'tabstat',  # 表格统计,
        ]
        
        for line in lines:
            # 跳过空行和纯输出行
            if not line.strip() or line.strip().startswith('---'):
                continue
            
            # 检查是否包含关键信息
            for pattern in key_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    key_lines.append(line.strip())
                    break
        
        return '\n'.join(key_lines[:50])  # 限制行数

    def extract_key_information(self, log_content: str) -> Dict[str, Any]:
        """从log内容中提取关键统计信息"""
        key_info = {
            "command_count": 0,
            "statistical_results": [],
            "errors_warnings": [],
            "key_metrics": {}
        }
        
        lines = log_content.split('\n')
        command_patterns = [
            r'^\s*\.\s+(regress|summarize|tabulate|test|correlate)',
            r'R-squared\s*=\s*([\d.]+)',
            r'Number of obs\s*=\s*(\d+)',
            r'Prob\s*>\s*[Fft]\s*=\s*([\d.]+)',
            r'Mean\s*=\s*([\d.-]+)',
            r'Std\. dev\.\s*=\s*([\d.]+)'
        ]
        
        for line in lines:
            # 统计命令执行
            if re.search(r'^\s*\.\s+\w+', line):
                key_info["command_count"] += 1
                
            # 提取关键统计量
            for pattern in command_patterns[1:]:
                match = re.search(pattern, line)
                if match:
                    metric_name = self._get_metric_name(pattern)
                    key_info["key_metrics"][metric_name] = match.group(1)
                    key_info["statistical_results"].append(line.strip())
                    
            # 提取错误和警告
            if re.search(r'(error|warning|note):', line, re.IGNORECASE):
                key_info["errors_warnings"].append(line.strip())
        
        return key_info

    def _get_metric_name(self, pattern: str) -> str:
        """根据正则表达式模式获取指标名称"""
        if 'R-squared' in pattern:
            return 'r_squared'
        elif 'Number of obs' in pattern:
            return 'num_obs'
        elif 'Prob' in pattern:
            return 'p_value'
        elif 'Mean' in pattern:
            return 'mean'
        elif r'Std\. dev' in pattern:
            return 'std_dev'
        else:
            return 'unknown_metric'

    def generate_basic_report(self, log_files: Dict[str, str], result_files: Dict[str, str], 
                            user_queries: List[str], completed_steps: List[Dict],
                            log_summary: str, result_summary: str) -> str:
        """生成基本报告（当AI不可用时）"""
        import datetime
        
        # 构建基本报告
        basic_report = f"""# 📊 数据分析综合报告（基础版）

## 📋 报告信息
- **生成时间**: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **分析任务**: {', '.join(user_queries)}
- **已完成步骤**: {len(completed_steps)} 个
- **Log文件数量**: {len(log_files)} 个
- **结果文件数量**: {len(result_files)} 个

## 🔍 分析概述

### 执行流程
本次数据分析包含以下主要步骤：
"""
        
        # 添加步骤信息
        for i, step in enumerate(completed_steps):
            basic_report += f"- **步骤 {i+1}**: {step.get('action', '未知操作')}\n"
            basic_report += f"  - 思考: {step.get('thought', '无')}\n"
            basic_report += f"  - 结果: {step.get('result', '无')}\n\n"
        
        # 添加所有文件内容
        basic_report += f"\n## 📁 所有文件内容\n\n"
        
        # 添加log文件内容
        if log_files:
            basic_report += f"### Log文件内容 ({len(log_files)}个)\n\n"
            for filename, content in log_files.items():
                basic_report += f"#### {filename}\n"
                basic_report += f"```\n{content[:2000]}{'...' if len(content) > 2000 else ''}\n```\n\n"
        
        # 添加结果文件内容
        if result_files:
            basic_report += f"### 结果文件内容 ({len(result_files)}个)\n\n"
            for filename, content in result_files.items():
                basic_report += f"#### {filename}\n"
                basic_report += f"```\n{content[:2000]}{'...' if len(content) > 2000 else ''}\n```\n\n"
        
        # 添加统计信息
        if log_summary:
            stats_info = self.extract_statistical_info(log_summary)
            if stats_info:
                basic_report += "## 📊 关键统计发现\n\n"
                basic_report += stats_info
        
        # 添加文件清单
        basic_report += f"\n## 📋 文件清单\n\n"
        basic_report += f"### Log文件 ({len(log_files)}个)\n"
        for filename in log_files.keys():
            file_size = len(log_files[filename]) if filename in log_files else 0
            basic_report += f"- {filename} ({file_size} 字符)\n"
        
        basic_report += f"\n### 结果文件 ({len(result_files)}个)\n"
        for filename in result_files.keys():
            file_size = len(result_files[filename]) if filename in result_files else 0
            basic_report += f"- {filename} ({file_size} 字符)\n"
        
        # 添加说明
        basic_report += f"""
## 💡 说明
此报告为基础版，包含所有文件的内容和基本信息。
如需更深入的分析，请检查网络连接后重新生成AI分析报告。
"""
        
        return basic_report

    def extract_statistical_info(self, log_summary: str) -> str:
        """从log摘要中提取统计信息"""
        stats_info = ""
        
        # 提取观测数量
        obs_match = re.search(r'Number of obs\s*=\s*(\d+)', log_summary)
        if obs_match:
            stats_info += f"- **观测数量**: {obs_match.group(1)}\n"
        
        # 提取R方
        r2_match = re.search(r'R-squared\s*=\s*([\d.]+)', log_summary)
        if r2_match:
            stats_info += f"- **R方**: {r2_match.group(1)}\n"
        
        # 提取均值信息
        mean_matches = re.findall(r'Mean\s*=\s*([\d.]+)', log_summary)
        if mean_matches:
            stats_info += f"- **均值统计**: 发现 {len(mean_matches)} 个均值计算\n"
        
        # 提取标准差信息
        std_matches = re.findall(r'Std\. dev\s*=\s*([\d.]+)', log_summary)
        if std_matches:
            stats_info += f"- **标准差统计**: 发现 {len(std_matches)} 个标准差计算\n"
        
        # 提取回归分析
        regress_matches = re.findall(r'regress\s+(\w+)', log_summary, re.IGNORECASE)
        if regress_matches:
            stats_info += f"- **回归分析**: 执行了 {len(regress_matches)} 个回归模型\n"
        
        # 提取图表生成
        graph_matches = re.findall(r'(histogram|twoway|graph)', log_summary, re.IGNORECASE)
        if graph_matches:
            stats_info += f"- **图表生成**: 创建了 {len(graph_matches)} 个图表\n"
        
        return stats_info

    def analyze_directory_files(self, directory_path: str, user_queries: List[str], 
                              completed_steps: List[Dict]) -> Dict[str, Any]:
        """分析指定目录下的所有文件（包括.do和.log文件）"""
        print(f"📊 开始分析目录: {directory_path}")
        
        # 读取目录下的所有文件
        all_files = self.read_all_files(directory_path)
        print(f"📋 读取到 {len(all_files)} 个文件")
        
        if not all_files:
            return {
                "report_content": "❌ 目录中没有找到任何文件",
                "report_file": "",
                "files_count": 0,
                "files": []
            }
        
        # 使用AI分析所有文件
        print("🤖 使用AI分析所有文件...")
        
        # 准备所有文件内容
        all_files_content = ""
        for filename, content in all_files.items():
            all_files_content += f"\n\n=== 文件: {filename} ===\n"
            all_files_content += content
        
        # 准备步骤信息
        steps_summary = ""
        for i, step in enumerate(completed_steps):
            steps_summary += f"\n步骤 {i+1}: {step.get('action', '未知')}\n"
            steps_summary += f"思考: {step.get('thought', '无')}\n"
            steps_summary += f"结果: {step.get('result', '无')}\n"
        
        # 构建AI提示词
        system_prompt = """你是一个专业的数据分析专家。请基于以下MATLAB执行文件（.m文件）和日志文件（.log文件），生成一份综合的数据分析报告。

报告要求：
1. 执行过程总结 - 简要描述整个分析流程
2. 关键发现 - 从log文件中提取的重要统计结果和发现
3. 代码分析 - 分析.m文件中的MATLAB代码逻辑
4. 数据分析结果 - 总结主要分析结果
5. 结论与建议 - 基于所有分析给出综合结论和实际建议

请使用专业、清晰的语言，确保报告易于理解。"""

        user_prompt = f"""请基于以下所有文件内容生成综合数据分析报告：

用户分析任务：
{user_queries}

执行步骤概览：
{steps_summary}

所有文件内容：
{all_files_content}

请生成一份完整、专业的最终分析报告。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        try:
            response = self.call_llm(messages)
            ai_report = response['choices'][0]['message']['content']
            
            # 生成报告文件
            report_file = self.save_directory_report(directory_path, ai_report, all_files)
            
            return {
                "report_content": ai_report,
                "report_file": report_file,
                "files_count": len(all_files),
                "files": list(all_files.keys())
            }
            
        except Exception as e:
            print(f"❌ AI分析失败: {str(e)}")
            # 如果AI分析失败，生成一个基本的报告
            basic_report = self.generate_basic_report(
                log_files=all_files,
                result_files={},
                user_queries=user_queries,
                completed_steps=completed_steps,
                log_summary=all_files_content,
                result_summary=""
            )
            
            # 保存基础报告
            report_file = self.save_directory_report(directory_path, basic_report, all_files)
            
            return {
                "report_content": basic_report,
                "report_file": report_file,
                "files_count": len(all_files),
                "files": list(all_files.keys())
            }

    def save_directory_report(self, directory_path: str, report_content: str, 
                            all_files: Dict[str, str]) -> str:
        """保存目录分析报告到文件"""
        import datetime
        
        # 在目录的父目录中创建报告文件
        parent_dir = os.path.dirname(directory_path)
        report_dir = os.path.join(parent_dir, "matlab-mcp-result")
        os.makedirs(report_dir, exist_ok=True)
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(report_dir, f"directory_analysis_report_{timestamp}.md")
        
        # 构建完整的报告内容
        full_report = f"""# 📊 目录文件分析报告

## 📋 报告信息
- **生成时间**: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **分析目录**: {directory_path}
- **文件数量**: {len(all_files)} 个

## 🔍 AI分析报告

{report_content}

## 📁 分析文件清单

### 所有文件 ({len(all_files)}个)
"""
        
        for filename in all_files.keys():
            file_size = len(all_files[filename]) if filename in all_files else 0
            full_report += f"- {filename} ({file_size} 字符)\n"
        
        # 写入文件
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(full_report)
        
        print(f"📝 目录分析报告已保存: {report_file}")
        return report_file

    def generate_comprehensive_report(self, session_dir: str, user_queries: List[str], 
                                   completed_steps: List[Dict]) -> Dict[str, Any]:
        """生成综合报告"""
        print(f"📊 开始生成综合报告，分析目录: {session_dir}")
        
        # 读取log文件
        log_files = self.read_log_files(session_dir)
        print(f"📋 读取到 {len(log_files)} 个log文件")
        
        # 读取结果文件
        result_files = self.read_result_files(session_dir)
        print(f"📊 读取到 {len(result_files)} 个结果文件")
        
        # 使用AI分析
        print("🤖 使用AI分析log文件和结果...")
        ai_report = self.analyze_logs_with_ai(log_files, result_files, user_queries, completed_steps)
        
        # 生成报告文件
        report_file = self.save_comprehensive_report(session_dir, ai_report, log_files, result_files)
        
        return {
            "report_content": ai_report,
            "report_file": report_file,
            "log_files_count": len(log_files),
            "result_files_count": len(result_files),
            "log_files": list(log_files.keys()),
            "result_files": list(result_files.keys())
        }

    def save_comprehensive_report(self, session_dir: str, report_content: str, 
                                log_files: Dict[str, str], result_files: Dict[str, str]) -> str:
        """保存综合报告到文件"""
        import datetime
        
        report_dir = os.path.join(session_dir, "matlab-mcp-result")
        os.makedirs(report_dir, exist_ok=True)
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(report_dir, f"comprehensive_report_{timestamp}.md")
        
        # 构建完整的报告内容
        full_report = f"""# 📊 综合数据分析报告

## 📋 报告信息
- **生成时间**: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **分析目录**: {session_dir}
- **Log文件数量**: {len(log_files)}
- **结果文件数量**: {len(result_files)}

## 🔍 AI分析报告

{report_content}

## 📁 分析文件清单

### Log文件 ({len(log_files)}个)
"""
        
        for filename in log_files.keys():
            full_report += f"- {filename}\n"
        
        full_report += f"\n### 结果文件 ({len(result_files)}个)\n"
        for filename in result_files.keys():
            full_report += f"- {filename}\n"
        
        # 写入文件
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(full_report)
        
        print(f"📝 综合报告已保存: {report_file}")
        return report_file
