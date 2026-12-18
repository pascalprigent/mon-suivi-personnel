import csv
import json
import os
import sys
import threading
import tkinter as tk
import unicodedata
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageTk


# ============================================================
# CONFIGURATION EDF
# ============================================================

CHAMPS = [
    "Date",
    "AB",
    "% AB",
    "HC",
    "% HC",
    "HP",
    "% HP",
    "Année",
    "TOTAL HC",
    "TOTAL HP",
    "TOTAL H",
]

CHAMPS_SAISIE = ["Date", "AB", "HC", "HP", "TOTAL HC", "TOTAL HP"]

BLEU = "#1769aa"
BLEU_FONCE = "#145a8d"
BLEU_CLAIR = "#eaf4fc"

FICHIER_BANNIERE_EDF = "Bannière_Edf.png"
HAUTEUR_BANNIERE_EDF = 230


def dossier_application():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


FICHIER_PARAMETRES_EDF = os.path.join(
    dossier_application(), "parametres_edf.json"
)


def chemin_ressource(nom_fichier):
    dossiers = []

    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
        dossiers.append(os.path.join(exe_dir, "_internal"))
        dossiers.append(exe_dir)

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dossiers.append(meipass)

    dossiers.append(os.path.dirname(os.path.abspath(__file__)))
    dossiers.append(os.getcwd())
    dossiers.append(dossier_application())

    variantes = [
        nom_fichier,
        unicodedata.normalize("NFC", nom_fichier),
        unicodedata.normalize("NFD", nom_fichier),
        nom_fichier.replace("è", "e").replace("é", "e"),
        nom_fichier.lower(),
    ]

    for dossier in dossiers:
        if not dossier:
            continue
        for nom in variantes:
            chemin = os.path.join(dossier, nom)
            if os.path.isfile(chemin):
                return chemin

    return None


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


def parse_nombre(valeur):
    if valeur is None:
        return None
    texte = str(valeur).strip().replace(" ", "").replace("%", "").replace(",", ".")
    if not texte:
        return None
    try:
        return float(texte)
    except ValueError:
        return None


def formater_2_dec(valeur):
    nombre = parse_nombre(valeur)
    if nombre is None:
        return ""
    return f"{nombre:.2f}".replace(".", ",")


def extraire_annee(date_texte):
    texte = str(date_texte or "").strip()
    if not texte:
        return ""
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return str(datetime.strptime(texte, fmt).year)
        except ValueError:
            pass
    for morceau in texte.replace("/", "-").replace(".", "-").split("-"):
        if len(morceau) == 4 and morceau.isdigit():
            return morceau
    return ""


# ============================================================
# PAGE EDF
# ============================================================

class EdfPage:
    """Page de suivi de la consommation électrique (EDF)."""

    def __init__(self, parent, retour_menu=None):
        self.parent = parent
        self.retour_menu = retour_menu

        self.releves = []
        self.fichier = None
        self.entrees = {}
        self.index_modification = None
        self.parametres = {}
        self.icones_boutons = {}

        self.image_banniere_originale = None
        self.image_banniere = None
        self.largeur_banniere = 0
        self.redimensionnement_id = None
        self.label_banniere = None
        self._erreur_banniere = None

        self.toplevel = self.parent.winfo_toplevel()
        self.toplevel.configure(bg="white")

        self.charger_parametres()
        self.creer_interface()
        self.configurer_fermeture_fenetre()
        self.charger_dernier_fichier()

        maximiser_fenetre(self.toplevel)
        self.toplevel.after_idle(lambda: maximiser_fenetre(self.toplevel))
        self.parent.after(500, self.precharger_graphiques)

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

    def precharger_graphiques(self):
        def charger_modules():
            try:
                from matplotlib.backends.backend_agg import FigureCanvasAgg
                from matplotlib.figure import Figure

                figure = Figure(figsize=(2, 2), dpi=80)
                canvas = FigureCanvasAgg(figure)
                axe = figure.add_subplot(111)
                axe.plot([0, 1], [0, 1])
                canvas.draw()
            except Exception:
                pass

        threading.Thread(target=charger_modules, daemon=True).start()

    # --------------------------------------------------------
    # BANNIERE EDF
    # --------------------------------------------------------

    def afficher_banniere(self, parent):
        peut_retourner = callable(self.retour_menu)
        cadre = tk.Frame(
            parent,
            bg=BLEU_CLAIR,
            height=HAUTEUR_BANNIERE_EDF,
            bd=0,
            highlightthickness=0,
            cursor="hand2" if peut_retourner else "",
        )
        cadre.pack(fill="x", padx=0, pady=0)
        cadre.pack_propagate(False)
        if peut_retourner:
            cadre.bind("<Button-1>", lambda e: self.revenir_menu())

        chemin_trouve = chemin_ressource(FICHIER_BANNIERE_EDF)

        if chemin_trouve:
            try:
                with Image.open(chemin_trouve) as img:
                    self.image_banniere_originale = img.convert("RGB")

                self.label_banniere = tk.Label(
                    cadre,
                    bg=BLEU_CLAIR,
                    bd=0,
                    highlightthickness=0,
                    cursor="hand2" if peut_retourner else "",
                )
                self.label_banniere.pack(fill="both", expand=True)
                if peut_retourner:
                    self.label_banniere.bind("<Button-1>", lambda e: self.revenir_menu())
                self.label_banniere.bind("<Configure>", self._planifier_redimension)

                self.toplevel.update_idletasks()
                largeur_init = (
                    self.toplevel.winfo_width()
                    if self.toplevel.winfo_width() > 50
                    else max(400, self.toplevel.winfo_screenwidth())
                )
                self._appliquer_redimension(largeur_init)
                return
            except Exception as erreur:
                self.image_banniere_originale = None
                self._erreur_banniere = (
                    f"Bannière EDF illisible ({chemin_trouve}) : {erreur}"
                )
        else:
            self._erreur_banniere = f"Bannière introuvable : {FICHIER_BANNIERE_EDF}"

        secours = tk.Label(
            cadre,
            text="CONSO EDF",
            font=("Segoe UI", 21, "bold"),
            fg=BLEU,
            bg=BLEU_CLAIR,
            cursor="hand2" if peut_retourner else "",
        )
        secours.pack(expand=True, pady=39)
        if peut_retourner:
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
        if (
            self.image_banniere_originale is None
            or self.label_banniere is None
            or largeur <= 1
        ):
            return
        self.largeur_banniere = largeur
        img = self.image_banniere_originale

        hauteur_cible = HAUTEUR_BANNIERE_EDF
        ratio = min(largeur / img.width, hauteur_cible / img.height)
        nouvelle_largeur = max(1, int(img.width * ratio))
        nouvelle_hauteur = max(1, int(img.height * ratio))

        resample = getattr(
            getattr(Image, "Resampling", Image),
            "LANCZOS",
            Image.BICUBIC,
        )
        redimensionnee = img.resize((nouvelle_largeur, nouvelle_hauteur), resample)

        toile = Image.new("RGB", (largeur, hauteur_cible), BLEU_CLAIR)
        offset_x = (largeur - nouvelle_largeur) // 2
        offset_y = (hauteur_cible - nouvelle_hauteur) // 2
        toile.paste(redimensionnee, (offset_x, offset_y))

        photo = ImageTk.PhotoImage(toile)
        self.image_banniere = photo
        self.label_banniere.image = photo
        self.label_banniere.config(image=photo, height=hauteur_cible)

    # --------------------------------------------------------
    # ICONES
    # --------------------------------------------------------

    def creer_icone(self, type_icone):
        image = Image.new("RGBA", (36, 36), (255, 255, 255, 0))
        dessin = ImageDraw.Draw(image)
        bleu, clair = "#1674bd", "#dceeff"

        if type_icone == "importer":
            dessin.rounded_rectangle((11, 3, 25, 22), radius=3, outline=bleu, width=3)
            dessin.line((18, 12, 18, 29), fill=bleu, width=4)
            dessin.polygon([(9, 22), (18, 32), (27, 22)], fill=bleu)
            dessin.line((7, 34, 29, 34), fill=bleu, width=3)
        elif type_icone == "ouvrir":
            dessin.polygon(
                [(3, 10), (15, 10), (19, 14), (33, 14), (31, 31), (4, 31)],
                fill=clair,
                outline=bleu,
            )
            dessin.line((3, 14, 33, 14), fill=bleu, width=3)
        elif type_icone == "enregistrer":
            dessin.rounded_rectangle((4, 4, 32, 32), radius=3, fill=clair, outline=bleu, width=3)
            dessin.rectangle((10, 5, 26, 15), fill=bleu, outline=bleu)
            dessin.rectangle((10, 21, 26, 30), fill="white", outline=bleu, width=2)
        elif type_icone == "supprimer":
            dessin.rectangle((10, 11, 27, 32), fill=clair, outline=bleu, width=2)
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

    # --------------------------------------------------------
    # PARAMETRES
    # --------------------------------------------------------

    def charger_parametres(self):
        try:
            with open(FICHIER_PARAMETRES_EDF, "r", encoding="utf-8") as f:
                self.parametres = json.load(f)
        except Exception:
            self.parametres = {}

    def enregistrer_parametres(self):
        try:
            with open(FICHIER_PARAMETRES_EDF, "w", encoding="utf-8") as f:
                json.dump(self.parametres, f, ensure_ascii=False, indent=2)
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

        style.configure("Blanc.TFrame", background="white")
        style.configure("Blanc.TLabelframe", background="white")
        style.configure(
            "Blanc.TLabelframe.Label",
            background="white",
            foreground="#202020",
            font=("Segoe UI", 10, "bold"),
        )
        style.configure("Blanc.TLabel", background="white", foreground="#202020")
        style.configure("Blanc.TEntry", fieldbackground="white", foreground="#202020")
        style.configure(
            "Bleu.TButton",
            background="#dceeff",
            foreground=BLEU_FONCE,
            padding=(12, 7),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Bleu.TButton",
            background=[("active", "#c5e3fb"), ("pressed", "#afd7f5")],
            foreground=[("disabled", "#8a9aa8")],
        )
        style.configure(
            "ActionBlanche.TButton",
            background="white",
            foreground=BLEU_FONCE,
            padding=(8, 7),
            font=("Segoe UI", 9, "bold"),
            bordercolor="#e8e8e8",
            lightcolor="white",
            darkcolor="white",
            relief="flat",
        )
        style.map(
            "ActionBlanche.TButton",
            background=[("active", "#f3f8fc"), ("pressed", "#eaf4fc")],
            foreground=[("active", BLEU_FONCE), ("pressed", BLEU_FONCE)],
        )
        style.configure(
            "Clair.Vertical.TScrollbar",
            background="#f5f5f5",
            troughcolor="#fcfcfc",
            bordercolor="#fcfcfc",
            arrowcolor="#d8d8d8",
            lightcolor="#f5f5f5",
            darkcolor="#f5f5f5",
            relief="flat",
        )

        principal = ttk.Frame(self.parent, style="Blanc.TFrame")
        principal.pack(fill="both", expand=True, padx=0, pady=0)

        self.afficher_banniere(principal)

        formulaire = ttk.LabelFrame(
            principal,
            text="Nouveau relevé EDF",
            padding=10,
            style="Blanc.TLabelframe",
        )
        formulaire.pack(fill="x", padx=10, pady=5)

        for colonne, champ in enumerate(CHAMPS_SAISIE):
            formulaire.grid_columnconfigure(colonne, weight=1, uniform="champs_edf")

            ttk.Label(
                formulaire,
                text=champ,
                style="Blanc.TLabel",
                anchor="center",
            ).grid(row=0, column=colonne, padx=5, pady=4, sticky="ew")

            entree = ttk.Entry(formulaire, width=12, style="Blanc.TEntry")
            entree.grid(row=1, column=colonne, padx=5, pady=4, sticky="ew")
            self.entrees[champ] = entree

        for index, champ in enumerate(CHAMPS_SAISIE):
            if index < len(CHAMPS_SAISIE) - 1:
                suivant = CHAMPS_SAISIE[index + 1]
                self.entrees[champ].bind(
                    "<Return>",
                    lambda event, nom=suivant: self.focus_champ(nom),
                )
            else:
                self.entrees[champ].bind(
                    "<Return>",
                    lambda event: self.action_formulaire(),
                )

        self.bouton_ajouter = ttk.Button(
            formulaire,
            text="Ajouter le relevé",
            command=self.action_formulaire,
            style="Bleu.TButton",
        )
        self.bouton_ajouter.grid(row=2, column=0, columnspan=3, pady=8)

        self.bouton_annuler = ttk.Button(
            formulaire,
            text="Annuler la modification",
            command=self.annuler_modification,
            state="disabled",
            style="Bleu.TButton",
        )
        self.bouton_annuler.grid(row=2, column=3, columnspan=3, pady=8)

        cadre = ttk.LabelFrame(
            principal,
            text="Historique des relevés",
            padding=10,
            style="Blanc.TLabelframe",
        )
        cadre.pack(fill="both", expand=True, padx=10, pady=5)

        style.configure(
            "Historique.Treeview",
            rowheight=25,
            font=("Segoe UI", 10),
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#202020",
        )
        style.configure(
            "Historique.Treeview.Heading",
            background="#cfe8fb",
            foreground=BLEU_FONCE,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padding=(5, 7),
        )

        colonnes = [c.lower() for c in CHAMPS]
        self.tableau = ttk.Treeview(
            cadre,
            columns=colonnes,
            show="headings",
            selectmode="browse",
            style="Historique.Treeview",
        )

        for champ in CHAMPS:
            self.tableau.heading(champ.lower(), text=champ)
            largeur = 110 if champ == "Date" else 88
            self.tableau.column(
                champ.lower(),
                width=largeur,
                minwidth=60,
                anchor="center",
                stretch=True,
            )

        barre_defilement = ttk.Scrollbar(
            cadre,
            orient="vertical",
            command=self.tableau.yview,
            style="Clair.Vertical.TScrollbar",
        )
        self.tableau.configure(yscrollcommand=barre_defilement.set)

        self.tableau.pack(side="left", fill="both", expand=True)
        barre_defilement.pack(side="right", fill="y")

        self.tableau.bind("<<TreeviewSelect>>", self.charger_releve_a_modifier)

        boutons = ttk.Frame(principal, style="Blanc.TFrame")
        boutons.pack(fill="x", padx=10, pady=8)

        definitions = [
            ("importer", "Importer CSV", self.importer_csv),
            ("ouvrir", "Ouvrir un fichier", self.ouvrir),
            ("enregistrer", "Enregistrer", self.enregistrer),
            ("supprimer", "Supprimer le relevé sélectionné", self.supprimer),
            ("graphique", "Voir les graphiques", self.afficher_graphiques),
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
                takefocus=False,
            ).pack(side="left", fill="x", expand=True, padx=4, ipady=7)

        texte_statut = (
            self._erreur_banniere
            or "Aucun fichier ouvert · Année auto · % AB/% HC/% HP depuis la 1re date · TOTAL H = TOTAL HC + TOTAL HP"
        )
        self.statut = ttk.Label(
            principal,
            text=texte_statut,
            style="Blanc.TLabel",
        )
        self.statut.pack(pady=5)

    # --------------------------------------------------------
    # DATES, TRI ET CALCULS
    # --------------------------------------------------------

    def date_objet(self, valeur):
        texte = str(valeur or "").strip()
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y"):
            try:
                return datetime.strptime(texte, fmt)
            except ValueError:
                pass
        return None

    def cle_date(self, releve):
        dt = self.date_objet(releve.get("Date", ""))
        if dt is not None:
            return (0, dt)
        return (1, str(releve.get("Date", "")).strip())

    def trier_releves(self):
        self.releves.sort(key=self.cle_date)

    def _calculer_lignes_enrichies(self):
        base_ab = None
        base_hc = None
        base_hp = None

        for releve in self.releves:
            if base_ab is None:
                v = parse_nombre(releve.get("AB"))
                if v is not None and v != 0:
                    base_ab = v
            if base_hc is None:
                v = parse_nombre(releve.get("HC"))
                if v is not None and v != 0:
                    base_hc = v
            if base_hp is None:
                v = parse_nombre(releve.get("HP"))
                if v is not None and v != 0:
                    base_hp = v

        lignes = []
        for releve in self.releves:
            date_val = str(releve.get("Date", "")).strip()
            ab_val = parse_nombre(releve.get("AB"))
            hc_val = parse_nombre(releve.get("HC"))
            hp_val = parse_nombre(releve.get("HP"))
            total_hc_val = parse_nombre(releve.get("TOTAL HC"))
            total_hp_val = parse_nombre(releve.get("TOTAL HP"))

            pct_ab = (
                ((ab_val - base_ab) / base_ab * 100.0)
                if (ab_val is not None and base_ab)
                else None
            )
            pct_hc = (
                ((hc_val - base_hc) / base_hc * 100.0)
                if (hc_val is not None and base_hc)
                else None
            )
            pct_hp = (
                ((hp_val - base_hp) / base_hp * 100.0)
                if (hp_val is not None and base_hp)
                else None
            )

            if total_hc_val is not None or total_hp_val is not None:
                total_h = (total_hc_val or 0.0) + (total_hp_val or 0.0)
            else:
                total_h = None

            lignes.append({
                "Date": date_val,
                "AB": formater_2_dec(ab_val),
                "% AB": formater_2_dec(pct_ab),
                "HC": formater_2_dec(hc_val),
                "% HC": formater_2_dec(pct_hc),
                "HP": formater_2_dec(hp_val),
                "% HP": formater_2_dec(pct_hp),
                "Année": extraire_annee(date_val),
                "TOTAL HC": formater_2_dec(total_hc_val),
                "TOTAL HP": formater_2_dec(total_hp_val),
                "TOTAL H": formater_2_dec(total_h),
            })

        return lignes

    # --------------------------------------------------------
    # FORMULAIRE ET HISTORIQUE
    # --------------------------------------------------------

    def focus_champ(self, nom):
        self.entrees[nom].focus_set()
        return "break"

    def lire_formulaire(self):
        donnees = {}
        champs_numeriques = ("AB", "HC", "HP", "TOTAL HC", "TOTAL HP")
        for champ in CHAMPS_SAISIE:
            texte = self.entrees[champ].get().strip()
            if champ in champs_numeriques and texte:
                if parse_nombre(texte) is None:
                    messagebox.showwarning(
                        "Valeur invalide",
                        f"Le champ « {champ} » doit être un nombre valide.",
                        parent=self.toplevel,
                    )
                    return None
                texte = formater_2_dec(texte)
            donnees[champ] = texte
        donnees["Année"] = extraire_annee(donnees["Date"])
        return donnees

    def vider_formulaire(self):
        for entree in self.entrees.values():
            entree.delete(0, tk.END)
        self.index_modification = None
        self.bouton_ajouter.config(text="Ajouter le relevé")
        self.bouton_annuler.config(state="disabled")

    def actualiser(self):
        for element in self.tableau.get_children():
            self.tableau.delete(element)

        for index, ligne in enumerate(self._calculer_lignes_enrichies()):
            valeurs = [ligne.get(champ, "") for champ in CHAMPS]
            self.tableau.insert("", "end", iid=str(index), values=valeurs)

    def afficher_dernier_releve(self):
        if not self.releves:
            return
        dernier_id = str(len(self.releves) - 1)
        self.tableau.see(dernier_id)
        self.tableau.focus(dernier_id)

    def action_formulaire(self):
        if self.index_modification is not None:
            return self.valider_modification()
        return self.ajouter()

    def ajouter(self):
        releve = self.lire_formulaire()
        if releve is None:
            return "break"
        if not releve["Date"]:
            messagebox.showwarning(
                "Date manquante",
                "Merci de renseigner la date.",
                parent=self.toplevel,
            )
            self.entrees["Date"].focus_set()
            return "break"

        self.releves.append(releve)
        self.trier_releves()
        self.actualiser()
        self.vider_formulaire()
        self.statut.config(text="Relevé ajouté. Pensez à enregistrer.")
        return "break"

    def charger_releve_a_modifier(self, evenement=None):
        selection = self.tableau.selection()
        if not selection:
            return
        index = int(selection[0])
        if not (0 <= index < len(self.releves)):
            return
        releve = self.releves[index]

        for champ in CHAMPS_SAISIE:
            self.entrees[champ].delete(0, tk.END)
            self.entrees[champ].insert(0, str(releve.get(champ, "")))

        self.index_modification = index
        self.bouton_ajouter.config(text="Valider la modification")
        self.bouton_annuler.config(state="normal")
        self.entrees["Date"].focus_set()
        self.statut.config(text="Modification du relevé sélectionné")

    def valider_modification(self):
        releve = self.lire_formulaire()
        if releve is None:
            return "break"
        if not releve["Date"]:
            messagebox.showwarning(
                "Date manquante",
                "Merci de renseigner la date.",
                parent=self.toplevel,
            )
            self.entrees["Date"].focus_set()
            return "break"
        if self.index_modification is None:
            return self.ajouter()

        self.releves[self.index_modification] = releve
        self.trier_releves()
        self.actualiser()
        self.vider_formulaire()
        self.statut.config(text="Relevé modifié. Pensez à enregistrer.")
        return "break"

    def annuler_modification(self):
        self.vider_formulaire()
        self.tableau.selection_remove(self.tableau.selection())
        self.statut.config(text="Modification annulée.")

    # --------------------------------------------------------
    # IMPORT CSV, OUVERTURE, ENREGISTREMENT, SUPPRESSION
    # --------------------------------------------------------

    def importer_csv(self):
        chemin = filedialog.askopenfilename(
            title="Importer les données EDF",
            filetypes=[("Fichiers CSV", "*.csv"), ("Tous les fichiers", "*.*")],
        )
        if not chemin:
            return

        if not messagebox.askyesno(
            "Remplacer les données",
            "Cette importation va remplacer tous les relevés actuellement affichés.\n\nSouhaitez-vous continuer ?",
            parent=self.toplevel,
        ):
            return

        try:
            with open(chemin, "r", encoding="utf-8-sig", newline="") as fichier_csv:
                extrait = fichier_csv.read(4096)
                fichier_csv.seek(0)
                try:
                    dialecte = csv.Sniffer().sniff(extrait, delimiters=",;")
                except csv.Error:
                    dialecte = csv.excel

                lecteur = csv.DictReader(fichier_csv, dialect=dialecte)
                nouveaux = []
                for ligne in lecteur:
                    date_val = (ligne.get("Date", "") or "").strip()
                    if not date_val and not any((v or "").strip() for v in ligne.values()):
                        continue
                    nouveaux.append({
                        "Date": date_val,
                        "AB": (ligne.get("AB", "") or "").strip(),
                        "HC": (ligne.get("HC", "") or "").strip(),
                        "HP": (ligne.get("HP", "") or "").strip(),
                        "Année": extraire_annee(date_val),
                        "TOTAL HC": (ligne.get("TOTAL HC", "") or "").strip(),
                        "TOTAL HP": (ligne.get("TOTAL HP", "") or "").strip(),
                    })

            if not nouveaux:
                raise ValueError("Aucun relevé trouvé dans le fichier.")

            self.releves = nouveaux
            self.trier_releves()
            self.actualiser()
            self.vider_formulaire()
            self.fichier = None
            self.statut.config(text=f"{len(self.releves)} relevés importés depuis le CSV.")
        except Exception as erreur:
            messagebox.showerror("Erreur d'importation", str(erreur), parent=self.toplevel)

    def charger_dernier_fichier(self):
        chemin = self.parametres.get("dernier_fichier")
        if not chemin or not os.path.isfile(chemin):
            return
        try:
            with open(chemin, "r", encoding="utf-8") as f:
                donnees = json.load(f)
            if isinstance(donnees, list):
                self.releves = donnees
            elif isinstance(donnees, dict):
                self.releves = list(donnees.get("releves", []))
            else:
                return
            self.fichier = chemin
            self.trier_releves()
            self.actualiser()
            self.afficher_dernier_releve()
            self.statut.config(text="Fichier chargé : " + os.path.basename(chemin))
        except Exception as erreur:
            messagebox.showerror("Erreur de chargement", str(erreur), parent=self.toplevel)

    def ouvrir(self):
        chemin = filedialog.askopenfilename(
            title="Ouvrir les relevés EDF",
            filetypes=[("Fichiers JSON", "*.json")],
        )
        if not chemin:
            return
        try:
            with open(chemin, "r", encoding="utf-8") as f:
                donnees = json.load(f)
            if isinstance(donnees, list):
                self.releves = donnees
            elif isinstance(donnees, dict) and isinstance(donnees.get("releves"), list):
                self.releves = list(donnees["releves"])
            else:
                raise ValueError("Format de fichier incorrect.")
            self.fichier = chemin
            self.trier_releves()
            self.actualiser()
            self.memoriser_fichier()
            self.vider_formulaire()
            self.afficher_dernier_releve()
            self.statut.config(text="Fichier ouvert : " + os.path.basename(chemin))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur), parent=self.toplevel)

    def enregistrer(self):
        if not self.fichier:
            chemin = filedialog.asksaveasfilename(
                title="Enregistrer les relevés EDF",
                defaultextension=".json",
                initialfile="edf.json",
                filetypes=[("Fichiers JSON", "*.json")],
            )
            if not chemin:
                return
            self.fichier = chemin
        try:
            with open(self.fichier, "w", encoding="utf-8") as f:
                json.dump(self.releves, f, ensure_ascii=False, indent=2)
            self.memoriser_fichier()
            self.statut.config(text="Relevés enregistrés sur votre PC.")
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur), parent=self.toplevel)

    def supprimer(self):
        selection = self.tableau.selection()
        if not selection:
            messagebox.showinfo(
                "Sélection",
                "Sélectionnez d'abord un relevé.",
                parent=self.toplevel,
            )
            return
        if not messagebox.askyesno(
            "Confirmation",
            "Supprimer le relevé sélectionné ?",
            parent=self.toplevel,
        ):
            return
        del self.releves[int(selection[0])]
        self.vider_formulaire()
        self.actualiser()
        self.statut.config(text="Relevé supprimé. Pensez à enregistrer.")

    # --------------------------------------------------------
    # GRAPHIQUES
    # --------------------------------------------------------

    def afficher_graphiques(self):
        lignes = self._calculer_lignes_enrichies()
        if not lignes:
            messagebox.showinfo("Graphiques", "Aucun relevé à afficher.", parent=self.toplevel)
            return

        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
        except Exception as erreur:
            messagebox.showerror(
                "Erreur graphique",
                "Impossible de charger le module graphique :\n" + str(erreur),
                parent=self.toplevel,
            )
            return

        points = []
        for ligne in lignes:
            dt = self.date_objet(ligne.get("Date", ""))
            if dt is not None:
                points.append((dt, ligne))

        if not points:
            messagebox.showinfo(
                "Graphiques",
                "Aucune date valide pour tracer le graphique.",
                parent=self.toplevel,
            )
            return

        fenetre = tk.Toplevel(self.toplevel)
        fenetre.title("Graphiques EDF")
        fenetre.configure(bg="white")
        fenetre.geometry("960x580")

        figure = Figure(figsize=(9.5, 5.4), dpi=100)
        axe = figure.add_subplot(111)

        dates = [p[0] for p in points]
        for serie, label in (("% AB", "% AB"), ("% HC", "% HC"), ("% HP", "% HP")):
            valeurs = [parse_nombre(p[1].get(serie)) for p in points]
            if any(v is not None for v in valeurs):
                axe.plot(
                    dates,
                    [v if v is not None else 0.0 for v in valeurs],
                    marker="o",
                    label=label,
                )

        axe.set_title("Évolution depuis la première date (%)")
        axe.set_ylabel("%")
        axe.grid(True, linestyle="--", alpha=0.4)
        axe.legend()
        figure.autofmt_xdate()

        canvas = FigureCanvasTkAgg(figure, master=fenetre)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
