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
        page = self.ouvrir_page("Poubelles")
        PoubellesPage(page, retour_menu=self.retour_menu)

    def ouvrir_laboratoire(self):
        # Pas de barre de retour séparée :
        # le bouton sera directement sur la bannière.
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
# APPLICATION LABORATOIRE
# ============================================================

class Application:

    def __init__(
        self,
        root,
        retour_menu=None,
        afficher_barre_retour=True
    ):
        self.root = root
        self.retour_menu = retour_menu
        self.bilans = []
        self.fichier = None
        self.entrees = {}
        self.index_modification = None
        self.parametres = {}
        self.icones_boutons = {}

        self.image_banniere_laboratoire = None

        self.charger_parametres()

        self.root.title("Laboratoire")
        self.root.configure(bg="white")
        self.root.minsize(950, 700)

        # Le bouton de retour est désormais intégré à la bannière.
        self.creer_interface()
        self.charger_dernier_fichier()
        centrer_fenetre(self.root)

        self.root.after(
            500,
            self.precharger_graphiques
        )

    def revenir_menu(self):
        if self.retour_menu:
            self.retour_menu()

    def precharger_graphiques(self):
        def charger_modules():
            try:
                from matplotlib.figure import Figure
                from matplotlib.backends.backend_agg import FigureCanvasAgg

                figure = Figure(figsize=(2, 2), dpi=80)
                canvas = FigureCanvasAgg(figure)
                axe = figure.add_subplot(111)
                axe.plot([0, 1], [0, 1])
                canvas.draw()
            except Exception:
                pass

        threading.Thread(
            target=charger_modules,
            daemon=True
        ).start()

    # --------------------------------------------------------
    # BANNIERE LABORATOIRE AVEC BOUTON DE RETOUR
    # --------------------------------------------------------

    def afficher_banniere(self):
        hauteur_banniere = HAUTEUR_BANNIERE
        padx_banniere = 22
        largeur_banniere = LARGEUR - 2 * padx_banniere

        cadre = tk.Frame(
            self.root,
            bg="#eaf4fc",
            height=hauteur_banniere,
            highlightthickness=1,
            highlightbackground="#d2e4f2"
        )
        cadre.pack(
            fill="x",
            padx=padx_banniere,
            pady=(22, 12)
        )
        cadre.pack_propagate(False)

        chemin_image = chemin_ressource(
            FICHIER_BANNIERE_LABORATOIRE
        )

        if os.path.isfile(chemin_image):
            try:
                image_originale = Image.open(chemin_image)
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

                self.image_banniere_laboratoire = (
                    ImageTk.PhotoImage(image_redimensionnee)
                )

                tk.Label(
                    cadre,
                    image=self.image_banniere_laboratoire,
                    bg="#eaf4fc",
                    bd=0,
                    highlightthickness=0
                ).pack(
                    fill="both",
                    expand=True
                )

            except Exception:
                tk.Label(
                    cadre,
                    text="LABORATOIRE",
                    font=("Segoe UI", 21, "bold"),
                    fg=BLEU,
                    bg="#eaf4fc"
                ).pack(expand=True)

        else:
            tk.Label(
                cadre,
                text="LABORATOIRE",
                font=("Segoe UI", 21, "bold"),
                fg=BLEU,
                bg="#eaf4fc"
            ).pack(expand=True)

        # Bouton placé PAR-DESSUS l'image, en haut à gauche.
        bouton_retour = tk.Button(
            cadre,
            text="↩  Retour au menu",
            command=self.revenir_menu,
            font=("Segoe UI", 10, "bold"),
            fg=BLEU_FONCE,
            bg="white",
            activebackground="#dceeff",
            activeforeground=BLEU_FONCE,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=14,
            pady=7
        )
        bouton_retour.place(
            x=12,
            y=12
        )

    # --------------------------------------------------------
    # ICONES
    # --------------------------------------------------------

    def creer_icone(self, type_icone):
        image = Image.new(
            "RGBA",
            (36, 36),
            (255, 255, 255, 0)
        )
        dessin = ImageDraw.Draw(image)
        bleu, clair = "#1674bd", "#dceeff"

        if type_icone == "importer":
            dessin.rounded_rectangle(
                (11, 3, 25, 22),
                radius=3,
                outline=bleu,
                width=3
            )
            dessin.line(
                (18, 12, 18, 29),
                fill=bleu,
                width=4
            )
            dessin.polygon(
                [(9, 22), (18, 32), (27, 22)],
                fill=bleu
            )
            dessin.line(
                (7, 34, 29, 34),
                fill=bleu,
                width=3
            )

        elif type_icone == "ouvrir":
            dessin.polygon(
                [
                    (3, 10), (15, 10), (19, 14),
                    (33, 14), (31, 31), (4, 31)
                ],
                fill=clair,
                outline=bleu
            )
            dessin.line(
                (3, 14, 33, 14),
                fill=bleu,
                width=3
            )

        elif type_icone == "enregistrer":
            dessin.rounded_rectangle(
                (4, 4, 32, 32),
                radius=3,
                fill=clair,
                outline=bleu,
                width=3
            )
            dessin.rectangle(
                (10, 5, 26, 15),
                fill=bleu,
                outline=bleu
            )
            dessin.rectangle(
                (10, 21, 26, 30),
                fill="white",
                outline=bleu,
                width=2
            )

        elif type_icone == "supprimer":
            dessin.rectangle(
                (10, 11, 27, 32),
                fill=clair,
                outline=bleu,
                width=2
            )
            dessin.rectangle(
                (7, 7, 30, 11),
                fill=bleu
            )
            dessin.rectangle(
                (13, 3, 24, 6),
                fill=bleu
            )
            dessin.line(
                (15, 15, 15, 28),
                fill=bleu,
                width=2
            )
            dessin.line(
                (22, 15, 22, 28),
                fill=bleu,
                width=2
            )

        elif type_icone == "graphique":
            dessin.rectangle(
                (4, 22, 10, 32),
                fill=bleu
            )
            dessin.rectangle(
                (14, 14, 20, 32),
                fill=bleu
            )
            dessin.rectangle(
                (24, 5, 30, 32),
                fill=bleu
            )
            dessin.line(
                (3, 33, 33, 33),
                fill=bleu,
                width=2
            )

        return ImageTk.PhotoImage(image)

    # --------------------------------------------------------
    # PARAMETRES
    # --------------------------------------------------------

    def charger_parametres(self):
        try:
            with open(
                FICHIER_PARAMETRES,
                "r",
                encoding="utf-8"
            ) as f:
                self.parametres = json.load(f)
        except Exception:
            self.parametres = {}

    def enregistrer_parametres(self):
        try:
            with open(
                FICHIER_PARAMETRES,
                "w",
                encoding="utf-8"
            ) as f:
                json.dump(
                    self.parametres,
                    f,
                    ensure_ascii=False,
                    indent=2
                )
        except Exception:
            pass

    def memoriser_fichier(self):
        self.parametres["dernier_fichier"] = self.fichier
        self.enregistrer_parametres()

    # --------------------------------------------------------
    # INTERFACE
    # --------------------------------------------------------

    def creer_interface(self):
        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Blanc.TFrame",
            background="white"
        )
        style.configure(
            "Blanc.TLabelframe",
            background="white"
        )
        style.configure(
            "Blanc.TLabelframe.Label",
            background="white",
            foreground="#202020",
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "Blanc.TLabel",
            background="white",
            foreground="#202020"
        )
        style.configure(
            "Blanc.TEntry",
            fieldbackground="white",
            foreground="#202020"
        )

        style.configure(
            "Bleu.TButton",
            background="#dceeff",
            foreground="#145a8d",
            padding=(12, 7),
            font=("Segoe UI", 10, "bold")
        )
        style.map(
            "Bleu.TButton",
            background=[
                ("active", "#c5e3fb"),
                ("pressed", "#afd7f5")
            ],
            foreground=[
                ("disabled", "#8a9aa8")
            ]
        )

        style.configure(
            "ActionBlanche.TButton",
            background="white",
            foreground="#145a8d",
            padding=(8, 7),
            font=("Segoe UI", 9, "bold"),
            bordercolor="#e8e8e8",
            lightcolor="white",
            darkcolor="white",
            relief="flat"
        )
        style.map(
            "ActionBlanche.TButton",
            background=[
                ("active", "#f3f8fc"),
                ("pressed", "#eaf4fc")
            ],
            foreground=[
                ("active", "#145a8d"),
                ("pressed", "#145a8d")
            ]
        )

        style.configure(
            "Clair.Vertical.TScrollbar",
            background="#f5f5f5",
            troughcolor="#fcfcfc",
            bordercolor="#fcfcfc",
            arrowcolor="#d8d8d8",
            lightcolor="#f5f5f5",
            darkcolor="#f5f5f5",
            relief="flat"
        )

        self.afficher_banniere()

        formulaire = ttk.LabelFrame(
            self.root,
            text="Nouveau bilan",
            padding=10,
            style="Blanc.TLabelframe"
        )
        formulaire.pack(
            fill="x",
            padx=10,
            pady=5
        )

        for colonne, champ in enumerate(CHAMPS):
            formulaire.grid_columnconfigure(
                colonne,
                weight=1,
                uniform="champs"
            )

            ttk.Label(
                formulaire,
                text=champ,
                style="Blanc.TLabel",
                anchor="center"
            ).grid(
                row=0,
                column=colonne,
                padx=5,
                pady=5,
                sticky="ew"
            )

            entree = ttk.Entry(
                formulaire,
                width=14,
                style="Blanc.TEntry"
            )
            entree.grid(
                row=1,
                column=colonne,
                padx=5,
                pady=5,
                sticky="ew"
            )
            self.entrees[champ] = entree

        for index, champ in enumerate(CHAMPS):
            if index < len(CHAMPS) - 1:
                suivant = CHAMPS[index + 1]
                self.entrees[champ].bind(
                    "<Return>",
                    lambda event, nom=suivant:
                    self.focus_champ(nom)
                )
            else:
                self.entrees[champ].bind(
                    "<Return>",
                    lambda event: self.action_formulaire()
                )

        self.bouton_ajouter = ttk.Button(
            formulaire,
            text="Ajouter le bilan",
            command=self.action_formulaire,
            style="Bleu.TButton"
        )
        self.bouton_ajouter.grid(
            row=2,
            column=0,
            columnspan=4,
            pady=10
        )

        self.bouton_annuler = ttk.Button(
            formulaire,
            text="Annuler la modification",
            command=self.annuler_modification,
            state="disabled",
            style="Bleu.TButton"
        )
        self.bouton_annuler.grid(
            row=2,
            column=4,
            columnspan=3,
            pady=10,
            padx=(0, 150)
        )

        cadre = ttk.LabelFrame(
            self.root,
            text="Historique des bilans",
            padding=10,
            style="Blanc.TLabelframe"
        )
        cadre.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=5
        )

        style.configure(
            "Historique.Treeview",
            rowheight=25,
            font=("Segoe UI", 10),
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#202020"
        )
        style.configure(
            "Historique.Treeview.Heading",
            background="#cfe8fb",
            foreground="#145a8d",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=(5, 7)
        )

        colonnes = [c.lower() for c in CHAMPS]

        self.tableau = ttk.Treeview(
            cadre,
            columns=colonnes,
            show="headings",
            selectmode="browse",
            style="Historique.Treeview"
        )

        for champ in CHAMPS:
            self.tableau.heading(
                champ.lower(),
                text=champ
            )
            self.tableau.column(
                champ.lower(),
                width=120,
                minwidth=60,
                anchor="center",
                stretch=True
            )

        barre_defilement = ttk.Scrollbar(
            cadre,
            orient="vertical",
            command=self.tableau.yview,
            style="Clair.Vertical.TScrollbar"
        )
        self.tableau.configure(
            yscrollcommand=barre_defilement.set
        )

        self.tableau.pack(
            side="left",
            fill="both",
            expand=True
        )
        barre_defilement.pack(
            side="right",
            fill="y"
        )

        self.tableau.bind(
            "<<TreeviewSelect>>",
            self.charger_bilan_a_modifier
        )

        boutons = ttk.Frame(
            self.root,
            style="Blanc.TFrame"
        )
        boutons.pack(
            fill="x",
            padx=10,
            pady=8
        )

        definitions = [
            ("importer", "Importer CSV", self.importer_csv),
            ("ouvrir", "Ouvrir un fichier", self.ouvrir),
            ("enregistrer", "Enregistrer", self.enregistrer),
            ("supprimer", "Supprimer le bilan sélectionné", self.supprimer),
            ("graphique", "Voir les graphiques", self.afficher_graphiques)
        ]

        for cle, texte, commande in definitions:
            self.icones_boutons[cle] = self.creer_icone(cle)

            ttk.Button(
                boutons,
                text=texte,
                image=self.icones_boutons[cle],
                compound="left",
                command=commande,
                style="ActionBlanche.TButton",
                takefocus=False
            ).pack(
                side="left",
                fill="x",
                expand=True,
                padx=4,
                ipady=7
            )

        self.statut = ttk.Label(
            self.root,
            text="Aucun fichier ouvert",
            style="Blanc.TLabel"
        )
        self.statut.pack(pady=5)

    # --------------------------------------------------------
    # IMPORT CSV
    # --------------------------------------------------------

    def importer_csv(self):
        chemin = filedialog.askopenfilename(
            title="Importer les données Google Sheets",
            filetypes=[
                ("Fichiers CSV", "*.csv"),
                ("Tous les fichiers", "*.*")
            ]
        )

        if not chemin:
            return

        if not messagebox.askyesno(
            "Remplacer les données",
            "Cette importation va remplacer tous les bilans actuellement affichés.\n\nSouhaitez-vous continuer ?"
        ):
            return

        try:
            with open(
                chemin,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as fichier_csv:

                extrait = fichier_csv.read(4096)
                fichier_csv.seek(0)

                try:
                    dialecte = csv.Sniffer().sniff(
                        extrait,
                        delimiters=",;"
                    )
                except csv.Error:
                    dialecte = csv.excel

                lecteur = csv.DictReader(
                    fichier_csv,
                    dialect=dialecte
                )

                if not lecteur.fieldnames:
                    raise ValueError(
                        "Le fichier CSV ne contient pas d'en-têtes."
                    )

                entetes = [
                    (nom or "").strip()
                    for nom in lecteur.fieldnames
                ]

                if entetes != CHAMPS:
                    raise ValueError(
                        "Les colonnes du fichier ne correspondent pas à celles de l'application.\n\n"
                        "Colonnes attendues :\n"
                        + " ; ".join(CHAMPS)
                        + "\n\nColonnes trouvées :\n"
                        + " ; ".join(entetes)
                    )

                nouveaux_bilans = []

                for numero, ligne in enumerate(
                    lecteur,
                    start=2
                ):
                    bilan = {
                        champ: (
                            ligne.get(champ, "") or ""
                        ).strip()
                        for champ in CHAMPS
                    }

                    if not any(bilan.values()):
                        continue

                    if not bilan["Date"]:
                        raise ValueError(
                            f"La date est manquante à la ligne {numero}."
                        )

                    nouveaux_bilans.append(bilan)

            if not nouveaux_bilans:
                raise ValueError(
                    "Aucun bilan n'a été trouvé dans le fichier."
                )

            self.bilans = nouveaux_bilans
            self.trier_bilans()
            self.actualiser()
            self.vider_formulaire()
            self.fichier = None

            self.statut.config(
                text=f"{len(self.bilans)} bilans importés depuis le CSV."
            )

            messagebox.showinfo(
                "Importation terminée",
                f"{len(self.bilans)} bilans ont été importés avec succès.\n\n"
                "Pensez maintenant à cliquer sur Enregistrer pour sauvegarder les données sur votre PC."
            )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur d'importation",
                "Le fichier n'a pas pu être importé.\n\n"
                + str(erreur)
            )

    # --------------------------------------------------------
    # DATES ET TRI
    # --------------------------------------------------------

    def cle_date(self, bilan):
        valeur = str(
            bilan.get("Date", "")
        ).strip()

        for fmt in (
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d.%m.%Y"
        ):
            try:
                return (
                    0,
                    datetime.strptime(valeur, fmt)
                )
            except ValueError:
                pass

        return (1, valeur)

    def date_objet(self, valeur):
        valeur = str(valeur).strip()

        for fmt in (
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d.%m.%Y"
        ):
            try:
                return datetime.strptime(valeur, fmt)
            except ValueError:
                pass

        return None

    def trier_bilans(self):
        self.bilans.sort(key=self.cle_date)

    def valeur_numerique(self, valeur):
        try:
            return float(
                str(valeur).strip().replace(",", ".")
            )
        except (ValueError, TypeError):
            return None

    # --------------------------------------------------------
    # HISTORIQUE
    # --------------------------------------------------------

    def actualiser(self):
        for element in self.tableau.get_children():
            self.tableau.delete(element)

        for index, bilan in enumerate(self.bilans):
            valeurs = [
                bilan.get(champ, "")
                for champ in CHAMPS
            ]
            self.tableau.insert(
                "",
                "end",
                iid=str(index),
                values=valeurs
            )

    def afficher_dernier_bilan(self):
        if not self.bilans:
            return

        dernier_index = len(self.bilans) - 1
        dernier_id = str(dernier_index)

        self.tableau.see(dernier_id)
        self.tableau.focus(dernier_id)

    # --------------------------------------------------------
    # FORMULAIRE
    # --------------------------------------------------------

    def focus_champ(self, nom):
        self.entrees[nom].focus_set()
        return "break"

    def lire_formulaire(self):
        return {
            champ: self.entrees[champ].get().strip()
            for champ in CHAMPS
        }

    def vider_formulaire(self):
        for entree in self.entrees.values():
            entree.delete(0, tk.END)

        self.index_modification = None
        self.bouton_ajouter.config(
            text="Ajouter le bilan"
        )
        self.bouton_annuler.config(
            state="disabled"
        )

    def action_formulaire(self):
        if self.index_modification is not None:
            return self.valider_modification()

        return self.ajouter()

    def ajouter(self):
        bilan = self.lire_formulaire()

        if not bilan["Date"]:
            messagebox.showwarning(
                "Date manquante",
                "Merci de renseigner la date."
            )
            self.entrees["Date"].focus_set()
            return "break"

        self.bilans.append(bilan)
        self.trier_bilans()
        self.actualiser()
        self.vider_formulaire()

        self.statut.config(
            text="Bilan ajouté. Pensez à enregistrer."
        )

        return "break"

    def charger_bilan_a_modifier(self, evenement=None):
        selection = self.tableau.selection()

        if not selection:
            return

        index = int(selection[0])
        bilan = self.bilans[index]

        for champ in CHAMPS:
            self.entrees[champ].delete(0, tk.END)
            self.entrees[champ].insert(
                0,
                str(bilan.get(champ, ""))
            )

        self.index_modification = index

        self.bouton_ajouter.config(
            text="Valider la modification"
        )
        self.bouton_annuler.config(
            state="normal"
        )

        self.entrees["Date"].focus_set()

        self.statut.config(
            text="Modification du bilan sélectionné"
        )

    def valider_modification(self):
        bilan = self.lire_formulaire()

        if not bilan["Date"]:
            messagebox.showwarning(
                "Date manquante",
                "Merci de renseigner la date."
            )
            self.entrees["Date"].focus_set()
            return "break"

        if self.index_modification is None:
            return self.ajouter()

        self.bilans[self.index_modification] = bilan
        self.trier_bilans()
        self.actualiser()
        self.vider_formulaire()

        self.statut.config(
            text="Bilan modifié. Pensez à enregistrer."
        )

        return "break"

    def annuler_modification(self):
        self.vider_formulaire()
        self.tableau.selection_remove(
            self.tableau.selection()
        )
        self.statut.config(
            text="Modification annulée."
        )

    # --------------------------------------------------------
    # CHARGEMENT ET SAUVEGARDE JSON
    # --------------------------------------------------------

    def charger_dernier_fichier(self):
        chemin = self.parametres.get(
            "dernier_fichier"
        )

        if not chemin or not os.path.isfile(chemin):
            return

        try:
            with open(
                chemin,
                "r",
                encoding="utf-8"
            ) as f:
                donnees = json.load(f)

            if isinstance(donnees, list):
                self.bilans = donnees
                self.fichier = chemin
                self.trier_bilans()
                self.actualiser()
                self.afficher_dernier_bilan()

                self.statut.config(
                    text="Fichier chargé : "
                    + os.path.basename(chemin)
                )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur de chargement",
                str(erreur)
            )

    def ouvrir(self):
        chemin = filedialog.askopenfilename(
            title="Ouvrir les bilans",
            filetypes=[
                ("Fichiers JSON", "*.json")
            ]
        )

        if not chemin:
            return

        try:
            with open(
                chemin,
                "r",
                encoding="utf-8"
            ) as f:
                donnees = json.load(f)

            if not isinstance(donnees, list):
                raise ValueError(
                    "Format de fichier incorrect."
                )

            self.bilans = donnees
            self.fichier = chemin
            self.trier_bilans()
            self.actualiser()
            self.memoriser_fichier()
            self.vider_formulaire()
            self.afficher_dernier_bilan()

            self.statut.config(
                text="Fichier ouvert : "
                + os.path.basename(chemin)
            )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur",
                str(erreur)
            )

    def enregistrer(self):
        if not self.fichier:
            chemin = filedialog.asksaveasfilename(
                title="Enregistrer les bilans",
                defaultextension=".json",
                initialfile="laboratoire.json",
                filetypes=[
                    ("Fichiers JSON", "*.json")
                ]
            )

            if not chemin:
                return

            self.fichier = chemin

        try:
            with open(
                self.fichier,
                "w",
                encoding="utf-8"
            ) as f:
                json.dump(
                    self.bilans,
                    f,
                    ensure_ascii=False,
                    indent=2
                )

            self.memoriser_fichier()

            self.statut.config(
                text="Bilans enregistrés sur votre PC."
            )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur",
                str(erreur)
            )

    def memoriser_fichier(self):
        self.parametres["dernier_fichier"] = self.fichier
        self.enregistrer_parametres()

    # --------------------------------------------------------
    # SUPPRESSION
    # --------------------------------------------------------

    def supprimer(self):
        selection = self.tableau.selection()

        if not selection:
            messagebox.showinfo(
                "Sélection",
                "Sélectionnez d'abord un bilan."
            )
            return

        if not messagebox.askyesno(
            "Confirmation",
            "Supprimer le bilan sélectionné ?"
        ):
            return

        del self.bilans[int(selection[0])]

        self.vider_formulaire()
        self.actualiser()

        self.statut.config(
            text="Bilan supprimé. Pensez à enregistrer."
        )

    # --------------------------------------------------------
    # GRAPHIQUES
    # --------------------------------------------------------

    def afficher_graphiques(self):
        if not self.bilans:
            messagebox.showinfo(
                "Graphiques",
                "Aucun bilan à afficher."
            )
            return

        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            import matplotlib.dates as mdates

        except Exception as erreur:
            messagebox.showerror(
                "Erreur graphique",
                "Impossible de charger le module graphique :\n"
                + str(erreur)
            )
            return

        bilans_tries = sorted(
            self.bilans,
            key=self.cle_date
        )

        points = []

        for bilan in bilans_tries:
            date = self.date_objet(
                bilan.get("Date", "")
            )

            if date is not None:
                points.append((date, bilan))

        if not points:
            messagebox.showinfo(
                "Graphiques",
                "Aucune date reconnue. Utilisez le format JJ/MM/AAAA."
            )
            return

        fenetre = tk.Toplevel(self.root)
        fenetre.title(
            "Évolution HG - LDL - CHL"
        )
        fenetre.geometry("1100x700")
        fenetre.minsize(800, 550)

        figure = Figure(
            figsize=(11, 6),
            dpi=100
        )
        axe = figure.add_subplot(111)

        nombre_courbes = 0

        couleurs_courbes = {
            "HG": "#1f77b4",
            "LDL": "#ff0000",
            "CHL": "#ff7f0e"
        }

        for champ in CHAMPS_GRAPHIQUE:
            valeurs_x = []
            valeurs_y = []

            for date, bilan in points:
                valeur = self.valeur_numerique(
                    bilan.get(champ, "")
                )

                if valeur is not None:
                    valeurs_x.append(date)
                    valeurs_y.append(valeur)

            if valeurs_y:
                axe.plot(
                    valeurs_x,
                    valeurs_y,
                    linewidth=2,
                    color=couleurs_courbes[champ],
                    label=champ
                )
                nombre_courbes += 1

        if nombre_courbes == 0:
            fenetre.destroy()
            messagebox.showinfo(
                "Graphiques",
                "Aucune valeur numérique HG, LDL ou CHL à afficher."
            )
            return

        axe.set_title("Évolution")
        axe.set_xlabel("")
        axe.set_ylabel("")

        axe.xaxis.set_major_locator(
            mdates.YearLocator()
        )
        axe.xaxis.set_major_formatter(
            mdates.DateFormatter("%Y")
        )

        axe.tick_params(
            axis="x",
            labelsize=9,
            rotation=45
        )

        for etiquette in axe.get_xticklabels():
            etiquette.set_rotation(45)
            etiquette.set_horizontalalignment("right")

        axe.tick_params(
            axis="y",
            labelsize=9
        )
        axe.grid(
            True,
            linestyle="--",
            alpha=0.5
        )
        axe.legend()

        marges = {
            "gauche": 0.10,
            "droite": 0.95,
            "bas": 0.25,
            "haut": 0.90
        }

        marges.update(
            self.parametres.get(
                "marges_graphique",
                {}
            )
        )

        figure.subplots_adjust(
            left=marges["gauche"],
            right=marges["droite"],
            bottom=marges["bas"],
            top=marges["haut"]
        )

        cadre_commandes = tk.Frame(
            fenetre,
            bg="#cfe8fb"
        )
        cadre_commandes.pack(
            side="top",
            fill="x",
            padx=8,
            pady=6
        )

        canvas = FigureCanvasTkAgg(
            figure,
            master=fenetre
        )

        def regler_marges():
            dialogue = tk.Toplevel(fenetre)
            dialogue.title(
                "Réglage des marges du graphique"
            )
            dialogue.resizable(False, False)
            dialogue.transient(fenetre)
            dialogue.grab_set()

            variables = {}

            reglages = [
                ("Marge gauche", "gauche", 0.05, 0.35),
                ("Marge droite", "droite", 0.65, 0.99),
                ("Marge basse", "bas", 0.05, 0.45),
                ("Marge haute", "haut", 0.60, 0.99)
            ]

            for ligne, (
                titre,
                cle,
                minimum,
                maximum
            ) in enumerate(reglages):

                ttk.Label(
                    dialogue,
                    text=titre
                ).grid(
                    row=ligne,
                    column=0,
                    padx=10,
                    pady=8,
                    sticky="w"
                )

                variable = tk.DoubleVar(
                    value=marges[cle]
                )
                variables[cle] = variable

                tk.Scale(
                    dialogue,
                    variable=variable,
                    from_=minimum,
                    to=maximum,
                    resolution=0.01,
                    orient="horizontal",
                    length=300
                ).grid(
                    row=ligne,
                    column=1,
                    padx=10,
                    pady=5
                )

            def appliquer():
                nouvelles = {
                    cle: variable.get()
                    for cle, variable in variables.items()
                }

                if nouvelles["gauche"] >= nouvelles["droite"]:
                    messagebox.showwarning(
                        "Réglage incorrect",
                        "La marge gauche doit être inférieure à la marge droite."
                    )
                    return

                if nouvelles["bas"] >= nouvelles["haut"]:
                    messagebox.showwarning(
                        "Réglage incorrect",
                        "La marge basse doit être inférieure à la marge haute."
                    )
                    return

                marges.update(nouvelles)

                figure.subplots_adjust(
                    left=marges["gauche"],
                    right=marges["droite"],
                    bottom=marges["bas"],
                    top=marges["haut"]
                )

                canvas.draw_idle()
                dialogue.destroy()

            ttk.Button(
                dialogue,
                text="Appliquer",
                command=appliquer
            ).grid(
                row=4,
                column=0,
                pady=12
            )

            ttk.Button(
                dialogue,
                text="Fermer",
                command=dialogue.destroy
            ).grid(
                row=4,
                column=1,
                pady=12
            )

        style_graphique = ttk.Style()

        style_graphique.configure(
            "MargesBlanc.TButton",
            background="white",
            foreground="#145a8d",
            padding=(12, 7),
            font=("Segoe UI", 10, "bold"),
            bordercolor="#e8e8e8",
            relief="flat"
        )

        style_graphique.map(
            "MargesBlanc.TButton",
            background=[
                ("active", "#f3f8fc"),
                ("pressed", "#eaf4fc")
            ],
            foreground=[
                ("active", "#145a8d"),
                ("pressed", "#145a8d")
            ]
        )

        ttk.Button(
            cadre_commandes,
            text="Marges",
            command=regler_marges,
            style="MargesBlanc.TButton"
        ).pack(
            side="left",
            padx=5,
            pady=4
        )

        canvas.draw()

        canvas.get_tk_widget().pack(
            side="top",
            fill="both",
            expand=True
        )

        def fermer_graphique():
            self.parametres["marges_graphique"] = marges
            self.enregistrer_parametres()
            fenetre.destroy()

        fenetre.protocol(
            "WM_DELETE_WINDOW",
            fermer_graphique
        )


# ============================================================
# DEMARRAGE
# ============================================================

if __name__ == "__main__":
    fenetre = tk.Tk()
    application = MenuPrincipal(fenetre)
    fenetre.mainloop()
```[cite: 1]

*Note :* pensez à supprimer `from poubelles import PoubellesPage` si vous avez retiré `poubelles.py` de votre dépôt, sinon Python lèvera une erreur `ModuleNotFoundError` au lancement[cite: 1].
