
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
import csv
import sys
import threading
from datetime import datetime

from PIL import Image, ImageTk, ImageDraw


CHAMPS = ["Date", "HG", "TGO", "TGP", "GGT", "LDL", "CHL"]
CHAMPS_GRAPHIQUE = ["HG", "LDL", "CHL"]


def dossier_application():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


def chemin_ressource(nom):
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base, nom)


FICHIER_PARAMETRES = os.path.join(
    dossier_application(), "parametres.json"
)


class Application:

    def __init__(self, root):
        self.root = root
        self.root.title("Mon suivi personnel - Laboratoire")
        self.root.geometry("1100x780")
        self.root.minsize(950, 700)

        self.bilans = []
        self.fichier = None
        self.entrees = {}
        self.index_modification = None
        self.parametres = {}

        self.image_banniere = None
        self.icones_boutons = {}

        self.charger_parametres()
        self.creer_interface()
        self.charger_dernier_fichier()

        self.centrer_fenetre()
        self.root.after(500, self.precharger_graphiques)

    # -------------------------------------------------
    # CENTRAGE
    # -------------------------------------------------

    def centrer_fenetre(self):
        self.root.update_idletasks()

        largeur = 1100
        hauteur = 780

        largeur_ecran = self.root.winfo_screenwidth()
        hauteur_ecran = self.root.winfo_screenheight()

        position_x = (largeur_ecran - largeur) // 2
        position_y = max(0, (hauteur_ecran - hauteur) // 2 - 30)

        self.root.geometry(
            f"{largeur}x{hauteur}+{position_x}+{position_y}"
        )

    # -------------------------------------------------
    # PRECHARGEMENT DES GRAPHIQUES
    # -------------------------------------------------

    def precharger_graphiques(self):
        def charger_modules():
            try:
                from matplotlib.figure import Figure
                from matplotlib.backends.backend_tkagg import (
                    FigureCanvasTkAgg,
                    NavigationToolbar2Tk
                )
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

    # -------------------------------------------------
    # BANNIERE
    # -------------------------------------------------

    def afficher_banniere(self):
        cadre = tk.Frame(self.root, bg="#eaf4fc")
        cadre.pack(fill="x", padx=10, pady=(8, 3))

        try:
            image = Image.open(
                chemin_ressource("banniere_laboratoire.png")
            ).convert("RGB")

            largeur = 1080
            hauteur = 180

            image = image.resize(
                (largeur, hauteur),
                Image.Resampling.LANCZOS
            )

            self.image_banniere = ImageTk.PhotoImage(image)

            etiquette = tk.Label(
                cadre,
                image=self.image_banniere,
                borderwidth=0,
                bg="#eaf4fc"
            )
            etiquette.pack(fill="x")

        except Exception as erreur:
            cadre.configure(height=65)
            cadre.pack_propagate(False)

            tk.Label(
                cadre,
                text="MON SUIVI PERSONNEL - LABORATOIRE",
                font=("Segoe UI", 19, "bold"),
                fg="#1769aa",
                bg="#eaf4fc"
            ).pack(expand=True)

            print("Bannière non chargée :", erreur)

    # -------------------------------------------------
    # CREATION DES ICONES BLEUES
    # -------------------------------------------------

    def creer_icone(self, type_icone):
        image = Image.new("RGBA", (36, 36), (255, 255, 255, 0))
        dessin = ImageDraw.Draw(image)

        bleu = "#1674bd"
        bleu_clair = "#dceeff"

        if type_icone == "importer":
            dessin.rounded_rectangle(
                (11, 3, 25, 22), radius=3,
                outline=bleu, width=3
            )
            dessin.line((18, 12, 18, 29), fill=bleu, width=4)
            dessin.polygon(
                [(9, 22), (18, 32), (27, 22)],
                fill=bleu
            )
            dessin.line((7, 34, 29, 34), fill=bleu, width=3)

        elif type_icone == "ouvrir":
            dessin.polygon(
                [(3, 10), (15, 10), (19, 14), (33, 14),
                 (31, 31), (4, 31)],
                fill=bleu_clair,
                outline=bleu
            )
            dessin.line((3, 14, 33, 14), fill=bleu, width=3)

        elif type_icone == "enregistrer":
            dessin.rounded_rectangle(
                (4, 4, 32, 32), radius=3,
                fill=bleu_clair,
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
                fill=bleu_clair,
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
            dessin.line((15, 15, 15, 28), fill=bleu, width=2)
            dessin.line((22, 15, 22, 28), fill=bleu, width=2)

        elif type_icone == "graphique":
            dessin.rectangle((4, 22, 10, 32), fill=bleu)
            dessin.rectangle((14, 14, 20, 32), fill=bleu)
            dessin.rectangle((24, 5, 30, 32), fill=bleu)
            dessin.line((3, 33, 33, 33), fill=bleu, width=2)

        return ImageTk.PhotoImage(image)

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

        # La bannière est placée tout en haut.
        self.afficher_banniere()

        formulaire = ttk.LabelFrame(
            self.root,
            text="Nouveau bilan",
            padding=10
        )
        formulaire.pack(fill="x", padx=10, pady=5)

        for colonne, champ in enumerate(CHAMPS):
            ttk.Label(
                formulaire,
                text=champ
            ).grid(row=0, column=colonne, padx=5, pady=5)

            entree = ttk.Entry(formulaire, width=14)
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
            row=2, column=0, columnspan=4, pady=10
        )

        self.bouton_annuler = ttk.Button(
            formulaire,
            text="Annuler la modification",
            command=self.annuler_modification,
            state="disabled"
        )
        self.bouton_annuler.grid(
            row=2, column=4, columnspan=3, pady=10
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
            show="headings",
            selectmode="browse"
        )

        for champ in CHAMPS:
            self.tableau.heading(champ.lower(), text=champ)
            self.tableau.column(
                champ.lower(),
                width=120,
                anchor="center"
            )

        barre_defilement = ttk.Scrollbar(
            cadre,
            orient="vertical",
            command=self.tableau.yview
        )
        self.tableau.configure(yscrollcommand=barre_defilement.set)

        self.tableau.pack(side="left", fill="both", expand=True)
        barre_defilement.pack(side="right", fill="y")

        self.tableau.bind(
            "<<TreeviewSelect>>",
            self.charger_bilan_a_modifier
        )

        # Boutons avec icônes bleues.
        boutons = ttk.Frame(self.root)
        boutons.pack(fill="x", padx=10, pady=8)

        definitions = [
            ("importer", "Importer CSV", self.importer_csv),
            ("ouvrir", "Ouvrir un fichier", self.ouvrir),
            ("enregistrer", "Enregistrer", self.enregistrer),
            ("supprimer", "Supprimer le bilan sélectionné", self.supprimer),
            ("graphique", "Voir les graphiques", self.afficher_graphiques)
        ]

        for cle, texte, commande in definitions:
            self.icones_boutons[cle] = self.creer_icone(cle)

            bouton = ttk.Button(
                boutons,
                text=texte,
                image=self.icones_boutons[cle],
                compound="left",
                command=commande
            )
            bouton.pack(
                side="left",
                fill="x",
                expand=True,
                padx=4,
                ipady=7
            )

        self.statut = ttk.Label(
            self.root,
            text="Aucun fichier ouvert"
        )
        self.statut.pack(pady=5)

    # -------------------------------------------------
    # IMPORTATION CSV GOOGLE SHEETS
    # -------------------------------------------------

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
            "Cette importation va remplacer tous les bilans "
            "actuellement affichés.\n\n"
            "Souhaitez-vous continuer ?"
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
                        "Les colonnes du fichier ne correspondent pas "
                        "à celles de l'application.\n\n"
                        "Colonnes attendues :\n"
                        + " ; ".join(CHAMPS)
                        + "\n\nColonnes trouvées :\n"
                        + " ; ".join(entetes)
                    )

                nouveaux_bilans = []

                for numero, ligne in enumerate(lecteur, start=2):
                    bilan = {}

                    for champ in CHAMPS:
                        valeur = ligne.get(champ, "")
                        bilan[champ] = (
                            valeur.strip()
                            if valeur is not None
                            else ""
                        )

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
                "Pensez maintenant à cliquer sur Enregistrer "
                "pour sauvegarder les données sur votre PC."
            )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur d'importation",
                "Le fichier n'a pas pu être importé.\n\n"
                + str(erreur)
            )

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
            return float(str(valeur).strip().replace(",", "."))
        except (ValueError, TypeError):
            return None

    # -------------------------------------------------
    # TABLEAU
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

        self.bouton_ajouter.config(text="Ajouter le bilan")
        self.bouton_annuler.config(state="disabled")
        self.entrees["Date"].focus_set()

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

        self.statut.config(
            text="Bilan ajouté. Pensez à enregistrer."
        )
        return "break"

    # -------------------------------------------------
    # MODIFICATION
    # -------------------------------------------------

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
        self.bouton_annuler.config(state="normal")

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
        self.statut.config(text="Modification annulée.")

    # -------------------------------------------------
    # CHARGEMENT DU DERNIER FICHIER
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
            filetypes=[("Fichiers JSON", "*.json")]
        )

        if not chemin:
            return

        try:
            with open(chemin, "r", encoding="utf-8") as f:
                donnees = json.load(f)

            if not isinstance(donnees, list):
                raise ValueError("Format de fichier incorrect.")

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
            messagebox.showerror("Erreur", str(erreur))

    # -------------------------------------------------
    # ENREGISTRER
    # -------------------------------------------------

    def enregistrer(self):
        if not self.fichier:
            chemin = filedialog.asksaveasfilename(
                title="Enregistrer les bilans",
                defaultextension=".json",
                initialfile="laboratoire.json",
                filetypes=[("Fichiers JSON", "*.json")]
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
            messagebox.showerror("Erreur", str(erreur))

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

        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import (
                FigureCanvasTkAgg,
                NavigationToolbar2Tk
            )
        except Exception as erreur:
            messagebox.showerror(
                "Erreur graphique",
                "Impossible de charger le module graphique :\n"
                + str(erreur)
            )
            return

        bilans_tries = sorted(self.bilans, key=self.cle_date)
        dates = [str(b.get("Date", "")) for b in bilans_tries]

        fenetre = tk.Toplevel(self.root)
        fenetre.title("Évolution HG - LDL - CHL")

        geometrie = self.parametres.get(
            "geometrie_graphique",
            "1250x900"
        )
        fenetre.geometry(geometrie)
        fenetre.minsize(1000, 750)

        figure = Figure(figsize=(11, 6), dpi=100)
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
            fenetre.destroy()
            messagebox.showinfo(
                "Graphiques",
                "Aucune valeur numérique HG, LDL ou CHL à afficher."
            )
            return

        axe.set_title("Évolution des résultats du laboratoire")
        axe.set_xlabel("Dates")
        axe.set_ylabel("Valeurs")
        axe.set_xticks(positions)
        axe.set_xticklabels(dates, rotation=45, ha="right")
        axe.grid(True, linestyle="--", alpha=0.5)
        axe.legend()

        marges = self.parametres.get("marges_graphique", {
            "gauche": 0.10,
            "droite": 0.95,
            "bas": 0.20,
            "haut": 0.90
        })

        figure.subplots_adjust(
            left=marges["gauche"],
            right=marges["droite"],
            bottom=marges["bas"],
            top=marges["haut"]
        )

        cadre_commandes = ttk.Frame(fenetre)
        cadre_commandes.pack(
            side="top",
            fill="x",
            padx=8,
            pady=6
        )

        canvas = FigureCanvasTkAgg(figure, master=fenetre)

        class BarreOutilsFrancaise(NavigationToolbar2Tk):
            toolitems = (
                ("Accueil", "Vue initiale", "home", "home"),
                ("Précédent", "Vue précédente", "back", "back"),
                ("Suivant", "Vue suivante", "forward", "forward"),
                (None, None, None, None),
                ("Déplacer", "Déplacer le graphique", "move", "pan"),
                ("Zoom", "Agrandir une zone", "zoom_to_rect", "zoom"),
                ("Enregistrer", "Enregistrer le graphique", "filesave", "save_figure"),
            )

        barre = BarreOutilsFrancaise(
            canvas,
            cadre_commandes,
            pack_toolbar=False
        )
        barre.pack(side="right", padx=5)
        barre.update()

        def regler_marges():
            dialogue = tk.Toplevel(fenetre)
            dialogue.title("Réglage des marges du graphique")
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

            for ligne, (titre, cle, minimum, maximum) in enumerate(reglages):
                ttk.Label(
                    dialogue,
                    text=titre
                ).grid(row=ligne, column=0, padx=10, pady=8, sticky="w")

                variable = tk.DoubleVar(value=marges[cle])
                variables[cle] = variable

                tk.Scale(
                    dialogue,
                    variable=variable,
                    from_=minimum,
                    to=maximum,
                    resolution=0.01,
                    orient="horizontal",
                    length=300
                ).grid(row=ligne, column=1, padx=10, pady=5)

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
            ).grid(row=4, column=0, pady=12)

            ttk.Button(
                dialogue,
                text="Fermer",
                command=dialogue.destroy
            ).grid(row=4, column=1, pady=12)

        ttk.Button(
            cadre_commandes,
            text="Régler les marges",
            command=regler_marges
        ).pack(side="left", padx=5)

        canvas.draw()
        canvas.get_tk_widget().pack(
            side="top",
            fill="both",
            expand=True
        )

        def fermer_graphique():
            self.parametres["geometrie_graphique"] = fenetre.geometry()
            self.parametres["marges_graphique"] = marges
            self.enregistrer_parametres()
            fenetre.destroy()

        fenetre.protocol("WM_DELETE_WINDOW", fermer_graphique)


# -------------------------------------------------
# LANCEMENT
# -------------------------------------------------

if __name__ == "__main__":
    fenetre = tk.Tk()
    application = Application(fenetre)
    fenetre.mainloop()
