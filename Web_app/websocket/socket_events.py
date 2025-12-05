def socket_events(socketio):
    """定义SocketIO事件处理"""
    from flask import request
    from .. import get_session_service
    
    session_service = get_session_service()
    
    @socketio.on('connect')
    def handle_connect():
        """WebSocket连接处理"""
        session_id = request.args.get('session_id')
        if session_id:
            socketio.emit('connected', {'session_id': session_id}, room=session_id)
    
    @socketio.on('join_session')
    def handle_join_session(data):
        """加入会话房间"""
        session_id = data.get('session_id')
        if session_id:
            socketio.server.enter_room(request.sid, session_id)
