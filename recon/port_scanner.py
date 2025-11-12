import socket

def scan(ip, port):
    s = socket.socket()
    if s.connect_ex((ip, port)) == 0:
        print(f'Port {port} is open')
    s.close()
