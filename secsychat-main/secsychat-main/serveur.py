import threading
import os

from common.network import start_tcp_server, receive_message_as_str, send_message_as_str
from common.common import get_logger

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from common.database import execute_seed

IP = "0.0.0.0"
PORT = 55555

logger = get_logger(__name__)
clients = {}

def broadcast(data_bytes: bytes, sender_socket):
    for client_socket, aes_gcm in list(clients.items()):
        if client_socket != sender_socket and aes_gcm is not None:
            try:
                nonce = os.urandom(12)
                ciphertext = aes_gcm.encrypt(nonce, data_bytes, None)
                data_cryptee = nonce + ciphertext
                send_message_as_str(client_socket, f"MSG:{data_cryptee.hex()}")
            except Exception as e:
                logger.error(f"Erreur d'envoie à un client :{e}")
                if client_socket in clients:
                    del clients[client_socket]

def handle_client(client_socket, addr):
    aes_gcm_instance = None

    while True:
        try:
            raw_data = receive_message_as_str(client_socket)
            if not raw_data:
                break

            if ":" in raw_data and not raw_data.startswith(("PUBKEY:", "MSG:")):
                data = raw_data.split(":", 1)[1].strip()
            else:
                data = raw_data

            if data.startswith("PUBKEY:"):
                payload_hex = data.split(":", 1)[1].strip()

                logger.info(f"VERIFICATION HEX (20 premiers): {payload_hex[:20]}")

                client_pub_bytes = bytes.fromhex(payload_hex)
                client_pub_key = serialization.load_pem_public_key(client_pub_bytes)

                parameters = client_pub_key.parameters()
                server_private_key = parameters.generate_private_key()
                server_public_key = server_private_key.public_key()

                server_pub_pem = server_public_key.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                )
                send_message_as_str(client_socket, f"PUBKEY:{server_pub_pem.hex()}")

                shared_key = server_private_key.exchange(client_pub_key)
                aes_key = HKDF(
                    algorithm=hashes.SHA256(),
                    length=32,
                    salt=None,
                    info=b'secsychat_handshake',
                ).derive(shared_key)

                aes_gcm_instance = AESGCM(aes_key)
                clients[client_socket] = aes_gcm_instance

            elif data.startswith("MSG:"):
                if aes_gcm_instance:
                    payload_hex = data.split(":", 1)[1].strip()
                    payload_bytes = bytes.fromhex(payload_hex)

                    nonce_recu = payload_bytes[:12]
                    ciphertext = payload_bytes[12:]
                    data_bytes = aes_gcm_instance.decrypt(nonce_recu, ciphertext, None)

                    logger.info(f"Message chiffré reçu et déchiffré depuis {addr}")
                    broadcast(data_bytes, client_socket)

        except Exception as e:
            logger.error(f"Erreur avec le client {addr} : {e}")
            break

    logger.info(f"Client déconnecté : {addr}")
    if client_socket in clients:
        del clients[client_socket]
        client_socket.close()

def main():
    server_socket = start_tcp_server(IP, PORT)
    logger.info("Serveur démarré, en attente de connexion...")

    while True:
        client_socket, addr = server_socket.accept()
        logger.info(f"Nouvelle connexion : {addr}")

        clients[client_socket] = None
        client_thread = threading.Thread(
            target=handle_client,
            args=(client_socket, addr),
            daemon=True
        )
        client_thread.start()

if __name__ == "__main__":
    main()