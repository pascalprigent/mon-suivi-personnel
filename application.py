
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
import sys

CHAMPS = ["Date", "HG", "TGO", "TGP", "GGT", "LDL", "CHL"]


def dossier_application():
    dossier = os.getenv("APPDATA")
    if not dossier:
        dossier = os.path.expanduser("~")
    dossier = os.path.join(dossier, "MonSuiviPersonnel")
    os.makedirs(dossier, exist_ok=True)
    return dossier


FICHIER_PARAMETRES = os.path.join(
    dossier_application(), "parametres.json"
)


class Application:
    def __init__(self, root):
        self.root = root
        self.root.title("Mon suivi personnel - Laboratoire")
        self.root.geometry("950x600")

        self.bilans = []
        self.fichier = None
        self.entrees = {}

        self.creer_interface()
        self.charger_dernier_fichier()

    def creer_interface(self):
        formulaire = ttk.LabelFrame(
            self.root, text="Nouveau bilan", padding=10
        )
        formulaire.pack(fill="x", padx=10, pady=10)

        for colonne, champ in enumerate(CHAMPS):
            ttk.Label(formulaire, text=champ).grid(
                row=0, column=colonne, padx=5, pady=5
            )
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
                    "<Return>", lambda event: self.ajouter()
                )

        ttk.Button(
            formulaire, text="Ajouter le bilan",
            command=self.ajouter
        ).grid(row=2, column=0, columnspan=7, pady=10)

        cadre = ttk.LabelFrame(
            self.root, text="Historique des bilans", padding=10
        )
        cadre.pack(fill="both", expand=True, padx=10, pady=5)

        colonnes = [c.lower() for c in CHAMPS]
        self.tableau = ttk.Treeview(
            cadre, columns=colonnes, show="headings"
        )

        for champ in CHAMPS:
            self.tableau.heading(champ.lower(), text=champ)
            self.tableau.column(
                champ.lower(), width=110, anchor="center"
            )

        self.tableau.pack(fill="both", expand=True)

        boutons = ttk.Frame(self.root)
        boutons.pack(pady=10)

        ttk.Button(
            boutons, text="Ouvrir un fichier",
            command=self.ouvrir
        ).pack(side="left", padx=5)

        ttk.Button(
            boutons, text="Enregistrer",
            command=self.enregistrer
        ).pack(side="left", padx=5)

        ttk.Button(
            boutons, text="Supprimer le bilan sélectionné",
            command=self.supprimer
        ).pack(side="left", padx=5)

        self.statut = ttk.Label(
            self.root, text="Aucun fichier ouvert"
        )
        self.statut.pack(pady=5)

    def memoriser_fichier(self):
        try:
            with open(FICHIER_PARAMETRES, "w", encoding="utf-8") as f:
                json.dump(
                    {"dernier_fichier": self.fichier},
                    f, ensure_ascii=False, indent=2
                )
        except Exception:
            pass

    def charger_dernier_fichier(self):
        try:
            with open(FICHIER_PARAMETRES, "r", encoding="utf-8") as f:
                parametres = json.load(f)

            chemin = parametres.get("dernier_fichier")

            if chemin and os.path.isfile(chemin):
                with open(chemin, "r", encoding="utf-8") as f:
                    donnees = json.load(f)

                if isinstance(donnees, list):
                    self.bilans = donnees
                    self.fichier = chemin
                    self.actualiser()
                    self.statut.config(
                        text="Fichier chargé : " + os.path.basename(chemin)
                    )
        except Exception:
            pass

    def focus_champ(self, nom):
        self.entrees[nom].focus_set()
        return "break"

    def actualiser(self):
        for element in self.tableau.get_children():
            self.tableau.delete(element)

        for bilan in self.bilans:
            valeurs = [bilan.get(c, "") for c in CHAMPS]
            self.tableau.insert("", "end", values=valeurs)

    def ajouter(self):
        bilan = {
            champ: self.entrees[champ].get().strip()
            for champ in CHAMPS
        }

        if not bilan["Date"]:
            messagebox.showwarning(
                "Date manquante", "Merci de renseigner la date."
            )
            self.entrees["Date"].focus_set()
            return "break"

        self.bilans.append(bilan)
        self.bilans.sort(key=lambda b: b.get("Date", ""))
        self.actualiser()

        for entree in self.entrees.values():
            entree.delete(0, tk.END)

        self.entrees["Date"].focus_set()
        return "break"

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
                raise ValueError("Format incorrect")

            self.bilans = donnees
            self.fichier = chemin
            self.actualiser()
            self.memoriser_fichier()

            self.statut.config(
                text="Fichier ouvert : " + os.path.basename(chemin)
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
            with open(self.fichier, "w", encoding="utf-8") as f:
                json.dump(
                    self.bilans, f,
                    ensure_ascii=False, indent=2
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
                "Sélection", "Sélectionnez d'abord un bilan."
            )
            return

        if not messagebox.askyesno(
            "Confirmation", "Supprimer le bilan sélectionné ?"
        ):
            return

        index = self.tableau.index(selection[0])
        del self.bilans[index]
        self.actualiser()


if __name__ == "__main__":
    fenetre = tk.Tk()
    application = Application(fenetre)
    fenetre.mainloop()
