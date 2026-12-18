import os
import sys
import tkinter as tk
from PIL import Image, ImageTk

BLEU = "#1769aa"
BLEU_FONCE = "#145a8d"
BLEU_CLAIR = "#eaf4fc"
FICHIER_BANNIERE_EDF = "Bannière_Edf.png"


def chemin_ressource(nom_fichier):
    dossier_script = os.path.dirname(os.path.abspath(__file__))
    dossier_pyinstaller = getattr(sys, "_MEIPASS", None)

    variantes = [
        nom_fichier,
        nom_fichier.replace("é", "e"),
        nom_fichier.lower(),
    ]

    candidats = []
    for nom in variantes:
        if dossier_pyinstaller:
            candidats.append(os.path.join(dossier_pyinstaller, nom))
        candidats.extend([
            os.path.join(dossier_script, nom),
            os.path.join(os.getcwd(), nom),
        ])

    for chemin in candidats:
        if os.path.isfile(chemin):
            return chemin

    return candidats[0]


def maximiser_fenetre(fenetre):
    toplevel = fenetre.winfo_toplevel()
    try:
        toplevel.state("zoomed")
        return
    except Exception:
        pass
    try:
        toplevel.attributes("-zoomed", True)
        return
    except Exception:
        pass
    toplevel.update_idletasks()
    largeur = toplevel.winfo_screenwidth()
    hauteur = toplevel.winfo_screenheight()
    toplevel.geometry(f"{largeur}x{hauteur}+0+0")


class EdfPage:
    """Page de suivi de la consommation électrique (EDF)."""

    def __init__(self, parent, retour_menu=None):
        self.parent = parent
        self.retour_menu = retour_menu

        self.image_banniere_originale = None
        self.image_banniere = None
        self.largeur_banniere = 0
        self.redimensionnement_id = None

        self.toplevel = self.parent.winfo_toplevel()
        self.toplevel.configure(bg="white")

        self.creer_interface()
        self.configurer_fermeture_fenetre()
        maximiser_fenetre(self.parent)

    def configurer_fermeture_fenetre(self):
        try:
            self.toplevel.protocol("WM_DELETE_WINDOW", self.revenir_menu)
        except Exception:
            pass

    def revenir_menu(self):
        if callable(self.retour_menu):
            self.retour_menu()
        else:
            try:
                self.toplevel.destroy()
            except Exception:
                pass

    def afficher_banniere(self, parent):
        cadre = tk.Frame(
            parent,
            bg=BLEU_CLAIR,
            bd=0,
            highlightthickness=0,
            cursor="hand2" if callable(self.retour_menu) else ""
        )
        cadre.pack(fill="x", padx=0, pady=(0, 12))
        if callable(self.retour_menu):
            cadre.bind("<Button-1>", lambda e: self.revenir_menu())

        chemin = chemin_ressource(FICHIER_BANNIERE_EDF)
        if os.path.isfile(chemin):
            try:
                with Image.open(chemin) as img:
                    self.image_banniere_originale = img.convert("RGB")

                self.label_banniere = tk.Label(
                    cadre,
                    bg=BLEU_CLAIR,
                    bd=0,
                    highlightthickness=0,
                    cursor="hand2" if callable(self.retour_menu) else ""
                )
                self.label_banniere.pack(fill="both", expand=True)
                if callable(self.retour_menu):
                    self.label_banniere.bind("<Button-1>", lambda e: self.revenir_menu())
                self.label_banniere.bind("<Configure>", self._planifier_redimension)
                self._appliquer_redimension(
                    max(400, self.toplevel.winfo_screenwidth())
                )
                return
            except Exception:
                self.image_banniere_originale = None

        secours = tk.Label(
            cadre,
            text="EDF",
            font=("Segoe UI", 21, "bold"),
            fg=BLEU,
            bg=BLEU_CLAIR,
            cursor="hand2" if callable(self.retour_menu) else ""
        )
        secours.pack(expand=True, pady=24)
        if callable(self.retour_menu):
            secours.bind("<Button-1>", lambda e: self.revenir_menu())

    def _planifier_redimension(self, event):
        if self.image_banniere_originale is None:
            return
        largeur = event.width
        if largeur <= 1 or abs(largeur - self.largeur_banniere) < 4:
            return
        if self.redimensionnement_id is not None:
            self.label_banniere.after_cancel(self.redimensionnement_id)
        self.redimensionnement_id = self.label_banniere.after(
            80, lambda w=largeur: self._appliquer_redimension(w)
        )

    def _appliquer_redimension(self, largeur):
        self.redimensionnement_id = None
        if self.image_banniere_originale is None or largeur <= 1:
            return
        self.largeur_banniere = largeur
        img = self.image_banniere_originale
        hauteur = max(80, min(260, int(img.height * largeur / img.width)))
        resample = getattr(
            getattr(Image, "Resampling", Image),
            "LANCZOS",
            Image.BICUBIC
        )
        self.image_banniere = ImageTk.PhotoImage(
            img.resize((largeur, hauteur), resample)
        )
        self.label_banniere.config(image=self.image_banniere, height=hauteur)

    def creer_interface(self):
        principal = tk.Frame(self.parent, bg="white")
        principal.pack(fill="both", expand=True, padx=0, pady=(0, 8))

        self.afficher_banniere(principal)

        tk.Label(
            principal,
            text="CONSO EDF",
            font=("Segoe UI", 24, "bold"),
            fg=BLEU_FONCE,
            bg="white"
        ).pack(pady=(55, 16))

        tk.Label(
            principal,
            text="Espace de suivi de la consommation électrique",
            font=("Segoe UI", 13),
            fg="#777777",
            bg="white"
        ).pack()

        tk.Label(
            principal,
            text="Cette page sera aménagée prochainement.",
            font=("Segoe UI", 11),
            fg="#999999",
            bg="white"
        ).pack(pady=18)
