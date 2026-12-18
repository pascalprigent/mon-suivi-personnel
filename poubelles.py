import json
import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk


MOIS = [
    "Janvier", "Février", "Mars", "Avril",
    "Mai", "Juin", "Juillet", "Août",
    "Septembre", "Octobre", "Novembre", "Décembre"
]

COLONNES = ("Vert", "Jaune", "DPT")
INDICATEURS = ("Max", "Total", "Solde")
FICHIER_BANNIERE = "Bannière_Poubelles.png"

VERT_FONCE = "#1b5e20"
VERT_ICONE = "#2e7d32"
VERT_CLAIR_ICONE = "#e8f5e9"


def dossier_application():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


def chemin_donnees_defaut():
    return os.path.join(dossier_application(), "poubelles.json")


def chemin_parametres_poubelles():
    return os.path.join(dossier_application(), "parametres_poubelles.json")


def chemin_ressource(nom):
    dossier_script = os.path.dirname(os.path.abspath(__file__))
    variantes = [
        nom,
        nom.replace("è", "e"),
        nom.replace("e", "è"),
        nom.lower(),
    ]
    candidats = []
    for variante in variantes:
        candidats.extend([
            os.path.join(dossier_script, variante),
            os.path.join(getattr(sys, "_MEIPASS", dossier_script), variante),
            os.path.join(os.getcwd(), variante),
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
    w = toplevel.winfo_screenwidth()
    h = toplevel.winfo_screenheight()
    toplevel.geometry(f"{w}x{h}+0+0")


class PoubellesPage:

    def __init__(self, root, retour_menu=None):
        self.root = root
        self.retour_menu = retour_menu
        self.fichier_defaut = chemin_donnees_defaut()
        self.fichier = self.charger_dernier_chemin() or self.fichier_defaut

        self.image_banniere = None
        self.image_banniere_originale = None
        self.largeur_banniere = 0
        self.redimensionnement_en_attente = None
        self.icone_enregistrer = None

        self.donnees = {
            mois: {col: "" for col in COLONNES}
            for mois in MOIS
        }

        self.maximums = {col: "" for col in COLONNES}
        self.edition = None
        self.zones_cliquables = []

        self.charger_donnees()
        self.creer_interface()
        self.actualiser_totaux()
        self.configurer_fermeture_fenetre()
        maximiser_fenetre(self.root)

    def fermer_vers_menu(self):
        self.annuler_edition()
        if callable(self.retour_menu):
            self.retour_menu()
        else:
            try:
                self.root.winfo_toplevel().destroy()
            except Exception:
                pass

    def configurer_fermeture_fenetre(self):
        try:
            fenetre = self.root.winfo_toplevel()
            fenetre.protocol("WM_DELETE_WINDOW", self.fermer_vers_menu)
        except Exception:
            pass

    # --------------------------------------------------------
    # BANNIERE & ICONE
    # --------------------------------------------------------

    def sur_clic_banniere(self, evenement=None):
        self.fermer_vers_menu()

    def afficher_banniere(self, parent):
        chemin = chemin_ressource(FICHIER_BANNIERE)

        self.label_banniere = tk.Label(
            parent,
            bg="white",
            bd=0,
            highlightthickness=0,
            cursor="hand2" if callable(self.retour_menu) else ""
        )

        self.label_banniere.pack(
            fill="x",
            padx=0,
            pady=(0, 2)
        )

        if callable(self.retour_menu):
            self.label_banniere.bind(
                "<Button-1>",
                self.sur_clic_banniere
            )

        if os.path.isfile(chemin):
            try:
                with Image.open(chemin) as image:
                    self.image_banniere_originale = image.convert("RGBA")

                largeur_initiale = (
                    self.root.winfo_width()
                    if self.root.winfo_width() > 10
                    else max(400, self.root.winfo_screenwidth())
                )
                self.appliquer_redimensionnement(largeur_initiale, forcer=True)

                self.label_banniere.bind(
                    "<Configure>",
                    self.redimensionner_banniere
                )

            except Exception as erreur:
                messagebox.showwarning(
                    "Bannière",
                    "La bannière n'a pas pu être affichée.\n\n"
                    + str(erreur),
                    parent=self.root
                )

    def creer_icone_enregistrer(self):
        image = Image.new("RGBA", (24, 24), (255, 255, 255, 0))
        dessin = ImageDraw.Draw(image)
        vert = VERT_ICONE
        clair = VERT_CLAIR_ICONE

        dessin.rounded_rectangle((2, 2, 22, 22), radius=3, fill=clair, outline=vert, width=2)
        dessin.rectangle((6, 3, 18, 10), fill=vert, outline=vert)
        dessin.rectangle((6, 14, 18, 20), fill="white", outline=vert, width=1)
        return ImageTk.PhotoImage(image)

    def redimensionner_banniere(self, evenement):
        if self.image_banniere_originale is None:
            return

        largeur = evenement.width

        if largeur <= 1 or abs(largeur - self.largeur_banniere) < 4:
            return

        if self.redimensionnement_en_attente is not None:
            self.label_banniere.after_cancel(
                self.redimensionnement_en_attente
            )

        self.redimensionnement_en_attente = (
            self.label_banniere.after(
                80,
                lambda l=largeur: self.appliquer_redimensionnement(l)
            )
        )

    def appliquer_redimensionnement(self, largeur, forcer=False):
        self.redimensionnement_en_attente = None

        if self.image_banniere_originale is None:
            return

        if largeur <= 1 or (not forcer and abs(largeur - self.largeur_banniere) < 4):
            return

        self.largeur_banniere = largeur

        image = self.image_banniere_originale
        hauteur = max(1, int(image.height * largeur / image.width))

        image_redimensionnee = image.resize(
            (largeur, hauteur),
            getattr(Image, "Resampling", Image).BILINEAR
        )

        self.image_banniere = ImageTk.PhotoImage(image_redimensionnee)

        self.label_banniere.config(
            image=self.image_banniere,
            height=hauteur
        )

    # --------------------------------------------------------
    # INTERFACE
    # --------------------------------------------------------

    def creer_interface(self):
        principal = tk.Frame(
            self.root,
            bg="white"
        )

        principal.pack(
            fill="both",
            expand=True,
            padx=0,
            pady=(0, 4)
        )

        self.afficher_banniere(principal)

        ligne_titre = tk.Frame(principal, bg="white")
        ligne_titre.pack(pady=(2, 4))

        tk.Label(
            ligne_titre,
            text="SUIVI DES COLLECTES",
            font=("Segoe UI", 18, "bold"),
            fg="#794126",
            bg="white"
        ).pack(side="left")

        self.icone_enregistrer = self.creer_icone_enregistrer()
        tk.Button(
            ligne_titre,
            text="Enregistrer",
            image=self.icone_enregistrer,
            compound="left",
            command=self.enregistrer_sous,
            font=("Segoe UI", 9, "bold"),
            fg=VERT_FONCE,
            bg="white",
            activebackground="#f1f8f2",
            activeforeground=VERT_FONCE,
            relief="solid",
            bd=1,
            highlightbackground="#dcdcdc",
            cursor="hand2",
            padx=10,
            pady=4
        ).pack(side="left", padx=(14, 0))

        self.canvas = tk.Canvas(
            principal,
            bg="white",
            bd=0,
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True, padx=8)

        self.canvas.bind("<Configure>", lambda e: self.redessiner_tout())
        self.canvas.bind("<Double-1>", self.sur_double_clic)

        self.statut = tk.Label(
            principal,
            text=f"Enregistrement manuel · Fichier : {self.fichier}",
            font=("Segoe UI", 8),
            fg="#777777",
            bg="white"
        )

        self.statut.pack(
            anchor="w",
            padx=8,
            pady=(2, 0)
        )

        self.redessiner_tout()

    # --------------------------------------------------------
    # DESSIN DES TABLEAUX SUR CANVAS
    # --------------------------------------------------------

    @staticmethod
    def _couleurs_colonne(nom):
        if nom == "Vert":
            return "#e2f2df", "#27823b"
        if nom == "Jaune":
            return "#fff6cf", "#b28a00"
        return "white", "#333333"

    def _dessiner_ligne(
        self,
        x0,
        y0,
        largeur_totale,
        hauteur_ligne,
        valeurs,
        fonds,
        couleurs,
        gras_par_colonne,
        actions_par_colonne=None
    ):
        nb_cols = len(valeurs)
        largeur_col = largeur_totale / nb_cols
        y1 = y0 + hauteur_ligne

        for i in range(nb_cols):
            cx0 = x0 + i * largeur_col
            cx1 = x0 + (i + 1) * largeur_col
            fond = fonds[i]
            couleur = couleurs[i]
            gras = gras_par_colonne[i]

            self.canvas.create_rectangle(
                cx0,
                y0,
                cx1,
                y1,
                fill=fond,
                outline="#c9c9c9",
                width=1
            )

            police = ("Segoe UI", 9, "bold" if gras else "normal")
            self.canvas.create_text(
                (cx0 + cx1) / 2,
                (y0 + y1) / 2,
                text=str(valeurs[i]),
                fill=couleur,
                font=police
            )

            if actions_par_colonne and actions_par_colonne[i] is not None:
                self.zones_cliquables.append(
                    (cx0, y0, cx1, y1, actions_par_colonne[i])
                )

        return y1

    def redessiner_tout(self):
        self.annuler_edition()
        self.canvas.delete("all")
        self.zones_cliquables.clear()

        largeur = max(
            400,
            self.canvas.winfo_width()
            if self.canvas.winfo_width() > 10
            else max(400, self.root.winfo_screenwidth() - 16)
        )

        # Réduit la largeur totale des 4 colonnes de moitié et centre avec des marges blanches
        largeur_tableau = max(220, largeur * 0.5)
        x0 = (largeur - largeur_tableau) / 2

        hauteur_ligne = 24
        y = 2

        # En-tête collectes
        entetes = ("Mois",) + COLONNES
        fonds_entete = []
        couleurs_entete = []
        for nom in entetes:
            f, c = self._couleurs_colonne(nom)
            fonds_entete.append(f)
            couleurs_entete.append(c)

        y = self._dessiner_ligne(
            x0, y, largeur_tableau, hauteur_ligne,
            entetes, fonds_entete, couleurs_entete,
            [True, True, True, True]
        )

        # 12 mois
        for mois in MOIS:
            vals = [mois] + [self.donnees[mois].get(col, "") for col in COLONNES]
            fonds = ["#f5f5f5", "white", "white", "white"]
            couleurs = ["#333333", "#333333", "#333333", "#333333"]
            gras = [True, False, False, False]
            actions = [
                None,
                (mois, COLONNES[0], "collecte"),
                (mois, COLONNES[1], "collecte"),
                (mois, COLONNES[2], "collecte"),
            ]
            y = self._dessiner_ligne(
                x0, y, largeur_tableau, hauteur_ligne,
                vals, fonds, couleurs, gras, actions
            )

        # Espace réduit entre les deux tableaux
        y += 4

        # En-tête récapitulatif (colonnes 2, 3 et 4 en gras)
        entetes_recap = ("RECAPITULATIF",) + COLONNES
        y = self._dessiner_ligne(
            x0, y, largeur_tableau, hauteur_ligne,
            entetes_recap, fonds_entete, couleurs_entete,
            [True, True, True, True]
        )

        # Calcul des totaux et soldes
        totaux = {}
        soldes = {}
        for colonne in COLONNES:
            total = sum(
                self.nombre(self.donnees[mois].get(colonne, ""))
                for mois in MOIS
            )
            maximum = self.nombre(self.maximums.get(colonne, ""))
            solde = (
                self.formater(maximum - total)
                if self.maximums[colonne].strip()
                else ""
            )
            totaux[colonne] = self.formater(total)
            soldes[colonne] = solde

        for indicateur in INDICATEURS:
            if indicateur == "Max":
                vals = ["Max"] + [self.maximums[col] for col in COLONNES]
                actions = [
                    None,
                    ("Max", COLONNES[0], "maximum"),
                    ("Max", COLONNES[1], "maximum"),
                    ("Max", COLONNES[2], "maximum"),
                ]
            elif indicateur == "Total":
                vals = ["Total"] + [totaux[col] for col in COLONNES]
                actions = None
            else:
                vals = ["Solde"] + [soldes[col] for col in COLONNES]
                actions = None

            y = self._dessiner_ligne(
                x0, y, largeur_tableau, hauteur_ligne,
                vals,
                ["#f5f5f5", "white", "white", "white"],
                ["#333333", "#333333", "#333333", "#333333"],
                [True, True, True, True],
                actions
            )

        self.canvas.config(height=int(y + 4))

    # --------------------------------------------------------
    # SAISIE ET MODIFICATION
    # --------------------------------------------------------

    def sur_double_clic(self, evenement):
        x, y = evenement.x, evenement.y
        for x0, y0, x1, y1, action in self.zones_cliquables:
            if x0 <= x <= x1 and y0 <= y <= y1:
                ligne, colonne, type_edition = action
                self.commencer_edition(ligne, colonne, type_edition, (x0, y0, x1, y1))
                break

    def commencer_edition(self, ligne, colonne, type_edition, coords):
        if self.edition is not None:
            self.valider_edition()
            if self.edition is not None:
                return

        if type_edition == "collecte":
            valeur = self.donnees[ligne][colonne]
        else:
            valeur = self.maximums[colonne]

        x0, y0, x1, y1 = coords
        entree = tk.Entry(
            self.canvas,
            justify="center",
            font=("Segoe UI", 9)
        )
        entree.insert(0, valeur)
        entree.place(
            x=x0 + 1,
            y=y0 + 1,
            width=max(20, (x1 - x0) - 2),
            height=max(16, (y1 - y0) - 2)
        )

        self.edition = (entree, type_edition, ligne, colonne)

        entree.focus_set()
        entree.selection_range(0, tk.END)
        entree.bind("<Return>", lambda e: self.valider_edition())
        entree.bind("<Escape>", lambda e: self.annuler_edition())
        entree.bind("<FocusOut>", lambda e: self.valider_edition())

    def valider_edition(self):
        if self.edition is None:
            return

        entree, type_edition, ligne, colonne = self.edition
        valeur = entree.get().strip().replace(",", ".")

        if valeur:
            try:
                float(valeur)
            except ValueError:
                messagebox.showwarning(
                    "Valeur incorrecte",
                    "Saisissez un nombre (les décimales sont acceptées).",
                    parent=self.root
                )
                entree.focus_set()
                return

        self.edition = None
        entree.destroy()

        if type_edition == "collecte":
            self.donnees[ligne][colonne] = valeur
        else:
            self.maximums[colonne] = valeur

        self.redessiner_tout()
        self.statut.config(
            text=f"Modification prise en compte. Cliquez sur Enregistrer pour choisir l'emplacement ({self.fichier})."
        )

    def annuler_edition(self):
        if self.edition is not None:
            entree, _, _, _ = self.edition
            self.edition = None
            try:
                entree.destroy()
            except tk.TclError:
                pass

    # --------------------------------------------------------
    # CALCULS, CHARGEMENT ET ENREGISTREMENT
    # --------------------------------------------------------

    @staticmethod
    def nombre(valeur):
        try:
            return float(str(valeur).replace(",", "."))
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def formater(nombre):
        if abs(nombre - round(nombre)) < 0.0000001:
            return str(int(round(nombre)))

        return (
            f"{nombre:.2f}"
            .rstrip("0")
            .rstrip(".")
            .replace(".", ",")
        )

    def actualiser_tableau(self):
        self.redessiner_tout()

    def actualiser_totaux(self):
        self.redessiner_tout()

    def charger_dernier_chemin(self):
        try:
            with open(chemin_parametres_poubelles(), "r", encoding="utf-8") as f:
                params = json.load(f)
            chemin = params.get("dernier_fichier")
            if chemin and os.path.isfile(chemin):
                return chemin
        except Exception:
            pass
        return None

    def memoriser_chemin(self, chemin):
        try:
            with open(chemin_parametres_poubelles(), "w", encoding="utf-8") as f:
                json.dump({"dernier_fichier": chemin}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def charger_donnees(self):
        try:
            with open(
                self.fichier,
                "r",
                encoding="utf-8"
            ) as fichier:
                contenu = json.load(fichier)

            valeurs = contenu.get("mois", {})

            for mois in MOIS:
                for colonne in COLONNES:
                    self.donnees[mois][colonne] = str(
                        valeurs.get(mois, {}).get(colonne, "")
                    )

            maxima = contenu.get("max", {})

            for colonne in COLONNES:
                self.maximums[colonne] = str(
                    maxima.get(colonne, "")
                )

        except FileNotFoundError:
            pass

        except Exception as erreur:
            messagebox.showwarning(
                "Chargement des collectes",
                "Les données précédentes n'ont pas pu être chargées.\n\n"
                + str(erreur),
                parent=self.root
            )

    def enregistrer_sous(self):
        self.valider_edition()

        dossier_initial = os.path.dirname(self.fichier) if self.fichier else dossier_application()
        nom_initial = os.path.basename(self.fichier) if self.fichier else "poubelles.json"

        chemin = filedialog.asksaveasfilename(
            parent=self.root,
            title="Enregistrer les collectes",
            initialdir=dossier_initial,
            initialfile=nom_initial,
            defaultextension=".json",
            filetypes=[("Fichiers JSON", "*.json"), ("Tous les fichiers", "*.*")]
        )

        if not chemin:
            return

        self.fichier = chemin
        self.enregistrer_donnees(afficher_confirmation=True)

    def enregistrer_donnees(self, afficher_confirmation=False):
        self.valider_edition()
        contenu = {
            "mois": self.donnees,
            "max": self.maximums
        }

        try:
            with open(
                self.fichier,
                "w",
                encoding="utf-8"
            ) as fichier:
                json.dump(
                    contenu,
                    fichier,
                    ensure_ascii=False,
                    indent=2
                )

            self.memoriser_chemin(self.fichier)
            horodatage = datetime.now().strftime("%H:%M:%S")
            self.statut.config(
                text=f"Collectes enregistrées à {horodatage} ({self.fichier})."
            )

            if afficher_confirmation:
                messagebox.showinfo(
                    "Enregistrement",
                    f"Les collectes ont bien été enregistrées.\n\n{self.fichier}",
                    parent=self.root
                )

        except Exception as erreur:
            messagebox.showerror(
                "Enregistrement",
                "Impossible d'enregistrer les collectes.\n\n"
                + str(erreur),
                parent=self.root
            )
