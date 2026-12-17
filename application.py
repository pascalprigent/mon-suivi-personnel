import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
import sys
import csv
import threading
from datetime import datetime

from PIL import Image, ImageTk, ImageDraw
from poubelles import PoubellesPage


# ============================================================
# CONFIGURATION GENERALE
# ============================================================

LARGEUR = 1100
HAUTEUR = 780
HAUTEUR_BANNIERE = 230

CHAMPS = ["Date", "HG", "TGO", "TGP", "GGT", "LDL", "CHL"]
CHAMPS_GRAPHIQUE = ["HG", "LDL", "CHL"]

BLEU = "#1769aa"
BLEU_FONCE = "#145a8d"
BLEU_CLAIR = "#eaf4fc"

BEIGE = "#f3e3d4"
BRUN = "#a85c35"
BRUN_FONCE = "#794126"
DORE = "#d9a441"

FICHIER_BANNIERE_MENU = "Bannière menu.png"
FICHIER_BANNIERE_LABORATOIRE = "banniere_laboratoire.png"


def dossier_application():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


def chemin_ressource(nom_fichier):
    dossier_script = os.path.dirname(os.path.abspath(__file__))

    # Avec PyInstaller, les ressources --add-data sont extraites
    # dans le dossier temporaire indiqué par sys._MEIPASS.
    dossier_pyinstaller = getattr(sys, "_MEIPASS", None)

    candidats = []
    if dossier_pyinstaller:
        candidats.append(
            os.path.join(dossier_pyinstaller, nom_fichier)
        )

    candidats.extend([
        os.path.join(dossier_script, nom_fichier),
        os.path.join(os.getcwd(), nom_fichier),
        os.path.join(dossier_application(), nom_fichier),
    ])

    for chemin in candidats:
        if os.path.isfile(chemin):
            return chemin

    return candidats[0]


FICHIER_PARAMETRES = os.path.join(
    dossier_application(), "parametres.json"
)


def centrer_fenetre(fenetre):
    x = max(0, (fenetre.winfo_screenwidth() - LARGEUR) // 2)
    y = max(0, (fenetre.winfo_screenheight() - HAUTEUR) // 2 - 30)
    fenetre.geometry(f"{LARGEUR}x{HAUTEUR}+{x}+{y}")


# ============================================================
# MENU PRINCIPAL
# ============================================================

class MenuPrincipal:

    def __init__(self, root):
        self.root = root
        self.fenetre_active = None
        self.application_laboratoire = None
        self.image_banniere = None

        self.root.title("Mon suivi personnel - Menus")
        self.root.configure(bg="white")
        self.root.minsize(950, 700)
