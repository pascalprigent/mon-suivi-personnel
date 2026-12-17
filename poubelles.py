import json
import os
import sys
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk


MOIS = [
    "Janvier", "Février", "Mars", "Avril",
    "Mai", "Juin", "Juillet", "Août",
    "Septembre", "Octobre", "Novembre", "Décembre"
]

COLONNES = ("Vert", "Jaune", "DPT")
FICHIER_BANNIERE = "Bannière_Poubelles.png"


def chemin_donnees():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return os.path.join(dossier, "poubelles.json")


def chemin_ressource(nom):
    dossier_script = os.path.dirname(os.path.abspath(__file__))
    candidats = [
        os.path.join(dossier_script, nom),
        os.path.join(getattr(sys, "_MEIPASS", dossier_script), nom),
        os.path.join(os.getcwd(), nom),
    ]

    for chemin in candidats:
        if os.path.isfile(chemin):
            return chemin

    return candidats[0]


class PoubellesPage:

    def __init__(self, root, retour_menu=None):
        self.root = root
        self.retour_menu = retour_menu
        self.fichier = chemin_donnees()

        self.image_banniere = None
        self.image_banniere_originale = None
        self.largeur_banniere = 0
        self.redimensionnement_en_attente = None

        self.donnees = {
            mois: {col: "" for col in COLONNES}
            for mois in MOIS
        }

        self.maximums = {col: "" for col in COLONNES}
        self.edition = None
        self.cellules = {}
        self.cellules_recap = {}

        self.charger_donnees()
        self.creer_interface()
        self.actualiser_totaux()

    # --------------------------------------------------------
    # CELLULES DES TABLEAUX
    # --------------------------------------------------------

    def creer_cellule(
        self,
        parent,
        texte="",
        fond="white",
        couleur="#333333",
        gras=False
    ):
        cadre = tk.Frame(
            parent,
            bg="#c9c9c9",
            bd=0
        )

        etiquette = tk.Label(
            cadre,
            text=texte,
            bg=fond,
            fg=couleur,
            font=("Segoe UI", 9, "bold" if gras else "normal"),
            anchor="center",
            bd=0,
            padx=1,
            pady=3
        )

        etiquette.pack(
            fill="both",
            expand=True,
            padx=1,
            pady=1
        )

        return cadre, etiquette

    # --------------------------------------------------------
    # BANNIERE
    # --------------------------------------------------------

    def afficher_banniere(self, parent):
        chemin = chemin_ressource(FICHIER_BANNIERE)

        self.label_banniere = tk.Label(
            parent,
            bg="white",
            bd=0,
            highlightthickness=0
        )

        self.label_banniere.pack(
            fill="x",
            pady=(0, 3)
        )

        if os.path.isfile(chemin):
            try:
                with Image.open(chemin) as image:
                    self.image_banniere_originale = image.convert("RGBA")

                # Calcul immédiat avant le premier affichage pour éviter un flash différé
                largeur_initiale = max(
                    1,
                    self.root.winfo_width() - 16
                    if self.root.winfo_width() > 1
                    else self.root.winfo_reqwidth() - 16
                )
                if largeur_initiale > 10:
                    self.appliquer_redimensionnement(largeur_initiale)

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

    def appliquer_redimensionnement(self, largeur):
        self.redimensionnement_en_attente = None

        if self.image_banniere_originale is None:
            return

        if largeur <= 1 or abs(largeur - self.largeur_banniere) < 4:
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
            padx=8,
            pady=(0, 5)
        )

        self.afficher_banniere(principal)

        tk.Label(
            principal,
            text="SUIVI DES COLLECTES",
            font=("Segoe UI", 18, "bold"),
            fg="#794126",
            bg="white"
        ).pack(pady=(1, 4))

        self.grille = tk.Frame(
            principal,
            bg="white"
        )
        self.grille.pack(fill="x")

        entetes = ("Mois",) + COLONNES

        for c, nom in enumerate(entetes):
            fond = "white"
            couleur = "#333333"

            if nom == "Vert":
                fond = "#e2f2df"
                couleur = "#27823b"
            elif nom == "Jaune":
                fond = "#fff6cf"
                couleur = "#b28a00"

            cadre, etiquette = self.creer_cellule(
                self.grille,
                nom,
                fond,
                couleur,
                True
            )

            cadre.grid(
                row=0,
                column=c,
                sticky="nsew",
                padx=0,
                pady=0
            )

        for c in range(4):
            self.grille.grid_columnconfigure(
                c,
                weight=1,
                uniform="colonnes"
            )

        for r, mois in enumerate(MOIS, start=1):
            cadre, etiquette = self.creer_cellule(
                self.grille,
                mois,
                "#f5f5f5",
                "#333333",
                True
            )

            cadre.grid(
                row=r,
                column=0,
                sticky="nsew"
            )

            self.cellules[(mois, "Mois")] = etiquette

            for c, colonne in enumerate(COLONNES, start=1):
                valeur_init = self.donnees[mois].get(colonne, "")
                cadre, etiquette = self.creer_cellule(
                    self.grille,
                    texte=valeur_init
                )

                cadre.grid(
                    row=r,
                    column=c,
                    sticky="nsew"
                )

                self.cellules[(mois, colonne)] = etiquette

                etiquette.bind(
                    "<Double-1>",
                    lambda e, m=mois, col=colonne:
                    self.commencer_edition(m, col, "collecte")
                )

        tk.Label(
            principal,
            text="RÉCAPITULATIF",
            font=("Segoe UI", 10, "bold"),
            fg="#794126",
            bg="white"
        ).pack(
            anchor="w",
            pady=(3, 1)
        )

        self.grille_recap = tk.Frame(
            principal,
            bg="white"
        )

        self.grille_recap.pack(fill="x")

        for c, nom in enumerate(("Indicateur",) + COLONNES):
            fond = "white"
            couleur = "#333333"

            if nom == "Vert":
                fond = "#e2f2df"
                couleur = "#27823b"
            elif nom == "Jaune":
                fond = "#fff6cf"
                couleur = "#b28a00"

            cadre, etiquette = self.creer_cellule(
                self.grille_recap,
                nom,
                fond,
                couleur,
                True
            )

            cadre.grid(
                row=0,
                column=c,
                sticky="nsew"
            )

        for c in range(4):
            self.grille_recap.grid_columnconfigure(
                c,
                weight=1,
                uniform="recap"
            )

        for r, indicateur in enumerate(
            ("Max", "Total", "Solde"),
            start=1
        ):
            cadre, etiquette = self.creer_cellule(
                self.grille_recap,
                indicateur,
                "#f5f5f5",
                "#333333",
                True
            )

            cadre.grid(
                row=r,
                column=0,
                sticky="nsew"
            )

            for c, colonne in enumerate(COLONNES, start=1):
                cadre, etiquette = self.creer_cellule(
                    self.grille_recap
                )

                cadre.grid(
                    row=r,
                    column=c,
                    sticky="nsew"
                )

                self.cellules_recap[
                    (indicateur, colonne)
                ] = etiquette

                if indicateur == "Max":
                    etiquette.bind(
                        "<Double-1>",
                        lambda e, col=colonne:
                        self.commencer_edition(
                            "Max",
                            col,
                            "maximum"
                        )
                    )

        self.statut = tk.Label(
            principal,
            text="Les modifications sont enregistrées automatiquement.",
            font=("Segoe UI", 8),
            fg="#777777",
            bg="white"
        )

        self.statut.pack(
            anchor="w",
            pady=(2, 0)
        )

    # --------------------------------------------------------
    # SAISIE ET MODIFICATION
    # --------------------------------------------------------

    def commencer_edition(self, ligne, colonne, type_edition):
        if self.edition is not None:
            self.valider_edition()

            if self.edition is not None:
                return

        if type_edition == "collecte":
            etiquette = self.cellules[(ligne, colonne)]
            valeur = self.donnees[ligne][colonne]
        else:
            etiquette = self.cellules_recap[("Max", colonne)]
            valeur = self.maximums[colonne]

        parent = etiquette.master

        entree = tk.Entry(
            parent,
            justify="center",
            font=("Segoe UI", 9)
        )

        entree.insert(0, valeur)
        entree.pack(
            fill="both",
            expand=True,
            padx=1,
            pady=1
        )

        etiquette.pack_forget()

        self.edition = (
            entree,
            etiquette,
            type_edition,
            ligne,
            colonne
        )

        entree.focus_set()
        entree.selection_range(0, tk.END)

        entree.bind(
            "<Return>",
            lambda e: self.valider_edition()
        )

        entree.bind(
            "<Escape>",
            lambda e: self.annuler_edition()
        )

        entree.bind(
            "<FocusOut>",
            lambda e: self.valider_edition()
        )

    def valider_edition(self):
        if self.edition is None:
            return

        entree, etiquette, type_edition, ligne, colonne = self.edition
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
        etiquette.pack(
            fill="both",
            expand=True,
            padx=1,
            pady=1
        )

        if type_edition == "collecte":
            self.donnees[ligne][colonne] = valeur
        else:
            self.maximums[colonne] = valeur

        self.actualiser_tableau()
        self.actualiser_totaux()
        self.enregistrer_donnees()

    def annuler_edition(self):
        if self.edition is not None:
            entree, etiquette, _, _, _ = self.edition

            self.edition = None
            entree.destroy()

            etiquette.pack(
                fill="both",
                expand=True,
                padx=1,
                pady=1
            )

    # --------------------------------------------------------
    # CALCULS ET AFFICHAGE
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
        for mois in MOIS:
            for colonne in COLONNES:
                nouveau_texte = self.donnees[mois].get(colonne, "")
                etiquette = self.cellules[(mois, colonne)]
                if etiquette.cget("text") != nouveau_texte:
                    etiquette.config(text=nouveau_texte)

    def actualiser_totaux(self):
        for colonne in COLONNES:
            total = sum(
                self.nombre(
                    self.donnees[mois].get(colonne, "")
                )
                for mois in MOIS
            )

            maximum = self.nombre(
                self.maximums.get(colonne, "")
            )

            solde = (
                self.formater(maximum - total)
                if self.maximums[colonne].strip()
                else ""
            )

            max_texte = self.maximums[colonne]
            total_texte = self.formater(total)

            cell_max = self.cellules_recap[("Max", colonne)]
            cell_total = self.cellules_recap[("Total", colonne)]
            cell_solde = self.cellules_recap[("Solde", colonne)]

            if cell_max.cget("text") != max_texte:
                cell_max.config(text=max_texte)
            if cell_total.cget("text") != total_texte:
                cell_total.config(text=total_texte)
            if cell_solde.cget("text") != solde:
                cell_solde.config(text=solde)

    # --------------------------------------------------------
    # CHARGEMENT DES DONNEES
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # ENREGISTREMENT AUTOMATIQUE
    # --------------------------------------------------------

    def enregistrer_donnees(self):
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

            self.statut.config(
                text="Collectes enregistrées automatiquement sur votre PC."
            )

        except Exception as erreur:
            messagebox.showerror(
                "Enregistrement",
                "Impossible d'enregistrer les collectes.\n\n"
                + str(erreur),
                parent=self.root
            )
