import os
import markdown
import re
import datetime
from Agents.log_analysis_agent import LogAnalysisAgent

class ReportService:
    """报告生成服务"""
    
    def __init__(self):
        pass
    
    def generate_comprehensive_report(self, agent):
        """生成AI综合报告"""
        comprehensive_report = None
        comprehensive_report_path = None
        
        try:
            log_agent = LogAnalysisAgent()
            comprehensive_result = log_agent.generate_comprehensive_report(
                agent.current_session_dir,
                agent.user_queries,
                agent.completed_steps
            )
            
            comprehensive_report = comprehensive_result["report_content"]
            comprehensive_report_path = comprehensive_result["report_file"]
            
            print(f"✅ AI综合报告生成成功，包含 {comprehensive_result['log_files_count']} 个log文件和 {comprehensive_result['result_files_count']} 个结果文件")
            
        except Exception as e:
            print(f"❌ AI综合报告生成失败: {str(e)}")
            comprehensive_report = f"AI综合报告生成失败: {str(e)}"
        
        return comprehensive_report, comprehensive_report_path
    
    def generate_detailed_summary(self, session_id, agent, session):
        """生成详细的分析总结"""
        detailed_summary = f"""
# 📊 数据分析总结报告

## 🎯 分析任务
{agent.user_queries}

## 📋 执行概况
- **总步骤数**: {agent.total_steps}
- **已完成步骤**: {len(agent.completed_steps)}
- **执行状态**: ✅ 完成

## 🔍 分析步骤详情
"""
        
        # 添加每个步骤的详细信息
        for i, step in enumerate(agent.completed_steps, 1):
            detailed_summary += f"""
### 步骤 {i}: {step.get('name', '未命名步骤')}
- **描述**: {step.get('description', '无描述')}
- **状态**: {step.get('status', '已完成')}
- **结果**: {step.get('result', '无结果')}
"""
            if step.get('commands'):
                detailed_summary += f"- **执行的命令**: `{step.get('commands')}`\n"
        
        # 添加数据情况
        detailed_summary += f"""
## 📊 数据情况
- **数据文件**: {session['filename']}
- **分析时间**: {session['start_time'].strftime("%Y-%m-%d %H:%M:%S")}
- **完成时间**: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **总耗时**: {round((datetime.datetime.now() - session['start_time']).total_seconds(), 2)} 秒

## 📈 分析结果
所有分析步骤已成功执行，生成了详细的分析结果和图表。
"""
        
        # 转换为HTML
        report_html = markdown.markdown(detailed_summary, 
                                       extensions=['tables', 'fenced_code', 'toc', 'nl2br'])
        
        return self._wrap_report_html(report_html)
    
    def _wrap_report_html(self, content):
        """包装报告HTML内容 - 简化版本，避免CSS冲突"""
        return f"""<div class="report-content" style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #2c3e50;">
    <style>
        .report-content h1, .report-content h2, .report-content h3, .report-content h4, .report-content h5, .report-content h6 {{ 
            color: #2c3e50; 
            margin-top: 1.5em; 
            font-weight: 600;
        }}
        .report-content table {{ 
            border-collapse: collapse; 
            width: 100%; 
            margin: 1em 0; 
        }}
        .report-content th, .report-content td {{ 
            border: 1px solid #ddd; 
            padding: 8px; 
            text-align: left; 
        }}
        .report-content th {{ 
            background-color: #f2f2f2; 
            font-weight: bold; 
        }}
        .report-content tr:nth-child(even) {{ 
            background-color: #f9f9f9; 
        }}
        .report-content img {{ 
            max-width: 100%; 
            height: auto; 
            margin: 1em 0; 
            border: 1px solid #ddd; 
            border-radius: 5px;
        }}
        .report-content code {{ 
            background-color: #f4f4f4; 
            padding: 2px 4px; 
            border-radius: 3px; 
            font-family: 'Courier New', monospace;
        }}
        .report-content pre {{ 
            background-color: #f4f4f4; 
            padding: 1em; 
            overflow-x: auto; 
            border-radius: 5px; 
            font-family: 'Courier New', monospace;
        }}
        .report-content .step-info {{ 
            background-color: #e8f4fd; 
            padding: 10px; 
            border-left: 4px solid #2196F3; 
            margin: 10px 0; 
            border-radius: 5px;
        }}
        .report-content .result-info {{ 
            background-color: #e8f5e8; 
            padding: 10px; 
            border-left: 4px solid #4CAF50; 
            margin: 10px 0; 
            border-radius: 5px;
        }}
        .report-content .analysis-details {{ 
            background-color: #fff3cd; 
            padding: 15px; 
            border-left: 4px solid #ffc107; 
            margin: 15px 0; 
            border-radius: 5px;
        }}
        .report-content .step-detail {{ 
            background-color: #f8f9fa; 
            padding: 10px; 
            margin: 5px 0; 
            border-radius: 5px; 
        }}
    </style>
    {content}
</div>"""
