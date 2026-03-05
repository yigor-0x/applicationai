import logging
import pickle
import time
import os
from queue import Queue
from threading import Thread


from common.network import receive_message_as_str, send_message_as_str, connect_tcp_server

from cryptography.hazmat.primitives.asymmetric import dh
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from secsychat_tui import SecsyChatTui

# le logging basicConfig

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] [%(threadName)s] %(message)s",
    handlers=[logging.FileHandler("secsychat.log",encoding="utf-8"),
              ]
)

parameters = dh.generate_parameters(generator=2, key_size=512)
private_key = parameters.generate_private_key()
public_key = private_key.public_key()
public_pem = public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
)

aes_gcm_instance = None


def receive_worker(sock, q_inbound):
    global aes_gcm_instance

    while True:
        try:
            raw_data = receive_message_as_str(sock)
            if not raw_data:
                break

            if ":" in raw_data and not raw_data.startswith(("PUBKEY:", "MSG:")):
                data = raw_data.split(":", 1)[1].strip()
            else:
                data = raw_data

            if data.startswith("PUBKEY:"):
                if aes_gcm_instance is None:
                    payload_hex = data.split(":", 1)[1].strip()
                    other_pub_bytes = bytes.fromhex(payload_hex)
                    other_pub_key = serialization.load_pem_public_key(other_pub_bytes)

                    shared_key = private_key.exchange(other_pub_key)

                    aes_key = HKDF(
                        algorithm=hashes.SHA256(),
                        length=32,
                        salt=None,
                        info=b'secsychat_handshake',
                    ).derive(shared_key)

                    aes_gcm_instance = AESGCM(aes_key)

            elif data.startswith("MSG:"):
                if aes_gcm_instance:
                    payload_hex = data.split(":", 1)[1].strip()
                    payload_bytes = bytes.fromhex(payload_hex)

                    nonce_recu = payload_bytes[:12]
                    ciphertext = payload_bytes[12:]
                    data_bytes = aes_gcm_instance.decrypt(nonce_recu, ciphertext, None)

                    msg_obj = pickle.loads(data_bytes)
                    q_inbound.put(msg_obj)

        except Exception as e:
            logging.error(f"Erreur de réception: {e}")
            break


def send_worker(sock, q_outbound, q_inbound, pseudo):
    global aes_gcm_instance

    send_message_as_str(sock, f"PUBKEY:{public_pem.hex()}")

    while True:
        try:
            msg_obj = q_outbound.get()
            msg_obj.sender_name = pseudo

            while aes_gcm_instance is None:
                time.sleep(0.5)

            data_bytes = pickle.dumps(msg_obj)

            nonce = os.urandom(12)
            ciphertext = aes_gcm_instance.encrypt(nonce, data_bytes, None)
            data_cryptee = nonce + ciphertext

            send_message_as_str(sock, f"MSG:{data_cryptee.hex()}")

            q_inbound.put(msg_obj)
        except Exception as e:
            logging.error(f"Erreur d'envoi: {e}")
            break

def main():
    pseudo = input("Entrer votre pseudo :")
    IP = input("L'IP du serveur :")
    PORT = int(input("Port: "))

    try:
        client_socket = connect_tcp_server(IP, str(PORT))
    except Exception as e:
        logging.error(f"Impossible de se connecter au serveur: {e}")
        return

    q_inbound = Queue()
    q_outbound = Queue()

    tui = SecsyChatTui(q_inbound, q_outbound, version="0.1.0")

    t_recv = Thread(
        target=receive_worker,
        args=(client_socket, q_inbound),
        daemon=True,
        name="ReceiveWorkerThread"
    )
    t_recv.start()

    t_send = Thread(
        target=send_worker,
        args=(client_socket, q_outbound, q_inbound, pseudo),
        daemon=True,
        name="SendWorkerThread"
    )
    t_send.start()

    logging.info("Interface TUI démarrée")
    tui.run()
    client_socket.close()


if __name__ == "__main__":
    main()