import datetime

class SessionService:
    """会话管理服务"""
    
    def __init__(self):
        self.sessions = {}
    
    def session_exists(self, session_id):
        """检查会话是否存在"""
        return session_id in self.sessions
    
    def get_session(self, session_id):
        """获取会话"""
        return self.sessions.get(session_id)
    
    def create_session(self, session_id, session_data):
        """创建会话"""
        self.sessions[session_id] = session_data
    
    def update_session(self, session_id, updates):
        """更新会话"""
        if session_id in self.sessions:
            self.sessions[session_id].update(updates)
    
    def reset_session(self, session_id):
        """重置会话状态"""
        if session_id in self.sessions:
            session = self.sessions[session_id]
            session.update({
                'status': 'ready',
                'start_time': None,
                'end_time': None,
                'total_time': None,
                'current_step': 0,
                'total_steps': 0,
                'agent': None
            })