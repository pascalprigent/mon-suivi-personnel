import json
import os
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk

BLEU = "#1769aa"
BLEU_FONCE = "#145a8d"
BLEU_CLAIR = "#eaf4fc"
FICHIER_BANNIERE_EDF = "Banniere_Edf.png"

COLONNES = (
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
)

# Colonnes d'index 1 à 6 (2e à 7e colonne : AB, % AB, HC, % HC, HP, % HP)
COLONNES_2_A_7 = ("AB", "% AB", "HC", "% HC", "HP", "% HP")


def dossier_application():
    dossier = os.getenv("APPDATA") or os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


def chemin_donnees_edf():
    return os.path.join(dossier_application(), "edf.json")


def chemin_ressource(nom_fichier):
    dossier_script = os.path.dirname(os.path.abspath(__file__))
    dossier_pyinstaller = getattr(sys, "_MEIPASS", None)

    variantes = [
        nom_fichier,
        nom_fichier.replace("é", "e"),
        nom_fichier.replace("e", "é"),
        nom_fichier.lower(),
    ]

    candidats = []
    for nom in variantes:
        if dossier_pyinstaller:
            candidats.append(os.path.join(dossier_pyinstaller, nom))
        candidats.extend([
            os.path.join(dossier_script, nom),
            os.path.join(os.getcwd(), nom),
            os.path.join(dossier_application(), nom),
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


class EdfPage:
    """Page de suivi de la consommation électrique (EDF)."""

    def __init__(self, parent, retour_menu=None):
        self.parent = parent
        self.retour_menu = retour_menu
        self.fichier_donnees = chemin_donnees_edf()

        self.image_banniere_originale = None
        self.image_banniere = None
        self.largeur_banniere = 0
        self.redimensionnement_id = None

        self.lignes = []
        self.champs = {}

        self.toplevel = self.parent.winfo_toplevel()
        self.toplevel.configure(bg="white")

        self.charger_donnees()
        self.creer_interface()
        self.rafraichir_tableau()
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
        peut_retourner = callable(self.retour_menu)
        cadre = tk.Frame(
            parent,
            bg=BLEU_CLAIR,
            bd=0,
            highlightthickness=0,
            cursor="hand2" if peut_retourner else ""
        )
        cadre.pack(fill="x", padx=0, pady=0)
        if peut_retourner:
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
                    cursor="hand2" if peut_retourner else ""
                )
                self.label_banniere.pack(fill="both", expand=True)
                if peut_retourner:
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
            cursor="hand2" if peut_retourner else ""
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
        if self.image_banniere_originale is None or largeur <= 1:
            return
        self.largeur_banniere = largeur
        img = self.image_banniere_originale
        hauteur = max(110, min(290, int(img.height * largeur / img.width) + 30))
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
        principal.pack(fill="both", expand=True, padx=0, pady=0)

        self.afficher_banniere(principal)

        tk.Label(
            principal,
            text="CONSO EDF",
            font=("Segoe UI", 20, "bold"),
            fg=BLEU_FONCE,
            bg="white"
        ).pack(pady=(12, 6))

        # Formulaire de saisie
        cadre_saisie = tk.LabelFrame(
            principal,
            text="Saisie d'un relevé",
            font=("Segoe UI", 10, "bold"),
            fg=BLEU_FONCE,
            bg="white",
            padx=12,
            pady=10
        )
        cadre_saisie.pack(fill="x", padx=16, pady=(0, 10))

        champs_saisie = (
            "Date",
            "AB",
            "HC",
            "HP",
            "Année",
            "TOTAL HC",
            "TOTAL HP",
        )
        placeholders = {
            "Date": "ex. 2026-01-15",
            "AB": "0,00",
            "HC": "0,00",
            "HP": "0,00",
            "Année": "2026",
            "TOTAL HC": "0,00",
            "TOTAL HP": "0,00",
        }

        for idx, nom in enumerate(champs_saisie):
            tk.Label(
                cadre_saisie,
                text=nom,
                font=("Segoe UI", 9, "bold"),
                fg="#333333",
                bg="white"
            ).grid(row=0, column=idx, padx=5, pady=(0, 2), sticky="w")

            entree = tk.Entry(cadre_saisie, font=("Segoe UI", 10), width=13)
            entree.grid(row=1, column=idx, padx=5, pady=(0, 4), sticky="ew")
            self.champs[nom] = entree

            tk.Label(
                cadre_saisie,
                text=placeholders[nom],
                font=("Segoe UI", 8),
                fg="#888888",
                bg="white"
            ).grid(row=2, column=idx, padx=5, sticky="w")

        cadre_boutons = tk.Frame(cadre_saisie, bg="white")
        cadre_boutons.grid(row=1, column=len(champs_saisie), rowspan=2, padx=(10, 2))

        tk.Button(
            cadre_boutons,
            text="Ajouter / Enregistrer",
            command=self.ajouter_ou_modifier_ligne,
            font=("Segoe UI", 9, "bold"),
            fg="white",
            bg=BLEU,
            activebackground=BLEU_FONCE,
            activeforeground="white",
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2"
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            cadre_boutons,
            text="Nouveau",
            command=self.effacer_formulaire,
            font=("Segoe UI", 9),
            fg="#333333",
            bg="#e3f2fd",
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2"
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            cadre_boutons,
            text="Supprimer sélection",
            command=self.supprimer_selection,
            font=("Segoe UI", 9),
            fg="#333333",
            bg="#eceff1",
            relief="flat",
            padx=10,
            pady=6,
            cursor="hand2"
        ).pack(side="left")

        # Tableau
        cadre_tableau = tk.Frame(principal, bg="white")
        cadre_tableau.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        style = ttk.Style()
        style.configure("Edf.Treeview", font=("Segoe UI", 9), rowheight=28)
        style.configure("Edf.Treeview.Heading", font=("Segoe UI", 9, "bold"))

        self.tree = ttk.Treeview(
            cadre_tableau,
            columns=COLONNES,
            show="headings",
            style="Edf.Treeview",
            selectmode="browse"
        )

        for col in COLONNES:
            self.tree.heading(col, text=col)
            largeur = 110 if col == "Date" else 92
            ancrage = "center" if col == "Date" else "e"
            self.tree.column(col, width=largeur, anchor=ancrage, stretch=True)

        scroll_y = ttk.Scrollbar(cadre_tableau, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(cadre_tableau, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        cadre_tableau.grid_rowconfigure(0, weight=1)
        cadre_tableau.grid_columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self.charger_selection_dans_formulaire)

        self.label_statut = tk.Label(
            principal,
            text="Colonnes 2 à 7 à 2 décimales · % AB, % HC, % HP : évolution depuis la 1re date · TOTAL H = TOTAL HC + TOTAL HP",
            font=("Segoe UI", 9),
            fg="#555555",
            bg="white"
        )
        self.label_statut.pack(anchor="w", padx=16, pady=(0, 8))

    def _calculer_lignes_enrichies(self):
        """Calcule % AB, % HC, % HP (évolution depuis la 1re valeur valide) et TOTAL H."""
        base_ab = None
        base_hc = None
        base_hp = None

        for ligne in self.lignes:
            if base_ab is None:
                v = parse_nombre(ligne.get("AB"))
                if v is not None and v != 0:
                    base_ab = v
            if base_hc is None:
                v = parse_nombre(ligne.get("HC"))
                if v is not None and v != 0:
                    base_hc = v
            if base_hp is None:
                v = parse_nombre(ligne.get("HP"))
                if v is not None and v != 0:
                    base_hp = v

        resultat = []
        for ligne in self.lignes:
            date_val = str(ligne.get("Date", "")).strip()
            ab_val = parse_nombre(ligne.get("AB"))
            hc_val = parse_nombre(ligne.get("HC"))
            hp_val = parse_nombre(ligne.get("HP"))
            annee_val = str(ligne.get("Année", "")).strip()
            total_hc_val = parse_nombre(ligne.get("TOTAL HC"))
            total_hp_val = parse_nombre(ligne.get("TOTAL HP"))

            pct_ab = ((ab_val - base_ab) / base_ab * 100.0) if (ab_val is not None and base_ab) else None
            pct_hc = ((hc_val - base_hc) / base_hc * 100.0) if (hc_val is not None and base_hc) else None
            pct_hp = ((hp_val - base_hp) / base_hp * 100.0) if (hp_val is not None and base_hp) else None

            if total_hc_val is not None or total_hp_val is not None:
                total_h = (total_hc_val or 0.0) + (total_hp_val or 0.0)
            else:
                total_h = None

            ligne_enrichie = {
                "Date": date_val,
                "AB": formater_2_dec(ab_val),
                "% AB": formater_2_dec(pct_ab),
                "HC": formater_2_dec(hc_val),
                "% HC": formater_2_dec(pct_hc),
                "HP": formater_2_dec(hp_val),
                "% HP": formater_2_dec(pct_hp),
                "Année": annee_val,
                "TOTAL HC": formater_2_dec(total_hc_val),
                "TOTAL HP": formater_2_dec(total_hp_val),
                "TOTAL H": formater_2_dec(total_h),
            }
            resultat.append(ligne_enrichie)

        return resultat

    def rafraichir_tableau(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        lignes_enrichies = self._calculer_lignes_enrichies()
        for ligne in lignes_enrichies:
            valeurs = [ligne.get(col, "") for col in COLONNES]
            self.tree.insert("", "end", values=valeurs)

    def effacer_formulaire(self):
        for entree in self.champs.values():
            entree.delete(0, tk.END)
        self.tree.selection_remove(self.tree.selection())

    def charger_selection_dans_formulaire(self, event=None):
        selection = self.tree.selection()
        if not selection:
            return
        index = self.tree.index(selection[0])
        if 0 <= index < len(self.lignes):
            ligne = self.lignes[index]
            for nom, entree in self.champs.items():
                entree.delete(0, tk.END)
                val = ligne.get(nom, "")
                if nom in ("AB", "HC", "HP", "TOTAL HC", "TOTAL HP") and val != "":
                    val = formater_2_dec(val)
                entree.insert(0, val)

    def ajouter_ou_modifier_ligne(self):
        donnees = {}
        champs_numeriques = ("AB", "HC", "HP", "TOTAL HC", "TOTAL HP")

        for nom, entree in self.champs.items():
            texte = entree.get().strip()
            if nom in champs_numeriques and texte:
                if parse_nombre(texte) is None:
                    messagebox.showwarning(
                        "Valeur invalide",
                        f"Le champ « {nom} » doit être un nombre valide.",
                        parent=self.toplevel
                    )
                    return
                texte = formater_2_dec(texte)
            donnees[nom] = texte

        if not any(donnees.values()):
            return

        selection = self.tree.selection()
        if selection:
            index = self.tree.index(selection[0])
            self.lignes[index] = donnees
        else:
            self.lignes.append(donnees)

        self.enregistrer_donnees()
        self.rafraichir_tableau()
        self.effacer_formulaire()

    def supprimer_selection(self):
        selection = self.tree.selection()
        if not selection:
            return
        index = self.tree.index(selection[0])
        if 0 <= index < len(self.lignes):
            del self.lignes[index]
            self.enregistrer_donnees()
            self.rafraichir_tableau()
            self.effacer_formulaire()

    def charger_donnees(self):
        if not os.path.isfile(self.fichier_donnees):
            self.lignes = []
            return
        try:
            with open(self.fichier_donnees, "r", encoding="utf-8") as f:
                contenu = json.load(f)
            if isinstance(contenu, list):
                self.lignes = contenu
            elif isinstance(contenu, dict):
                self.lignes = list(contenu.get("lignes", []))
        except Exception as erreur:
            messagebox.showwarning(
                "Chargement EDF",
                f"Impossible de charger les données précédentes.\n\n{erreur}",
                parent=self.toplevel
            )
            self.lignes = []

    def enregistrer_donnees(self):
        try:
            with open(self.fichier_donnees, "w", encoding="utf-8") as f:
                json.dump({"lignes": self.lignes}, f, ensure_ascii=False, indent=2)
        except Exception as erreur:
            messagebox.showerror(
                "Enregistrement EDF",
                f"Impossible d'enregistrer les données.\n\n{erreur}",
                parent=self.toplevel
            )
