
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


FICHIER_PARAMETRES = os.path.join(dossier_application(), "parametres.json")


class Application:
    def __init__(self, root):
        self.root = root
        self.root.title("Laboratoire")
        self.root.geometry("1100x780")
        self.root.minsize(950, 700)
        self.root.configure(bg="white")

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

    def centrer_fenetre(self):
        self.root.update_idletasks()
        largeur, hauteur = 1100, 780
        x = max(0, (self.root.winfo_screenwidth() - largeur) // 2)
        y = max(0, (self.root.winfo_screenheight() - hauteur) // 2 - 30)
        self.root.geometry(f"{largeur}x{hauteur}+{x}+{y}")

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

        threading.Thread(target=charger_modules, daemon=True).start()

    def afficher_banniere(self):
        cadre = tk.Frame(self.root, bg="#eaf4fc")
        cadre.pack(fill="x", padx=10, pady=(8, 3))

        try:
            image = Image.open(
                chemin_ressource("banniere_laboratoire.png")
            ).convert("RGB")
            image = image.resize((1080, 180), Image.Resampling.LANCZOS)
            self.image_banniere = ImageTk.PhotoImage(image)

            tk.Label(
                cadre,
                image=self.image_banniere,
                borderwidth=0,
                bg="#eaf4fc"
            ).pack(fill="x")

        except Exception as erreur:
            cadre.configure(height=65)
            cadre.pack_propagate(False)

            tk.Label(
                cadre,
                text="LABORATOIRE",
                font=("Segoe UI", 19, "bold"),
                fg="#1769aa",
                bg="#eaf4fc"
            ).pack(expand=True)

            print("Bannière non chargée :", erreur)

    def creer_icone(self, type_icone):
        image = Image.new("RGBA", (36, 36), (255, 255, 255, 0))
        dessin = ImageDraw.Draw(image)
        bleu, clair = "#1674bd", "#dceeff"

        if type_icone == "importer":
            dessin.rounded_rectangle(
                (11, 3, 25, 22), radius=3, outline=bleu, width=3
            )
            dessin.line((18, 12, 18, 29), fill=bleu, width=4)
            dessin.polygon(
                [(9, 22), (18, 32), (27, 22)], fill=bleu
            )
            dessin.line((7, 34, 29, 34), fill=bleu, width=3)

        elif type_icone == "ouvrir":
            dessin.polygon(
                [(3, 10), (15, 10), (19, 14), (33, 14),
                 (31, 31), (4, 31)],
                fill=clair,
                outline=bleu
            )
            dessin.line((3, 14, 33, 14), fill=bleu, width=3)

        elif type_icone == "enregistrer":
            dessin.rounded_rectangle(
                (4, 4, 32, 32), radius=3,
                fill=clair, outline=bleu, width=3
            )
            dessin.rectangle((10, 5, 26, 15), fill=bleu, outline=bleu)
            dessin.rectangle(
                (10, 21, 26, 30), fill="white", outline=bleu, width=2
            )

        elif type_icone == "supprimer":
            dessin.rectangle(
                (10, 11, 27, 32), fill=clair, outline=bleu, width=2
            )
            dessin.rectangle((7, 7, 30, 11), fill=bleu)
            dessin.rectangle((13, 3, 24, 6), fill=bleu)
            dessin.line((15, 15, 15, 28), fill=bleu, width=2)
            dessin.line((22, 15, 22, 28), fill=bleu, width=2)

        elif type_icone == "graphique":
            dessin.rectangle((4, 22, 10, 32), fill=bleu)
            dessin.rectangle((14, 14, 20, 32), fill=bleu)
            dessin.rectangle((24, 5, 30, 32), fill=bleu)
            dessin.line((3, 33, 33, 33), fill=bleu, width=2)

        return ImageTk.PhotoImage(image)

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
                    self.parametres, f, ensure_ascii=False, indent=2
                )
        except Exception:
            pass

    def memoriser_fichier(self):
        self.parametres["dernier_fichier"] = self.fichier
        self.enregistrer_parametres()

    def creer_interface(self):
        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("Blanc.TFrame", background="white")
        style.configure("Blanc.TLabelframe", background="white")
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
            foreground=[("disabled", "#8a9aa8")]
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
        style.map(
            "Clair.Vertical.TScrollbar",
            background=[
                ("active", "#eeeeee"),
                ("pressed", "#e5e5e5")
            ]
        )

        self.afficher_banniere()

        # Formulaire de saisie
        formulaire = ttk.LabelFrame(
            self.root,
            text="Nouveau bilan",
            padding=10,
            style="Blanc.TLabelframe"
        )
        formulaire.pack(fill="x", padx=10, pady=5)

        # Les sept colonnes ont la même largeur que celles de l'historique.
        for colonne, champ in enumerate(CHAMPS):
            formulaire.grid_columnconfigure(
                colonne, weight=1, uniform="champs"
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
            command=self.action_formulaire,
            style="Bleu.TButton"
        )
        self.bouton_ajouter.grid(
            row=2, column=0, columnspan=4, pady=10
        )

        self.bouton_annuler = ttk.Button(
            formulaire,
            text="Annuler la modification",
            command=self.annuler_modification,
            state="disabled",
            style="Bleu.TButton"
        )
        self.bouton_annuler.grid(
            row=2, column=4, columnspan=3, pady=10
        )

        # Historique des bilans
        cadre = ttk.LabelFrame(
            self.root,
            text="Historique des bilans",
            padding=10,
            style="Blanc.TLabelframe"
        )
        cadre.pack(fill="both", expand=True, padx=10, pady=5)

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
        style.map(
            "Historique.Treeview.Heading",
            background=[("active", "#b9dcf5")],
            foreground=[("active", "#145a8d")]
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
            self.tableau.heading(champ.lower(), text=champ)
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

        self.tableau.pack(side="left", fill="both", expand=True)
        barre_defilement.pack(side="right", fill="y")

        self.tableau.bind(
            "<<TreeviewSelect>>",
            self.charger_bilan_a_modifier
        )

        # Barre des cinq boutons du bas sur fond blanc
        boutons = ttk.Frame(
            self.root,
            style="Blanc.TFrame"
        )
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
                chemin, "r", encoding="utf-8-sig", newline=""
            ) as fichier_csv:
                extrait = fichier_csv.read(4096)
                fichier_csv.seek(0)

                try:
                    dialecte = csv.Sniffer().sniff(
                        extrait, delimiters=",;"
                    )
                except csv.Error:
                    dialecte = csv.excel

                lecteur = csv.DictReader(
                    fichier_csv, dialect=dialecte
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

                for numero, ligne in enumerate(lecteur, start=2):
                    bilan = {
                        champ: (ligne.get(champ, "") or "").strip()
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
                "Le fichier n'a pas pu être importé.\n\n" + str(erreur)
            )

    def cle_date(self, bilan):
        valeur = str(bilan.get("Date", "")).strip()

        for fmt in (
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d.%m.%Y"
        ):
            try:
                return (0, datetime.strptime(valeur, fmt))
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

    def actualiser(self):
        for element in self.tableau.get_children():
            self.tableau.delete(element)

        for index, bilan in enumerate(self.bilans):
            valeurs = [bilan.get(c, "") for c in CHAMPS]
            self.tableau.insert(
                "", "end", iid=str(index), values=valeurs
            )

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
        self.bouton_ajouter.config(text="Ajouter le bilan")
        self.bouton_annuler.config(state="disabled")
        self.entrees["Date"].focus_set()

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
                0, str(bilan.get(champ, ""))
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
                "Erreur de chargement", str(erreur)
            )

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
            with open(
                self.fichier, "w", encoding="utf-8"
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
            messagebox.showerror("Erreur", str(erreur))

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
            import matplotlib.dates as mdates
            import matplotlib

        except Exception as erreur:
            messagebox.showerror(
                "Erreur graphique",
                "Impossible de charger le module graphique :\n"
                + str(erreur)
            )
            return

        bilans_tries = sorted(
            self.bilans, key=self.cle_date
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
        fenetre.title("Évolution HG - LDL - CHL")

        largeur = min(
            1250,
            max(850, self.root.winfo_screenwidth() - 100)
        )
        hauteur = min(
            850,
            max(600, self.root.winfo_screenheight() - 100)
        )

        x = max(
            0,
            (self.root.winfo_screenwidth() - largeur) // 2
        )
        y = max(
            0,
            (self.root.winfo_screenheight() - hauteur) // 2
        )

        fenetre.geometry(
            f"{largeur}x{hauteur}+{x}+{y}"
        )
        fenetre.minsize(800, 550)

        figure = Figure(figsize=(11, 6), dpi=100)
        axe = figure.add_subplot(111)

        nombre_courbes = 0

        for champ in CHAMPS_GRAPHIQUE:
            valeurs_x, valeurs_y = [], []

            for date, bilan in points:
                valeur = self.valeur_numerique(
                    bilan.get(champ, "")
                )

                if valeur is not None:
                    valeurs_x.append(date)
                    valeurs_y.append(valeur)

            if valeurs_y:
                # Courbe sans marqueurs ronds
                axe.plot(
                    valeurs_x,
                    valeurs_y,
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

        axe.set_title("Évolution")
        axe.set_xlabel("")
        axe.set_ylabel("")

        axe.xaxis.set_major_locator(
            mdates.YearLocator()
        )
        axe.xaxis.set_major_formatter(
            mdates.DateFormatter("%Y")
        )

        # Années inclinées à 45 degrés
        axe.tick_params(
            axis="x",
            labelsize=9,
            rotation=45
        )

        for etiquette in axe.get_xticklabels():
            etiquette.set_rotation(45)
            etiquette.set_horizontalalignment("right")

        axe.tick_params(axis="y", labelsize=9)
        axe.grid(True, linestyle="--", alpha=0.5)
        axe.legend()

        # Marges du graphique
        marges = {
            "gauche": 0.10,
            "droite": 0.95,
            "bas": 0.25,
            "haut": 0.90
        }

        marges.update(
            self.parametres.get("marges_graphique", {})
        )

        figure.subplots_adjust(
            left=marges["gauche"],
            right=marges["droite"],
            bottom=marges["bas"],
            top=marges["haut"]
        )

        # Barre supérieure bleu clair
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
        barre.configure(background="#cfe8fb")
        barre.pack(side="right", padx=5)
        barre.update()

        # Icônes légèrement réduites et recolorées en bleu foncé
        barre.images_personnalisees = []

        fichiers_icones = [
            "home",
            "back",
            "forward",
            "move",
            "zoom",
            "filesave"
        ]

        chemin_icones = os.path.join(
            matplotlib.get_data_path(),
            "images"
        )

        boutons_outils = [
            enfant for enfant in barre.winfo_children()
            if isinstance(enfant, tk.Button)
        ]

        for bouton, nom_icone in zip(
            boutons_outils, fichiers_icones
        ):
            try:
                chemin_icone = os.path.join(
                    chemin_icones, nom_icone + ".png"
                )

                image = Image.open(
                    chemin_icone
                ).convert("RGBA")

                image = image.resize(
                    (20, 20),
                    Image.Resampling.LANCZOS
                )

                pixels = image.load()

                for py in range(image.height):
                    for px in range(image.width):
                        rouge, vert, bleu, alpha = pixels[px, py]

                        if alpha > 0:
                            pixels[px, py] = (
                                20, 58, 92, alpha
                            )

                icone = ImageTk.PhotoImage(image)
                barre.images_personnalisees.append(icone)

                bouton.configure(
                    image=icone,
                    background="#cfe8fb",
                    activebackground="#b9dcf5",
                    relief="flat",
                    borderwidth=0,
                    padx=3,
                    pady=3
                )

            except Exception:
                try:
                    bouton.configure(
                        background="#cfe8fb",
                        activebackground="#b9dcf5",
                        relief="flat"
                    )
                except tk.TclError:
                    pass

        # Harmonisation du fond des autres éléments de la barre
        for enfant in barre.winfo_children():
            try:
                enfant.configure(
                    background="#cfe8fb",
                    activebackground="#b9dcf5",
                    relief="flat"
                )
            except tk.TclError:
                pass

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
                titre, cle, minimum, maximum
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

        # Bouton blanc avec le même texte bleu que "Ajouter le bilan"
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
            self.parametres["geometrie_graphique"] = (
                fenetre.geometry()
            )
            self.parametres["marges_graphique"] = marges
            self.enregistrer_parametres()
            fenetre.destroy()

        fenetre.protocol(
            "WM_DELETE_WINDOW",
            fermer_graphique
        )


if __name__ == "__main__":
    fenetre = tk.Tk()
    application = Application(fenetre)
    fenetre.mainloop()
