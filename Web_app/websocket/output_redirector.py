from .. import socketio

class WebOutputRedirector:
    """重定向输出到WebSocket"""
    
    def __init__(self, session_id):
        self.session_id = session_id
        self.buffer = ""
        
    def write(self, text):
        self.buffer += text
        # 发送到前端
        socketio.emit('console_output', {
            'text': text, 
            'session_id': self.session_id
        }, room=self.session_id)
        
    def flush(self):
        pass