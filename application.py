
import os
import sys
import json
import webview


def chemin_fichier(nom):
    if getattr(sys, "frozen", False):
        dossier = sys._MEIPASS
    else:
        dossier = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(dossier, nom)


class API:
    def __init__(self):
        self.window = None
        self.fichier = None

    def ouvrir_fichier(self):
        chemins = self.window.create_file_dialog(
            webview.OPEN_DIALOG,
            allow_multiple=False,
            file_types=("Fichiers JSON (*.json)",)
        )

        if not chemins:
            return None

        try:
            with open(chemins[0], "r", encoding="utf-8") as fichier:
                donnees = json.load(fichier)

            if not isinstance(donnees, list):
                raise ValueError("Format incorrect")

            self.fichier = chemins[0]
            return donnees

        except Exception:
            return {"erreur": "Impossible de lire ce fichier JSON."}

    def enregistrer(self, bilans):
        if not self.fichier:
            chemins = self.window.create_file_dialog(
                webview.SAVE_DIALOG,
                save_filename="laboratoire.json",
                file_types=("Fichiers JSON (*.json)",)
            )

            if not chemins:
                return False

            self.fichier = chemins

        try:
            with open(self.fichier, "w", encoding="utf-8") as fichier:
                json.dump(bilans, fichier, ensure_ascii=False, indent=2)

            return True

        except Exception:
            return False


api = API()

fenetre = webview.create_window(
    "Mon suivi personnel - Laboratoire",
    chemin_fichier("index.html"),
    width=1100,
    height=850,
    js_api=api
)

api.window = fenetre

webview.start()
