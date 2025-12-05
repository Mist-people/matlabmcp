from .socket_events import socket_events

def register_socket_events(socketio):
    """注册所有Socket事件处理器"""
    socket_events(socketio)
