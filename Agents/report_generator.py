"""
报告生成模块
负责生成分析报告和实验记录
"""

import os
import json
import datetime
from typing import Dict, List, Any


class ReportGenerator:
    """报告生成器类"""
    
    def __init__(self):
        pass
    
    def generate_experiment_report(self, data_summary: str, final_answer: str, user_query: str, 
                                 completed_steps: List[Dict], current_session_dir: str, 
                                 total_steps: int, current_step: int) -> str:
        """生成详细的实验报告"""
        # 创建报告目录
        report_dir = os.path.join(current_session_dir, "matlab-mcp-result")
        os.makedirs(report_dir, exist_ok=True)
        
        # 生成报告文件名
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(report_dir, f"experiment_report_{timestamp}.md")
        
        # 生成详细的报告内容
        report_content = f"""# 📊 数据分析实验报告

## 📋 基本信息
- **分析时间**: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **数据文件**: {os.path.basename(current_session_dir) if current_session_dir else "未知"}
- **分析任务**: {user_query}
- **总步骤数**: {total_steps}
- **当前步骤**: {current_step + 1}

## 📈 数据梗概
{data_summary}

## 🔍 分析过程详情

### 执行步骤概览
"""
        
        # 添加详细的步骤信息
        for i, step in enumerate(completed_steps):
            report_content += f"\n#### 步骤 {i+1}: {step.get('action', '未知操作')}\n"
            report_content += f"- **思考过程**: {step.get('thought', '无')}\n"
            report_content += f"- **输入参数**: {json.dumps(step.get('input', {}), ensure_ascii=False, indent=2)}\n"
            report_content += f"- **执行结果**: {step.get('result', '无结果')[:500]}...\n"
        
        report_content += f"""

## 📊 分析结果
{final_answer}

## 📝 总结与建议
基于以上分析，我们完成了对数据集的全面分析。主要发现包括：
- 数据质量评估
- 描述性统计分析
- 统计模型建立
- 模型假设检验
- 结果解释与报告
"""
        
        # 添加图片引用（如果有图片生成）
        if os.path.exists(report_dir):
            images = [f for f in os.listdir(report_dir) if f.endswith(('.png', '.jpg', '.jpeg', '.gif'))]
            if images:
                report_content += "\n## 🖼️ 生成图表\n"
                for img in images:
                    # 使用相对路径引用图片
                    report_content += f"![{img}](./{img})\n\n"
                    report_content += f"*图表: {img}*\n\n"
        
        # 写入报告文件
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        print(f"📝 详细实验报告已生成: {report_file}")
        print(f"📊 包含 {len(images) if 'images' in locals() else 0} 张图表")
        print(f"📋 包含 {len(completed_steps)} 个详细步骤")
        return report_file

    def generate_analysis_details(self, total_steps: int, current_step: int, 
                                user_queries: List[str], completed_steps: List[Dict]) -> Dict[str, Any]:
        """生成分析详情数据, 包含所有步骤信息"""
        details = {
            "total_steps": total_steps,
            "current_step": current_step,
            "user_queries": user_queries,
            "completed_steps": []
        }
        
        # 添加详细的步骤信息
        for i, step in enumerate(completed_steps):
            step_detail = {
                "step_number": i + 1,
                "action": step.get('action', '未知'),
                "thought": step.get('thought', '无'),
                "input": step.get('input', {}),
                "result": step.get('result', '无结果')[:1000]  # 限制结果长度
            }
            details["completed_steps"].append(step_detail)
        
        return details
