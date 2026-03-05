from sqlite3 import Connection
from database import insert_data, update_data, select_data
def user_exists(name: str) -> bool:
    """
    Détermine l'existence d'un utilisateur sur base de son nom (pseudonyme)
    :param name le nom de l'utilisateur (pseudonyme)
    :return `True` si un utilisateur existe sur base du nom fourni, sinon `False`
    """
    cursor = Connection.cursor()
    cursor.execute("SELECT 1 FROM users WHERE name = ? LIMIT 1", (name,))
    return cursor.fetchone() is not None


#
# Remplacez ce commentaire par vos propres fonctions d'accès et de modification de données
#
