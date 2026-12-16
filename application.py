
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
from datetime import datetime

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg,
    NavigationToolbar2Tk
)


CHAMPS = ["Date", "HG", "TGO", "TGP", "GGT", "LDL", "CHL"]
CHAMPS_GRAPHIQUE = ["HG", "LDL", "CHL"]


def dossier_application():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


FICHIER_PARAMETRES = os.path.join(
    dossier_application(), "parametres.json"
)


class BarreOutilsFrancaise(NavigationToolbar2Tk):
    toolitems = (
        ("Accueil", "Vue initiale", "home", "home"),
        ("Précédent", "Vue précédente", "back", "back"),
        ("Suivant", "Vue suivante", "forward", "forward"),
        (None, None, None, None),
        ("Déplacer", "Déplacer le graphique", "move", "pan"),
        ("Zoom", "Agrandir une zone", "zoom_to_rect", "zoom"),
        ("Marges", "Régler les marges", "subplots",
         "configure_subplots"),
        ("Enregistrer", "Enregistrer le graphique", "filesave",
         "save_figure"),
    )


class Application:

    def __init__(self, root):
        self.root = root
        self.root.title("Mon suivi personnel - Laboratoire")
        self.root.geometry("950x600")

        self.bilans = []
        self.fichier = None
        self.entrees = {}
        self.index_modification = None
        self.parametres = {}

        self.charger_parametres()
        self.creer_interface()
        self.charger_dernier_fichier()

    # -------------------------------------------------
    # PARAMETRES
    # -------------------------------------------------

    def charger_parametres(self):
        try:
            with open(FICHIER_PARAMETRES, "r", encoding="utf-8") as f:
                self.parametres = json.load(f)
        except Exception:
            self.parametres = {}

    def enregistrer_parametres(self):
        try:
            with open(FICHIER_PARAMETRES, "w", encoding="utf-8") as f:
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

    # -------------------------------------------------
    # INTERFACE
    # -------------------------------------------------

    def creer_interface(self):
        formulaire = ttk.LabelFrame(
            self.root,
            text="Nouveau bilan",
            padding=10
        )
        formulaire.pack(fill="x", padx=10, pady=10)

        for colonne, champ in enumerate(CHAMPS):
            ttk.Label(
                formulaire,
                text=champ
            ).grid(row=0, column=colonne, padx=5, pady=5)

            entree = ttk.Entry(formulaire, width=12)
            entree.grid(row=1, column=colonne, padx=5, pady=5)
            self.entrees[champ] = entree

        for index, champ in enumerate(CHAMPS):
            if index < len(CHAMPS) - 1:
                suivant = CHAMPS[index + 1]
                self.entrees[champ].bind(
                    "<Return>",
                    lambda event, nom=suivant: self.focus_champ(nom)
                )
            else:
                self.entrees[champ].bind(
                    "<Return>",
                    lambda event: self.action_formulaire()
                )

        self.bouton_ajouter = ttk.Button(
            formulaire,
            text="Ajouter le bilan",
            command=self.action_formulaire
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
            state="disabled"
        )
        self.bouton_annuler.grid(
            row=2,
            column=4,
            columnspan=3,
            pady=10
        )

        cadre = ttk.LabelFrame(
            self.root,
            text="Historique des bilans",
            padding=10
        )
        cadre.pack(fill="both", expand=True, padx=10, pady=5)

        colonnes = [c.lower() for c in CHAMPS]

        self.tableau = ttk.Treeview(
            cadre,
            columns=colonnes,
            show="headings"
        )

        for champ in CHAMPS:
            self.tableau.heading(champ.lower(), text=champ)
            self.tableau.column(
                champ.lower(),
                width=110,
                anchor="center"
            )

        self.tableau.pack(fill="both", expand=True)

        self.tableau.bind(
            "<Double-1>",
            self.charger_bilan_a_modifier
        )

        boutons = ttk.Frame(self.root)
        boutons.pack(pady=10)

        ttk.Button(
            boutons,
            text="Ouvrir un fichier",
            command=self.ouvrir
        ).pack(side="left", padx=5)

        ttk.Button(
            boutons,
            text="Enregistrer",
            command=self.enregistrer
        ).pack(side="left", padx=5)

        ttk.Button(
            boutons,
            text="Supprimer le bilan sélectionné",
            command=self.supprimer
        ).pack(side="left", padx=5)

        ttk.Button(
            boutons,
            text="Voir les graphiques",
            command=self.afficher_graphiques
        ).pack(side="left", padx=5)

        self.statut = ttk.Label(
            self.root,
            text="Aucun fichier ouvert"
        )
        self.statut.pack(pady=5)

    # -------------------------------------------------
    # DATES ET TRI
    # -------------------------------------------------

    def cle_date(self, bilan):
        valeur = str(bilan.get("Date", "")).strip()

        formats = (
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d.%m.%Y"
        )

        for format_date in formats:
            try:
                return (
                    0,
                    datetime.strptime(valeur, format_date)
                )
            except ValueError:
                pass

        return (1, valeur)

    def trier_bilans(self):
        self.bilans.sort(key=self.cle_date)

    def valeur_numerique(self, valeur):
        try:
            return float(
                str(valeur).strip().replace(",", ".")
            )
        except (ValueError, TypeError):
            return None

    # -------------------------------------------------
    # AFFICHAGE DU TABLEAU
    # -------------------------------------------------

    def actualiser(self):
        for element in self.tableau.get_children():
            self.tableau.delete(element)

        for index, bilan in enumerate(self.bilans):
            valeurs = [bilan.get(c, "") for c in CHAMPS]

            self.tableau.insert(
                "",
                "end",
                iid=str(index),
                values=valeurs
            )

    def focus_champ(self, nom):
        self.entrees[nom].focus_set()
        return "break"

    # -------------------------------------------------
    # FORMULAIRE
    # -------------------------------------------------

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

        self.entrees["Date"].focus_set()

    # -------------------------------------------------
    # ACTION DU BOUTON PRINCIPAL
    # -------------------------------------------------

    def action_formulaire(self):
        if self.index_modification is not None:
            return self.valider_modification()

        return self.ajouter()

    # -------------------------------------------------
    # AJOUT
    # -------------------------------------------------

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

        return "break"

    # -------------------------------------------------
    # MODIFICATION
    # -------------------------------------------------

    def charger_bilan_a_modifier(self, evenement):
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
            text="Bilan modifié."
        )

        return "break"

    def annuler_modification(self):
        self.vider_formulaire()
        self.statut.config(
            text="Modification annulée."
        )

    # -------------------------------------------------
    # OUVERTURE DU DERNIER FICHIER
    # -------------------------------------------------

    def charger_dernier_fichier(self):
        chemin = self.parametres.get("dernier_fichier")

        if not chemin or not os.path.isfile(chemin):
            return

        try:
            with open(chemin, "r", encoding="utf-8") as f:
                donnees = json.load(f)

            if isinstance(donnees, list):
                self.bilans = donnees
                self.fichier = chemin

                self.trier_bilans()
                self.actualiser()

                self.statut.config(
                    text="Fichier chargé : "
                    + os.path.basename(chemin)
                )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur de chargement",
                str(erreur)
            )

    # -------------------------------------------------
    # OUVRIR UN FICHIER
    # -------------------------------------------------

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
            with open(chemin, "r", encoding="utf-8") as f:
                donnees = json.load(f)

            if not isinstance(donnees, list):
                raise ValueError("Format incorrect")

            self.bilans = donnees
            self.fichier = chemin

            self.trier_bilans()
            self.actualiser()
            self.memoriser_fichier()

            self.vider_formulaire()

            self.statut.config(
                text="Fichier ouvert : "
                + os.path.basename(chemin)
            )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur",
                str(erreur)
            )

    # -------------------------------------------------
    # ENREGISTRER
    # -------------------------------------------------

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
            with open(self.fichier, "w", encoding="utf-8") as f:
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

    # -------------------------------------------------
    # SUPPRESSION
    # -------------------------------------------------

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

        index = int(selection[0])

        del self.bilans[index]

        self.vider_formulaire()
        self.actualiser()

        self.statut.config(
            text="Bilan supprimé. Pensez à enregistrer."
        )

    # -------------------------------------------------
    # GRAPHIQUES
    # -------------------------------------------------

    def afficher_graphiques(self):
        if not self.bilans:
            messagebox.showinfo(
                "Graphiques",
                "Aucun bilan à afficher."
            )
            return

        bilans_tries = sorted(
            self.bilans,
            key=self.cle_date
        )

        dates = [
            str(b.get("Date", ""))
            for b in bilans_tries
        ]

        fenetre_graphique = tk.Toplevel(self.root)
        fenetre_graphique.title(
            "Évolution HG - LDL - CHL"
        )

        geometrie = self.parametres.get(
            "geometrie_graphique",
            "1050x650"
        )

        fenetre_graphique.geometry(geometrie)

        figure = Figure(
            figsize=(10, 5),
            dpi=100
        )

        axe = figure.add_subplot(111)

        positions = list(range(len(dates)))
        nombre_courbes = 0

        for champ in CHAMPS_GRAPHIQUE:
            valeurs_x = []
            valeurs_y = []

            for index, bilan in enumerate(bilans_tries):
                valeur = self.valeur_numerique(
                    bilan.get(champ, "")
                )

                if valeur is not None:
                    valeurs_x.append(index)
                    valeurs_y.append(valeur)

            if valeurs_y:
                axe.plot(
                    valeurs_x,
                    valeurs_y,
                    marker="o",
                    linewidth=2,
                    label=champ
                )

                nombre_courbes += 1

        if nombre_courbes == 0:
            fenetre_graphique.destroy()

            messagebox.showinfo(
                "Graphiques",
                "Aucune valeur numérique HG, LDL ou CHL à afficher."
            )
            return

        axe.set_title(
            "Évolution des résultats du laboratoire"
        )

        axe.set_xlabel("Dates")
        axe.set_ylabel("Valeurs")

        axe.set_xticks(positions)

        axe.set_xticklabels(
            dates,
            rotation=45,
            ha="right"
        )

        axe.grid(
            True,
            linestyle="--",
            alpha=0.5
        )

        axe.legend()
        figure.tight_layout()

        canvas = FigureCanvasTkAgg(
            figure,
            master=fenetre_graphique
        )

        canvas.draw()

        canvas.get_tk_widget().pack(
            fill="both",
            expand=True
        )

        barre = BarreOutilsFrancaise(
            canvas,
            fenetre_graphique
        )

        barre.update()

        def fermer_graphique():
            self.parametres["geometrie_graphique"] = (
                fenetre_graphique.geometry()
            )

            self.enregistrer_parametres()
            fenetre_graphique.destroy()

        fenetre_graphique.protocol(
            "WM_DELETE_WINDOW",
            fermer_graphique
        )


# -------------------------------------------------
# LANCEMENT DE L'APPLICATION
# -------------------------------------------------

if __name__ == "__main__":
    fenetre = tk.Tk()
    application = Application(fenetre)
    fenetre.mainloop()
