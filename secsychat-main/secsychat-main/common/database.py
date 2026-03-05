import sqlite3
from sqlite3 import Connection
from typing import List, Tuple


def connect_to_db(path: str) -> Connection:
    """
    Se connecte à une base de données SQLite et retourne la connection créée
    :param path le chemin vers la base de données SQLite
    :return la connection à la base de données
    """
    conn = sqlite3.connect(path)

    # Pour récupérer les résultats sous forme de dictionnaire
    conn.row_factory = sqlite3.Row

    # Activer les clés étrangères (important en SQLite)
    conn.execute("PRAGMA foreign_keys = ON;")

    return conn


def close_connection(connection: Connection):
    """
    Ferme la connexion à la base de données
    :param connection la connexion à fermer
    """
    if connection:
        connection.close()

def insert_data(connection: Connection, table: str, columns: Tuple, data: Tuple):
    """
    Insère un tuple au sein d'une table en renseignant les valeurs (data) des colonnes et en utilisant une connexion existante
    :param connection la connexion existante à la base de données
    :param table la table dans laquelle insérer les données
    :param columns le nom des colonnes pour lesquelles des données sont insérées
    :param data la valeur des colonnes à insérer
    """

    if len(columns) != len(data):
        raise ValueError("Le nombre de colonnes doit correspondre au nombre de valeurs.")

    cursor = connection.cursor()

    # Construction dynamique sécurisée
    columns_str = ", ".join(columns)
    placeholders = ", ".join(["?"] * len(data))

    query = f"INSERT INTO {table} ({columns_str}) VALUES ({placeholders})"

    cursor.execute(query, data)
    connection.commit()


def update_data(connection: Connection, query: str, params: Tuple = ()) -> int:
    """
    Met à jour un ou plusieurs tuples d'une table à l'aide d'une requête SQL et en utilisant une connexion existante
    :param connection la connexion existante à la base de données
    :param query la requête SQL de mise à jour
    :param params les paramètres à joindre à la requête préparée
    :return le nombre de tuples mis à jour
    """
    cursor = connection.cursor()
    cursor.execute(query, params)
    connection.commit()

    return cursor.rowcount


def delete_data(connection: Connection, query: str, params: Tuple = ()) -> int:
    """
    Supprime un ou plusieurs tuples au sein d'une table à l'aide d'une requête SQL et en utilisant une connexion existante
    :param connection la connexion existante à la base de données
    :param query la requête SQL de suppression
    :param params les paramètres à joindre à la requête préparée
    :return le nombre de tuples supprimés
    """
    cursor = connection.cursor()
    cursor.execute(query, params)
    connection.commit()

    return cursor.rowcount


def select_data(connection: Connection, query: str, params: Tuple = ()) -> List[Tuple]:
    """
    Sélectionne des tuples depuis la base de donnée (connection) et retourne les enregistrements correspondants
    :param connection la connexion déjà établie à la base de données
    :param query la requête SQL à exécuter sur la base de données (connection)
    :param params les paramètres à joindre à la requête préparée
    :return les enregistrements correspondants au résultat de la reqête
    """
    cursor = connection.cursor()
    cursor.execute(query, params)
    results = cursor.fetchall()
    return results

def execute_script(connection, path: str):
    """
    Exécute un script directement en base de données en utilisant une connexion existante
    :param connection la connexion existante à la base de données
    :param path le chemin vers le fichier contenant le script SQL
    """
    with open(path, "r", encoding="utf-8") as file:
        sql_script = file.read()

    cursor = connection.cursor()
    cursor.executescript(sql_script)
    connection.commit()


def execute_seed(connection):
    """
    Si elles n'existent pas, crée les tables, les colonnes et contraintes associées et insère les données nécessaires
    :param connection la connexion existante à la base de données
    """


    cursor = connection.cursor()

    # Table users
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        secret TEXT NOT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        last_activity_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Table messages
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """)

    # Exemple d'insertion de données par défaut (optionnel)
    # cursor.execute("INSERT OR IGNORE INTO users (id, name, secret) VALUES (?, ?, ?)",
    #                ("testid123", "admin", "hashedpassword"))

    connection.commit()
