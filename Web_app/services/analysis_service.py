import sys
import datetime
import markdown
import re
from ..websocket.output_redirector import WebOutputRedirector
from Agents.external_data_analysis_agent import ExternalDataAnalysisAgent
from .report_service import ReportService

class AnalysisService:
    """分析服务"""
    
    def __init__(self, session_service, socketio):
        self.session_service = session_service
        self.socketio = socketio
        self.report_service = ReportService()
    
    def run_analysis(self, session_id, user_query, step_mode=False, auto_mode=False):
        """运行分析"""
        try:
            session = self.session_service.get_session(session_id)
            
            # 设置输出重定向
            output_redirector = WebOutputRedirector(session_id)
            session['output_redirector'] = output_redirector
            
            # 创建新的agent实例
            session['agent'] = ExternalDataAnalysisAgent()
            agent = session['agent']
            
            # 重定向标准输出
            old_stdout = sys.stdout
            sys.stdout = output_redirector
            
            # 获取会话目录
            from config import config
            session_mcp_dir = config.get_session_mcp_dir(session_id)
            
            # 执行分析
            result = agent.analyze_external_data(
                session['file_path'], 
                user_query, 
                step_mode=step_mode,
                current_step=0,
                auto_mode=auto_mode,
                session_dir=session_mcp_dir
            )
            
            # 更新步骤信息
            self.session_service.update_session(session_id, {
                'current_step': agent.current_step,
                'total_steps': agent.total_steps
            })
            
            # 恢复标准输出
            sys.stdout = old_stdout
            
            # 检查是否需要继续执行
            if step_mode and agent.has_more_steps():
                if auto_mode:
                    # 自动模式：继续执行下一步
                    print(f"🤖 自动执行下一步: {agent.current_step + 1}/{agent.total_steps}")
                    self.continue_auto_analysis(session_id, agent)
                    return
                else:
                    # 手动模式：等待用户确认继续
                    self.socketio.emit('step_complete', {
                        'session_id': session_id,
                        'result': result,
                        'current_step': agent.current_step,
                        'total_steps': agent.total_steps,
                        'next_step_description': agent.get_next_step_description()
                    }, room=session_id)
                    return
            
            # 所有步骤完成，生成最终报告
            # 对于单步骤分析，也显示步骤记录
            if not step_mode and agent.total_steps == 1:
                # 单步骤分析，发送步骤完成信号以显示步骤记录
                print(f"📋 单步骤分析完成，显示步骤记录")
                self.socketio.emit('step_complete', {
                    'session_id': session_id,
                    'result': result,
                    'current_step': agent.current_step,
                    'total_steps': agent.total_steps,
                    'next_step_description': "分析完成"
                }, room=session_id)
            
            self._generate_final_report(session_id, agent, result, auto_mode)
            
        except Exception as e:
            # 恢复标准输出
            if 'old_stdout' in locals():
                sys.stdout = old_stdout
            
            self.socketio.emit('analysis_error', {
                'session_id': session_id,
                'error': str(e)
            }, room=session_id)
    
    def continue_analysis(self, session_id):
        """继续执行下一步分析"""
        try:
            session = self.session_service.get_session(session_id)
            
            # 检查agent是否存在且有效
            if 'agent' not in session or session['agent'] is None:
                error_msg = '分析会话已过期，请重新开始分析'
                print(f"❌ {error_msg}")
                self.socketio.emit('step_error', {
                    'session_id': session_id,
                    'error': error_msg,
                    'current_step': 0,
                    'total_steps': 0
                }, room=session_id)
                return
            
            agent = session['agent']
            
            # 添加详细的调试信息
            print(f"🔍 调试信息 - 当前步骤: {agent.current_step}, 总步骤: {agent.total_steps}")
            print(f"🔍 调试信息 - 是否有更多步骤: {agent.has_more_steps()}")
            print(f"🔍 调试信息 - 是否可以继续: {agent.can_continue_to_next_step()}")
            
            # 检查是否可以继续执行下一步
            if not agent.can_continue_to_next_step():
                error_msg = '当前步骤执行失败，请先重新执行当前步骤'
                print(f"❌ {error_msg}")
                self.socketio.emit('step_error', {
                    'session_id': session_id,
                    'error': error_msg,
                    'current_step': agent.current_step,
                    'total_steps': agent.total_steps
                }, room=session_id)
                return
            
            # 检查是否还有更多步骤
            if not agent.has_more_steps():
                error_msg = '所有步骤已完成，无需继续执行'
                print(f"✅ {error_msg}")
                self.socketio.emit('step_error', {
                    'session_id': session_id,
                    'error': error_msg,
                    'current_step': agent.current_step,
                    'total_steps': agent.total_steps
                }, room=session_id)
                return
            
            # 设置输出重定向
            output_redirector = WebOutputRedirector(session_id)
            session['output_redirector'] = output_redirector
            
            # 重定向标准输出
            old_stdout = sys.stdout
            sys.stdout = output_redirector
            
            print(f"🔄 继续执行分析，当前步骤: {agent.current_step + 1}/{agent.total_steps}")
            
            # 继续执行下一步
            result = agent.continue_analysis()
            
            # 恢复标准输出
            sys.stdout = old_stdout
            
            # 检查结果是否是"所有步骤已完成"
            if "✅ 所有步骤已完成" in result or "所有步骤已完成" in result:
                print("🎉 所有步骤已完成，生成最终报告")
                self._generate_final_report(session_id, agent, result, False)
                return
            
            # 检查是否需要继续执行
            if agent.has_more_steps():
                # 发送步骤完成信号，等待用户确认继续
                print(f"📤 发送步骤完成信号，当前步骤: {agent.current_step}, 总步骤: {agent.total_steps}")
                self.socketio.emit('step_complete', {
                    'session_id': session_id,
                    'result': result,
                    'current_step': agent.current_step,
                    'total_steps': agent.total_steps,
                    'next_step_description': agent.get_next_step_description(),
                    'can_continue': agent.can_continue_to_next_step()
                }, room=session_id)
                return
            
            # 分析完成（没有更多步骤）
            print("🎉 所有步骤已完成，生成最终报告")
            self._generate_final_report(session_id, agent, result, False)
            
        except Exception as e:
            if 'old_stdout' in locals():
                sys.stdout = old_stdout
            
            print(f"❌ 继续分析时出现错误: {str(e)}")
            self.socketio.emit('analysis_error', {
                'session_id': session_id,
                'error': f"继续分析时出现错误: {str(e)}"
            }, room=session_id)

    def reanalyze_current_step(self, session_id):
        """重新分析当前步骤"""
        try:
            session = self.session_service.get_session(session_id)
            agent = session['agent']
            
            # 设置输出重定向
            output_redirector = WebOutputRedirector(session_id)
            session['output_redirector'] = output_redirector
            
            # 重定向标准输出
            old_stdout = sys.stdout
            sys.stdout = output_redirector
            
            # 重新执行当前步骤
            result = agent.reanalyze_current_step(session['file_path'])
            
            # 恢复标准输出
            sys.stdout = old_stdout
            
            # 发送重新分析结果
            self.socketio.emit('step_reanalyzed', {
                'session_id': session_id,
                'result': result,
                'current_step': agent.current_step,
                'total_steps': agent.total_steps,
                'next_step_description': agent.get_next_step_description(),
                'can_continue': agent.can_continue_to_next_step()
            }, room=session_id)
            
        except Exception as e:
            if 'old_stdout' in locals():
                sys.stdout = old_stdout
            
            self.socketio.emit('analysis_error', {
                'session_id': session_id,
                'error': str(e)
            }, room=session_id)
    
    def continue_auto_analysis(self, session_id, agent):
        """自动模式下的连续分析执行"""
        try:
            session = self.session_service.get_session(session_id)
            
            # 设置输出重定向
            output_redirector = WebOutputRedirector(session_id)
            session['output_redirector'] = output_redirector
            
            # 重定向标准输出
            old_stdout = sys.stdout
            sys.stdout = output_redirector
            
            # 继续执行下一步
            result = agent.continue_analysis()
            
            # 恢复标准输出
            sys.stdout = old_stdout
            
            # 检查是否需要继续执行
            if agent.has_more_steps():
                # 继续自动执行下一步
                print(f"🤖 自动执行下一步: {agent.current_step + 1}/{agent.total_steps}")
                self.continue_auto_analysis(session_id, agent)
                return
            
            # 所有步骤完成
            self._generate_final_report(session_id, agent, result, True)
            
        except Exception as e:
            if 'old_stdout' in locals():
                sys.stdout = old_stdout
            
            self.socketio.emit('analysis_error', {
                'session_id': session_id,
                'error': str(e)
            }, room=session_id)
    
    def _generate_final_report(self, session_id, agent, result, auto_mode):
        """生成最终报告"""
        print("🎉 所有步骤已完成，正在生成最终报告和分析详情...")
        
        # 添加详细的调试信息
        print(f"🔍 调试信息 - 当前步骤: {agent.current_step}, 总步骤: {agent.total_steps}")
        print(f"🔍 调试信息 - 已完成步骤数: {len(agent.completed_steps)}")
        print(f"🔍 调试信息 - 用户查询: {agent.user_queries}")
        
        # 生成分析详情数据
        analysis_details = agent.generate_analysis_details()
        
        # 查找生成的实验报告
        report_html, report_path = self._get_experiment_report(agent)
        
        # 生成AI综合报告
        comprehensive_report, comprehensive_report_path = self.report_service.generate_comprehensive_report(agent)
        
        # 生成详细的最终结果描述
        if auto_mode:
            final_result = f"✅ 自动执行完成！所有 {agent.total_steps} 个步骤已成功执行。\n\n"
            final_result += f"📊 分析任务: {agent.user_queries}\n\n"
            final_result += f"📋 执行结果: ✅ 所有步骤已完成\n\n"
            final_result += f"📝 详细报告已生成，包含 {len(agent.completed_steps)} 个分析步骤和详细结果。"
        else:
            final_result = result
        
        # 如果没有找到报告文件，生成更详细的最终结果
        if not report_html:
            session = self.session_service.get_session(session_id)
            report_html = self.report_service.generate_detailed_summary(session_id, agent, session)
        
        # 记录结束时间和总耗时
        session = self.session_service.get_session(session_id)
        session['end_time'] = datetime.datetime.now()
        session['total_time'] = (session['end_time'] - session['start_time']).total_seconds()
        
        # 在终端显示时间记录
        print(f"⏱️ 分析时间记录:")
        print(f"   开始时间: {session['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   结束时间: {session['end_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   总耗时: {round(session['total_time'], 2)} 秒")
        
        # 发送详细的报告到前端
        self.socketio.emit('analysis_complete', {
            'session_id': session_id,
            'result': final_result,
            'report_html': report_html,
            'report_path': report_path,
            'analysis_details': analysis_details,
            'completed_steps_count': len(agent.completed_steps),
            'total_steps': agent.total_steps,
            'comprehensive_report': comprehensive_report,
            'comprehensive_report_path': comprehensive_report_path,
            'start_time': session['start_time'].strftime("%Y-%m-%d %H:%M:%S"),
            'end_time': session['end_time'].strftime("%Y-%m-%d %H:%M:%S"),
            'total_time': session['total_time']
        }, room=session_id)
    
    def _get_experiment_report(self, agent):
        """获取实验报告"""
        report_html = None
        report_path = None
        
        if agent.current_session_dir:
            import os
            from ..utils.file_utils import get_latest_report_file
            
            report_dir = os.path.join(agent.current_session_dir, "matlab-mcp-result")
            report_path, _ = get_latest_report_file(report_dir)
            
            if report_path:
                # 读取报告内容
                with open(report_path, 'r', encoding='utf-8') as f:
                    report_content = f.read()
                
                # 转换为HTML
                report_html = markdown.markdown(report_content, 
                                               extensions=['tables', 'fenced_code', 'toc', 'nl2br'])
                
                # 检查是否有图片文件，如果有，直接在最终报告中显示图片
                if os.path.exists(report_dir):
                    images = [f for f in os.listdir(report_dir) if f.endswith(('.png', '.jpg', '.jpeg', '.gif'))]
                    if images:
                        # 添加图片到报告HTML中
                        images_html = "<div style='margin-top: 20px;'><h3>📊 生成图表</h3>"
                        for img in images:
                            img_path = os.path.join(report_dir, img)
                            if os.path.exists(img_path):
                                # 使用base64编码直接嵌入图片
                                import base64
                                with open(img_path, 'rb') as img_file:
                                    img_data = base64.b64encode(img_file.read()).decode('utf-8')
                                images_html += f"""
                                <div style='margin: 15px 0; padding: 10px; border: 1px solid #ddd; border-radius: 5px;'>
                                    <h4>{img}</h4>
                                    <img src='data:image/png;base64,{img_data}' style='max-width: 100%; height: auto;' alt='{img}'>
                                </div>
                                """
                        images_html += "</div>"
                        report_html += images_html
                
                report_html = self._wrap_report_html(report_html)
        
        return report_html, report_path
    
    def _wrap_report_html(self, content):
        """包装报告HTML内容"""
        return self.report_service._wrap_report_html(content)
