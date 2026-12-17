import json
import os
import tkinter as tk
from tkinter import ttk, messagebox


MOIS = [
    "Janvier", "Février", "Mars", "Avril",
    "Mai", "Juin", "Juillet", "Août",
    "Septembre", "Octobre", "Novembre", "Décembre"
]

COLONNES = ("Vert", "Jaune", "DPT")


def chemin_donnees():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return os.path.join(dossier, "poubelles.json")


class PoubellesPage:
    """Page de saisie et de calcul des collectes de déchets."""

    def __init__(self, root, retour_menu=None):
        self.root = root
        self.retour_menu = retour_menu
        self.fichier = chemin_donnees()

        self.donnees = {
            mois: {col: "" for col in COLONNES}
            for mois in MOIS
        }
        self.maximums = {col: "" for col in COLONNES}
        self.edition = None

        self.charger_donnees()
        self.creer_interface()
        self.actualiser_totaux()

    def creer_interface(self):
        principal = tk.Frame(self.root, bg="white")
        principal.pack(fill="both", expand=True, padx=28, pady=(12, 18))

        tk.Label(
            principal,
            text="SUIVI DES COLLECTES",
            font=("Segoe UI", 22, "bold"),
            fg="#794126",
            bg="white"
        ).pack(pady=(4, 5))

        tk.Label(
            principal,
            text="Double-cliquez sur une case pour saisir ou modifier une valeur.",
            font=("Segoe UI", 10),
            fg="#777777",
            bg="white"
        ).pack(pady=(0, 12))

        style = ttk.Style()
        style.configure(
            "Poubelles.Treeview",
            font=("Segoe UI", 10),
            rowheight=27
        )
        style.configure(
            "Poubelles.Treeview.Heading",
            font=("Segoe UI", 10, "bold")
        )

        cadre_tableau = tk.Frame(principal, bg="white")
        cadre_tableau.pack(fill="x")

        self.tableau = ttk.Treeview(
            cadre_tableau,
            columns=("Mois",) + COLONNES,
            show="headings",
            height=12,
            style="Poubelles.Treeview"
        )

        largeurs = {
            "Mois": 230,
            "Vert": 190,
            "Jaune": 190,
            "DPT": 190
        }

        for colonne in ("Mois",) + COLONNES:
            self.tableau.heading(colonne, text=colonne)
            self.tableau.column(
                colonne,
                width=largeurs[colonne],
                minwidth=100,
                anchor="center",
                stretch=True
            )

        for mois in MOIS:
            self.tableau.insert(
                "",
                "end",
                iid=mois,
                values=(mois, "", "", "")
            )

        barre = ttk.Scrollbar(
            cadre_tableau,
            orient="vertical",
            command=self.tableau.yview
        )
        self.tableau.configure(yscrollcommand=barre.set)

        self.tableau.pack(side="left", fill="x", expand=True)
        barre.pack(side="right", fill="y")

        self.tableau.bind(
            "<Double-1>",
            self.commencer_edition
        )

        tk.Label(
            principal,
            text="RÉCAPITULATIF",
            font=("Segoe UI", 14, "bold"),
            fg="#794126",
            bg="white"
        ).pack(anchor="w", pady=(18, 7))

        self.recap = ttk.Treeview(
            principal,
            columns=("Indicateur",) + COLONNES,
            show="headings",
            height=3,
            style="Poubelles.Treeview"
        )

        entetes = ("Indicateur",) + COLONNES

        for colonne in entetes:
            self.recap.heading(colonne, text=colonne)
            self.recap.column(
                colonne,
                width=230 if colonne == "Indicateur" else 190,
                minwidth=100,
                anchor="center",
                stretch=True
            )

        self.recap.insert(
            "", "end", iid="Max",
            values=("Max", "", "", "")
        )
        self.recap.insert(
            "", "end", iid="Total",
            values=("Total", "", "", "")
        )
        self.recap.insert(
            "", "end", iid="Solde",
            values=("Solde", "", "", "")
        )

        self.recap.pack(fill="x")
        self.recap.bind(
            "<Double-1>",
            self.commencer_edition_max
        )

        cadre_bas = tk.Frame(principal, bg="white")
        cadre_bas.pack(fill="x", pady=(15, 0))

        tk.Button(
            cadre_bas,
            text="Enregistrer",
            command=self.enregistrer_donnees,
            font=("Segoe UI", 10, "bold"),
            fg="#145a8d",
            bg="#dceeff",
            activebackground="#c5e3fb",
            relief="flat",
            padx=18,
            pady=8,
            cursor="hand2"
        ).pack(side="left")

        self.statut = tk.Label(
            cadre_bas,
            text="Les modifications sont enregistrées automatiquement.",
            font=("Segoe UI", 9),
            fg="#777777",
            bg="white"
        )
        self.statut.pack(side="left", padx=14)

        self.actualiser_tableau()

    def commencer_edition(self, evenement):
        self._editer_cellule(
            self.tableau,
            evenement,
            "collecte"
        )

    def commencer_edition_max(self, evenement):
        self._editer_cellule(
            self.recap,
            evenement,
            "maximum"
        )

    def _editer_cellule(self, tableau, evenement, type_edition):
        if self.edition is not None:
            self.valider_edition()

            # Si la valeur précédente est incorrecte,
            # on conserve le champ de saisie ouvert.
            if self.edition is not None:
                return

        region = tableau.identify_region(
            evenement.x,
            evenement.y
        )

        if region != "cell":
            return

        iid = tableau.identify_row(evenement.y)
        colonne_id = tableau.identify_column(evenement.x)

        if not iid or not colonne_id:
            return

        index_colonne = int(colonne_id[1:]) - 1

        if index_colonne == 0:
            return

        nom_colonne = COLONNES[index_colonne - 1]

        if type_edition == "maximum" and iid != "Max":
            return

        cellule = tableau.bbox(iid, colonne_id)

        if not cellule:
            return

        x, y, largeur, hauteur = cellule

        if type_edition == "collecte":
            valeur = self.donnees[iid][nom_colonne]
        else:
            valeur = self.maximums[nom_colonne]

        entree = ttk.Entry(
            tableau,
            justify="center"
        )
        entree.insert(0, valeur)
        entree.place(
            x=x,
            y=y,
            width=largeur,
            height=hauteur
        )
        entree.focus_set()
        entree.selection_range(0, tk.END)

        self.edition = (
            entree,
            type_edition,
            iid,
            nom_colonne
        )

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

        entree, type_edition, iid, colonne = self.edition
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
            self.donnees[iid][colonne] = valeur
        else:
            self.maximums[colonne] = valeur

        self.actualiser_tableau()
        self.actualiser_totaux()
        self.enregistrer_donnees(silencieux=True)

    def annuler_edition(self):
        if self.edition is not None:
            entree = self.edition[0]
            self.edition = None
            entree.destroy()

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
            valeurs = [mois] + [
                self.donnees[mois].get(col, "")
                for col in COLONNES
            ]

            self.tableau.item(
                mois,
                values=valeurs
            )

    def actualiser_totaux(self):
        totaux = {}
        soldes = {}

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

            totaux[colonne] = self.formater(total)

            soldes[colonne] = (
                self.formater(maximum - total)
                if self.maximums.get(colonne, "").strip()
                else ""
            )

        self.recap.item(
            "Max",
            values=("Max",) + tuple(
                self.maximums[col]
                for col in COLONNES
            )
        )

        self.recap.item(
            "Total",
            values=("Total",) + tuple(
                totaux[col]
                for col in COLONNES
            )
        )

        self.recap.item(
            "Solde",
            values=("Solde",) + tuple(
                soldes[col]
                for col in COLONNES
            )
        )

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

    def enregistrer_donnees(self, silencieux=False):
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

            if not silencieux and hasattr(self, "statut"):
                self.statut.config(
                    text="Collectes enregistrées sur votre PC."
                )

        except Exception as erreur:
            messagebox.showerror(
                "Enregistrement",
                "Impossible d'enregistrer les collectes.\n\n"
                + str(erreur),
                parent=self.root
            )
