"""
外部数据分析代理 - 主控制器类

整合所有模块化组件，提供完整的外部数据分析工作流：
- 多指令解析和执行
- 分步和自动执行模式
- 数据加载和预处理
- AI驱动的分析建议
- 报告生成和会话管理
"""

import time
import os
from typing import Dict, List, Any, Optional, Tuple

from Agents.base_agent import BaseAgent
from Agents.data_loader import DataLoader
from Agents.llm_client import LLMClient
from Agents.tool_executor import ToolExecutor
from Agents.session_manager import SessionManager
from Agents.report_generator import ReportGenerator
from config import config


class ExternalDataAnalysisAgent(BaseAgent):
    """
    外部数据分析代理 - 支持多指令、分步执行和自动分析
    
    核心功能：
    1. 多指令解析：支持换行、分号分隔的多个分析指令
    2. 分步执行：支持手动控制每个分析步骤
    3. 自动执行：AI自动完成所有分析步骤
    4. 会话管理：隔离不同用户的分析环境
    5. 报告生成：自动生成完整的分析报告
    """

    def __init__(self):
        """初始化外部数据分析代理"""
        super().__init__()
        
        # 初始化各个功能模块
        self.data_loader = DataLoader()          # 数据加载器
        self.llm_client = LLMClient()            # LLM客户端
        self.tool_executor = ToolExecutor()      # 工具执行器
        self.session_manager = SessionManager()  # 会话管理器
        self.report_generator = ReportGenerator() # 报告生成器
        
        # 多指令执行相关属性
        self.user_queries = []      # 解析后的多个指令列表
        self.current_step = 0       # 当前执行的步骤索引（从0开始）
        self.total_steps = 0        # 总步骤数
        self.step_mode = False      # 是否分步执行模式
        self.auto_mode = False      # 是否自动执行所有步骤
        self.current_session_dir = None  # 当前会话目录路径
        self.step_status = {}       # 步骤状态字典：success, error, pending

    def analyze_external_data(self, file_path: str, user_query: str, step_mode: bool = False, 
                            current_step: int = 0, auto_mode: bool = False, session_dir: str = None) -> str:
        """
        执行外部数据分析工作流（支持多指令和分步执行）
        
        Args:
            file_path (str): 数据文件路径
            user_query (str): 用户分析指令（支持多指令）
            step_mode (bool): 是否分步执行模式
            current_step (int): 当前步骤索引
            auto_mode (bool): 是否自动执行所有步骤
            session_dir (str, optional): 会话目录路径
            
        Returns:
            str: 分析结果字符串
        """
        # 设置执行模式
        self.step_mode = step_mode
        self.auto_mode = auto_mode
        
        # 解析多指令
        self.user_queries = self.parse_multiple_queries(user_query)
        self.total_steps = len(self.user_queries)
        
        if self.total_steps == 0:
            return "❌ 没有找到有效的分析指令"
        
        print(f"📋 解析到 {self.total_steps} 个分析指令:")
        for i, query in enumerate(self.user_queries):
            print(f"  {i+1}. {query}")
        
        # 设置当前步骤索引
        if current_step < 0 or current_step >= self.total_steps:
            self.current_step = 0
        else:
            self.current_step = current_step
        
        # 执行当前步骤
        return self.execute_current_step(file_path, session_dir)

    def execute_current_step(self, file_path: str, session_dir: str = None) -> str:
        """执行当前步骤的分析（修复版本）"""
        # 首先检查步骤索引是否有效
        if self.current_step < 0 or self.current_step >= self.total_steps:
            return f"❌ 步骤索引无效: {self.current_step}，有效范围: 0-{self.total_steps-1}"
        
        current_query = self.user_queries[self.current_step]
        current_step_number = self.current_step + 1  # 显示给用户的步骤编号（从1开始）
        print(f"\n🎯 执行步骤 {current_step_number}/{self.total_steps}: {current_query}")
        
        # 确保数据文件路径正确
        if not os.path.exists(file_path):
            return f"❌ 数据文件不存在: {file_path}"
        
        # 调用原有的分析逻辑
        result = self._analyze_external_data_single(file_path, current_query, session_dir)
        
        # 检测步骤是否成功
        is_success = self._is_step_successful(result)
        
        # 记录步骤状态
        self.step_status[self.current_step] = {
            'status': 'success' if is_success else 'error',
            'result': result,
            'query': current_query
        }
        
        # 如果是最后一步且成功，生成最终报告
        if is_success and self.current_step == self.total_steps - 1:
            final_report = self._generate_final_report()
            if final_report and not final_report.startswith("❌"):
                result += f"\n\n📊 最终分析报告:\n{final_report}"
        
        # 返回包含步骤状态信息的格式化结果
        step_status_indicator = "✅" if is_success else "❌"
        result = f"{step_status_indicator} 步骤 {current_step_number}/{self.total_steps} 完成\n\n{result}"
        
        return result

    def _analyze_external_data_single(self, file_path: str, user_query: str, session_dir: str = None) -> str:
        """执行单个指令的分析（修复版本）"""
        print(f"🔍 [AGENT DEBUG] 开始 _analyze_external_data_single, file_path: {file_path}, 当前步骤: {self.current_step}")
        
        # 使用传入的会话目录，或者创建新的
        if session_dir:
            self.session_manager.set_current_session_dir(session_dir)
            self.current_session_dir = session_dir
            print(f"🔍 [AGENT DEBUG] 使用传入的会话目录: {session_dir}")
        elif not self.session_manager.get_current_session_dir():
            print(f"🔍 [AGENT DEBUG] 创建新的会话目录")
            self.session_manager.create_session_directory(file_path)
            self.current_session_dir = self.session_manager.get_current_session_dir()
            print(f"🔍 [AGENT DEBUG] 新会话目录: {self.current_session_dir}")
        
        print(f"🔍 [AGENT DEBUG] 初始化MCP连接，会话目录: {self.current_session_dir}")
        if not self.tool_executor.initialize_mcp(self.current_session_dir):
            print(f"❌ [AGENT DEBUG] MCP服务初始化失败")
            return "❌ 无法启动 MCP 服务，请检查配置"
        print(f"✅ [AGENT DEBUG] MCP服务初始化成功")

        try:
            # 加载外部数据（只在第一次执行时加载）
            if self.current_step == 0 and self.data_loader.loaded_data is None:
                print(f"📊 正在加载数据文件: {file_path}")
                success, load_result = self.data_loader.load_external_data(file_path)
                if not success:
                    return f"❌ 数据加载失败: {load_result}"
                print(f"✅ {load_result}")
            elif self.current_step > 0 and self.data_loader.loaded_data is None:
                # 如果不是第一步但数据未加载，需要找到原始数据文件
                # 首先检查是否有保存的原始文件路径
                if hasattr(self.data_loader, 'original_file_path') and self.data_loader.original_file_path:
                    original_file = self.data_loader.original_file_path
                else:
                    # 尝试从会话目录推断原始文件
                    session_dir = self.session_manager.get_current_session_dir()
                    if session_dir:
                        # 查找uploads目录中的原始文件
                        uploads_dir = os.path.join(os.path.dirname(os.path.dirname(session_dir)), "uploads")
                        session_id = os.path.basename(session_dir)
                        original_file = os.path.join(uploads_dir, session_id, "工作簿1.xlsx")
                    else:
                        original_file = file_path  # 回退到传入的文件路径
                
                print(f"📊 重新加载原始数据文件: {original_file}")
                success, load_result = self.data_loader.load_external_data(original_file)
                if not success:
                    return f"❌ 数据加载失败: {load_result}"
                print(f"✅ {load_result}")
            
            # 获取数据样本和梗概
            data_sample = self.data_loader.get_data_sample_for_ai(n_rows=10)
            data_summary = self.data_loader.get_data_summary_for_ai()
            
            print("📋 数据梗概信息已生成")

            # 构建列名映射字典
            column_mapping = {}
            if hasattr(self.data_loader, 'loaded_data') and self.data_loader.loaded_data is not None:
                # 从数据加载器中获取列名映射
                for i, col in enumerate(self.data_loader.loaded_data.columns):
                    matlab_var_name = f"col_{i+1}"
                    column_mapping[str(col)] = matlab_var_name
                print(f"📋 列名映射字典已构建，包含 {len(column_mapping)} 个映射")
            
            # 初始化对话
            messages = [
                {"role": "system", "content": self.llm_client.create_external_data_system_prompt(
                    data_sample, data_summary, self.session_manager.get_current_session_dir(), column_mapping)},
                {"role": "user", "content": user_query}
            ]

            iteration = 0
            final_answer = None

            print(f"\n🎯 开始增量分析: {user_query}")
            print("=" * 60)

            while iteration < config.max_iterations and final_answer is None:
                iteration += 1
                print(f"\n🔄 第 {iteration} 次迭代...")

                # 调用 LLM
                llm_response = self.llm_client.call_llm(messages)
                assistant_message = llm_response['choices'][0]['message']['content']
                print(f"🤖 LLM 响应:\n{assistant_message}")

                # 解析工具调用
                action, action_input, thought = self.parse_tool_call(assistant_message)

                # 检查是否完成
                if "FINAL_ANSWER:" in assistant_message:
                    final_answer = assistant_message.split("FINAL_ANSWER:")[-1].strip()
                    break

                # 执行工具调用
                if action and action_input:
                    print(f"🛠️ 执行工具: {action}, 参数: {action_input}")
                    
                    if action == "write_dofile":
                        self.tool_executor.current_dofile_path = None
                    
                    tool_result = self.tool_executor.execute_tool(action, action_input)
                    
                    if action == "write_dofile" and "Error" not in tool_result:
                        self.tool_executor.current_dofile_path = tool_result
                    
                    print(f"📊 工具结果:\n{tool_result[:500]}...")

                    # 更新对话历史
                    messages.append({"role": "assistant", "content": assistant_message})
                    messages.append({"role": "user", "content": f"工具执行结果:\n{tool_result}"})

                    # 记录步骤
                    self.completed_steps.append({
                        "action": action,
                        "input": action_input,
                        "result": tool_result,
                        "thought": thought
                    })
                    
                    if action == "matlab_execute":
                        print(f"✅ 步骤 {iteration} 执行完成")
                        if "status" in tool_result and "complete" in tool_result:
                            print("🎉 代码执行成功！")
                else:
                    print("⚠️  无法解析工具调用，重新尝试...")
                    messages.append({"role": "assistant", "content": assistant_message})
                    messages.append({"role": "user", "content": "请按照要求的格式响应：THOUGHT, ACTION, ACTION_INPUT"})

                time.sleep(1)

            # 只在最后一步清理MCP服务
            is_last_step = (self.current_step == self.total_steps - 1)
            if is_last_step:
                self.tool_executor.stop_server()
                print("🔚 最后一步完成，MCP服务已停止")

            if final_answer:
                # 生成报告
                report_file = self.report_generator.generate_experiment_report(
                    data_summary, final_answer, user_query, self.completed_steps,
                    self.session_manager.get_current_session_dir(), self.total_steps, self.current_step
                )
                
                # 构建结果
                result_parts = []
                
                if is_last_step:
                    # 最后一步：生成完整报告
                    result_parts.append(f"🎉 所有分析步骤完成！")
                    result_parts.append(f"📊 数据梗概:\n{data_summary}")
                    if self.completed_steps:
                        result_parts.append(f"📋 执行步骤总结:\n" + "\n".join([
                            f"{i + 1}. {step['action']}: {step['thought']}"
                            for i, step in enumerate(self.completed_steps)
                        ]))
                    result_parts.append(f"💡 最终分析结果:\n{final_answer}")
                    result_parts.append(f"📝 完整实验报告已保存到: {report_file}")
                else:
                    # 中间步骤：生成临时结果
                    result_parts.append(f"💡 当前步骤分析结果:\n{final_answer}")
                    result_parts.append(f"📝 临时报告已保存到: {report_file}")
                    
                return "\n\n".join(result_parts)
            else:
                error_result = f"❌ 步骤 {self.current_step+1}/{self.total_steps} 达到最大迭代次数仍未完成。"
                error_result += f"\n\n📊 数据梗概:\n{data_summary}"
                if self.completed_steps:
                    error_result += f"\n\n📋 已完成步骤:\n" + "\n".join([
                        f"{i + 1}. {step['action']}: {step['thought']}"
                        for i, step in enumerate(self.completed_steps)
                    ])
                return error_result

        except Exception as e:
            try:
                if hasattr(self, 'tool_executor') and self.tool_executor:
                    self.tool_executor.stop_server()
            except:
                pass
            return f"❌ 分析过程中出现错误: {str(e)}"

    def has_more_steps(self) -> bool:
        """检查是否还有更多步骤需要执行（修复版本）"""
        # 当前步骤从0开始计数，所以当 current_step < total_steps - 1 时还有更多步骤
        return self.current_step < self.total_steps - 1

    def get_next_step_description(self) -> str:
        """获取下一步的描述"""
        if self.has_more_steps():
            return self.user_queries[self.current_step + 1]
        return "所有步骤已完成"

    def continue_analysis(self) -> str:
        """继续执行下一步分析（修复版本）"""
        # 检查是否还有更多步骤
        if not self.has_more_steps():
            return "✅ 所有步骤已完成，无需继续执行"
        
        # 在执行下一步之前更新步骤索引
        self.current_step += 1
        
        # 检查步骤索引是否超出范围（修复索引越界问题）
        if self.current_step >= self.total_steps:
            # 如果已经完成所有步骤，生成最终总结
            final_summary = self._generate_final_summary()
            return f"✅ 所有步骤已完成\n\n{final_summary}"
        
        print(f"🔄 继续执行步骤 {self.current_step + 1}/{self.total_steps}")
        
        # 确保 data_loader 有数据文件路径
        if not hasattr(self.data_loader, 'data_file_path') or not self.data_loader.data_file_path:
            # 如果没有数据文件路径，需要重新设置
            return "❌ 无法继续分析：数据文件路径丢失"
        
        return self.execute_current_step(self.data_loader.data_file_path)

    def get_data_preview(self, file_path: str, session_dir: str = None) -> Dict[str, Any]:
        """获取数据预览信息"""
        return self.data_loader.get_data_preview(file_path, session_dir)

    def _is_step_successful(self, result: str) -> bool:
        """检测步骤是否成功执行"""
        # 首先检查结果开头是否包含错误标识（优先级最高）
        if result.startswith("❌"):
            return False
        
        # 检查结果中是否包含错误标识
        error_indicators = [
            "❌", "错误", "失败", "Error", "error", "无法", "异常执行", "prematurely"
        ]
        
        for indicator in error_indicators:
            if indicator in result:
                return False
        
        # 检查结果开头是否包含成功标识
        if result.startswith("✅"):
            return True
        
        # 检查是否包含成功标识
        success_indicators = [
            "✅", "成功", "完成", "Success", "success", "已保存", "已生成"
        ]
        
        for indicator in success_indicators:
            if indicator in result:
                return True
        
        # 如果没有明确的成功标识，但也没有错误标识，则认为是成功的
        return True

    def reanalyze_current_step(self, file_path: str) -> str:
        """重新分析当前步骤"""
        if self.current_step >= self.total_steps:
            return "✅ 所有步骤已完成"
        
        current_query = self.user_queries[self.current_step]
        current_step_number = self.current_step + 1
        print(f"\n🔄 重新执行步骤 {current_step_number}/{self.total_steps}: {current_query}")
        
        # 重置当前步骤的状态
        if self.current_step in self.step_status:
            self.step_status[self.current_step]['status'] = 'pending'
        
        # 重新执行当前步骤
        result = self._analyze_external_data_single(file_path, current_query)
        
        # 检测步骤是否成功
        is_success = self._is_step_successful(result)
        
        # 更新步骤状态
        self.step_status[self.current_step] = {
            'status': 'success' if is_success else 'error',
            'result': result,
            'query': current_query
        }
        
        # 返回结果
        if is_success:
            return f"✅ 步骤 {current_step_number}/{self.total_steps} 重新执行成功！\n\n{result}"
        else:
            return f"❌ 步骤 {current_step_number}/{self.total_steps} 重新执行失败！\n\n{result}"

    def get_step_status(self, step_index: int = None) -> Dict[str, Any]:
        """获取步骤状态"""
        if step_index is None:
            step_index = self.current_step
        
        if step_index in self.step_status:
            return self.step_status[step_index]
        else:
            return {'status': 'pending', 'result': '', 'query': ''}

    def can_continue_to_next_step(self) -> bool:
        """检查是否可以继续执行下一步"""
        # 检查是否还有更多步骤
        if not self.has_more_steps():
            return False
        
        # 如果当前步骤是第一个步骤，则可以继续
        if self.current_step == 0:
            return True
        
        # 检查当前步骤的状态
        if self.current_step in self.step_status:
            return self.step_status[self.current_step]['status'] == 'success'
        
        return False

    def _generate_final_report(self) -> str:
        """生成最终报告"""
        try:
            if self.data_loader.loaded_data is None:
                return "❌ 无法生成最终报告：数据未加载"
            
            data_summary = self.data_loader.get_data_summary_for_ai()
            
            # 收集所有步骤的结果
            all_results = []
            for step_idx in range(self.total_steps):
                if step_idx in self.step_status:
                    step_info = self.step_status[step_idx]
                    all_results.append(f"步骤 {step_idx + 1}: {step_info['query']}\n结果: {step_info['result']}")
            
            final_report = self.report_generator.generate_comprehensive_report(
                data_summary, all_results, self.user_queries, self.completed_steps,
                self.session_manager.get_current_session_dir()
            )
            
            return f"📊 综合分析报告已生成: {final_report}"
        except Exception as e:
            return f"❌ 生成最终报告时出错: {str(e)}"

    def _generate_final_summary(self) -> str:
        """生成最终总结"""
        try:
            summary_parts = ["📊 分析完成总结:"]
            summary_parts.append(f"{self.total_steps} 个步骤全部执行完成")
            
            success_count = sum(1 for status in self.step_status.values() if status['status'] == 'success')
            summary_parts.append(f"✅ 成功步骤: {success_count}/{self.total_steps}")
            
            if success_count < self.total_steps:
                error_steps = [idx+1 for idx, status in self.step_status.items() if status['status'] == 'error']
                summary_parts.append(f"❌ 失败步骤: {error_steps}")
            
            return "\n".join(summary_parts)
        except Exception as e:
            return f"分析总结生成失败: {str(e)}"

    def generate_analysis_details(self) -> Dict[str, Any]:
        """生成分析详情数据"""
        return self.report_generator.generate_analysis_details(
            self.total_steps,
            self.current_step,
            self.user_queries,
            self.completed_steps
        )


def main():
    """主函数"""
    # 检查环境变量
    if not os.getenv("LLM_API_KEY"):
        print("❌ 请设置 LLM_API_KEY 环境变量")
        return

    # 创建外部数据 Agent
    agent = ExternalDataAnalysisAgent()

    print("=" * 60)
    print("🤖 外部数据分析 Agent")
    print("=" * 60)

    file_path = '/Users/xiaokeyin/Downloads/agent/uslifeexp.dta'
    
    if not os.path.exists(file_path):
        print(f"❌ 数据文件 {file_path} 不存在")
        return

    user_queries = [
        f"请对数据集 {file_path} 进行描述性统计分析，数据清洗与处理",
        "根据分析结果尝试建立统计模型",
        "检查模型是否满足统计假设（如残差的正态性、异方差等）",
        "结果解释与报告"
    ]

    for i, query in enumerate(user_queries, 1):
        print(f"\n📋 示例 {i}: {query}")
        input("按回车开始增量执行...")

        result = agent.analyze_external_data(file_path, query)
        print(f"\n📊 增量执行结果:\n{result}")
        print("=" * 60)


if __name__ == "__main__":
    main()
