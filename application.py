import tkinter as tk
import os
import sys

from PIL import Image, ImageTk
from poubelles import PoubellesPage
from laboratoire import Application


# ============================================================
# CONFIGURATION GENERALE
# ============================================================

LARGEUR = 1100
HAUTEUR = 780
HAUTEUR_BANNIERE = 230

BLEU_FONCE = "#145a8d"
BRUN_FONCE = "#794126"

FICHIER_BANNIERE_MENU = "Bannière menu.png"


def dossier_application():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


def chemin_ressource(nom_fichier):
    dossier_script = os.path.dirname(os.path.abspath(__file__))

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

        centrer_fenetre(self.root)
        self.creer_interface()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.quitter
        )

    def creer_banniere(self, parent):
        hauteur_banniere = HAUTEUR_BANNIERE
        padx_banniere = 22
        largeur_banniere = LARGEUR - 2 * padx_banniere

        cadre = tk.Frame(
            parent,
            bg="#f5e8dc",
            height=hauteur_banniere,
            highlightthickness=1,
            highlightbackground="#e2c7b1",
            cursor="hand2"
        )
        cadre.pack(
            fill="x",
            padx=padx_banniere,
            pady=(22, 12)
        )
        cadre.pack_propagate(False)
        cadre.bind("<Button-1>", lambda e: self.quitter())

        chemin_image = chemin_ressource(FICHIER_BANNIERE_MENU)

        if os.path.isfile(chemin_image):
            try:
                image_originale = Image.open(chemin_image)
                if image_originale.mode not in ("RGB", "RGBA"):
                    image_originale = image_originale.convert("RGB")

                resample = getattr(
                    getattr(Image, "Resampling", Image),
                    "LANCZOS",
                    Image.BICUBIC
                )
                image_redimensionnee = image_originale.resize(
                    (largeur_banniere, hauteur_banniere),
                    resample
                )
                self.image_banniere = ImageTk.PhotoImage(
                    image_redimensionnee
                )

                label_banniere = tk.Label(
                    cadre,
                    image=self.image_banniere,
                    bg="#f5e8dc",
                    bd=0,
                    highlightthickness=0,
                    cursor="hand2"
                )
                label_banniere.pack(fill="both", expand=True)
                label_banniere.bind("<Button-1>", lambda e: self.quitter())

                return cadre

            except Exception:
                pass

        dessin = tk.Canvas(
            cadre,
            bg="#f5e8dc",
            highlightthickness=0,
            cursor="hand2"
        )
        dessin.pack(fill="both", expand=True)
        dessin.bind("<Button-1>", lambda e: self.quitter())
        dessin.create_text(
            largeur_banniere // 2,
            hauteur_banniere // 2,
            text=f"Image introuvable : {FICHIER_BANNIERE_MENU}",
            fill=BRUN_FONCE,
            font=("Segoe UI", 12, "bold")
        )

        return cadre

    def creer_interface(self):
        self.creer_banniere(self.root)

        tk.Label(
            self.root,
            text="Bienvenue",
            font=("Segoe UI", 23, "bold"),
            fg=BRUN_FONCE,
            bg="white"
        ).pack(pady=(15, 5))

        tk.Label(
            self.root,
            text="Choisissez votre espace de suivi",
            font=("Segoe UI", 12),
            fg="#777777",
            bg="white"
        ).pack(pady=(0, 22))

        cadre_boutons = tk.Frame(
            self.root,
            bg="white"
        )
        cadre_boutons.pack(
            fill="both",
            expand=True,
            padx=180,
            pady=5
        )

        cadre_boutons.grid_columnconfigure(0, weight=1)

        definitions = [
            ("Conso EDF", self.ouvrir_edf, "#e9f2fa"),
            ("Laboratoire", self.ouvrir_laboratoire, "#eaf4fc"),
            ("Poubelles", self.ouvrir_poubelles, "#f5eee6")
        ]

        for ligne, (texte, commande, couleur) in enumerate(definitions):
            bouton = tk.Button(
                cadre_boutons,
                text=texte,
                command=commande,
                font=("Segoe UI", 17, "bold"),
                fg=BRUN_FONCE,
                bg=couleur,
                activebackground="#e8d2bf",
                activeforeground=BRUN_FONCE,
                relief="flat",
                bd=0,
                cursor="hand2",
                height=2
            )
            bouton.grid(
                row=ligne,
                column=0,
                sticky="ew",
                pady=12
            )

        tk.Label(
            self.root,
            text="Mon suivi personnel",
            font=("Segoe UI", 9),
            fg="#999999",
            bg="white"
        ).pack(pady=(5, 12))

    def ouvrir_page(self, titre, afficher_retour=True):
        self.root.withdraw()

        page = tk.Toplevel(self.root)
        page.title(titre)
        page.configure(bg="white")
        page.minsize(950, 700)

        centrer_fenetre(page)
        self.fenetre_active = page

        if afficher_retour:
            barre = tk.Frame(
                page,
                bg="#eaf4fc",
                height=52
            )
            barre.pack(fill="x")
            barre.pack_propagate(False)

            tk.Button(
                barre,
                text="↩  Retour au menu",
                command=self.retour_menu,
                font=("Segoe UI", 10, "bold"),
                fg=BLEU_FONCE,
                bg="white",
                activebackground="#dceeff",
                relief="flat",
                bd=0,
                cursor="hand2",
                padx=14,
                pady=7
            ).pack(
                side="left",
                padx=12,
                pady=7
            )

        page.protocol(
            "WM_DELETE_WINDOW",
            self.retour_menu
        )

        return page

    def ouvrir_edf(self):
        page = self.ouvrir_page("Conso EDF")

        tk.Label(
            page,
            text="CONSO EDF",
            font=("Segoe UI", 24, "bold"),
            fg=BLEU_FONCE,
            bg="white"
        ).pack(pady=70)

        tk.Label(
            page,
            text="Espace de suivi de la consommation électrique",
            font=("Segoe UI", 13),
            fg="#777777",
            bg="white"
        ).pack()

        tk.Label(
            page,
            text="Cette page sera aménagée prochainement.",
            font=("Segoe UI", 11),
            fg="#999999",
            bg="white"
        ).pack(pady=18)

    def ouvrir_poubelles(self):
        page = self.ouvrir_page("Poubelles", afficher_retour=False)
        PoubellesPage(page, retour_menu=self.retour_menu)

    def ouvrir_laboratoire(self):
        page = self.ouvrir_page(
            "Laboratoire",
            afficher_retour=False
        )

        self.application_laboratoire = Application(
            page,
            retour_menu=self.retour_menu,
            afficher_barre_retour=False
        )

    def retour_menu(self):
        if self.fenetre_active is not None:
            try:
                self.fenetre_active.destroy()
            except tk.TclError:
                pass

        self.fenetre_active = None
        self.application_laboratoire = None

        self.root.deiconify()
        centrer_fenetre(self.root)

    def quitter(self):
        if self.fenetre_active is not None:
            try:
                self.fenetre_active.destroy()
            except tk.TclError:
                pass
        self.root.quit()
        self.root.destroy()


# ============================================================
# DEMARRAGE
# ============================================================

if __name__ == "__main__":
    fenetre = tk.Tk()
    application = MenuPrincipal(fenetre)
    fenetre.mainloop()
