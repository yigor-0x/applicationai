import socket
import time
import logging

logger = logging.getLogger(__name__)

def start_tcp_server(ip: str, port: int) -> socket.socket:
    """
    Démarre un socket TCP qui écoute en mode "serveur".
    """
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server_socket.bind((ip, port))
    except PermissionError:
        logger.error(f"Port {port} refusé. Permission insuffisante.")
        raise
    server_socket.listen(1)
    logger.info(f"Serveur TCP démarré et en écoute sur {ip}:{port}")
    return server_socket


def connect_tcp_server(ip: str, port: str, retry=1) -> socket.socket:
    """
    Tente de se connecter à un serveur. Réessaie en cas d'échec.
    Note: 'retry' est mis à 1 seconde par défaut pour le test.
    """
    while True:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            # On convertit le port (str) en int pour la connexion
            client_socket.connect((ip, int(port)))
            logger.info(f"Connexion établie avec le serveur {ip}:{port}")
            return client_socket
        except (ConnectionRefusedError, OSError):
            logger.warning(f"Échec de connexion au serveur . Nouvelle tentative dans {retry}s...")
            client_socket.close()
            time.sleep(retry)


def send_message(sock: socket.socket, message: bytes):
    """Envoie des bytes bruts."""
    sock.sendall(message)


def receive_message(sock: socket.socket) -> bytes:
    """Reçoit des bytes bruts."""
    return sock.recv(1024)


def send_message_as_str(sock: socket.socket, message: str):
    """Envoie du texte (str)."""
    logger.debug(f"Envoi du message : {message}")
    data = message.encode('utf-8')
    send_message(sock, data)


def receive_message_as_str(sock: socket.socket) -> str:
    """Reçoit du texte (str)."""
    data = receive_message(sock)
    decoded_message = data.decode('utf-8')
    logger.debug(f"Message reçu : {decoded_message}")
    return data.decode('utf-8')
