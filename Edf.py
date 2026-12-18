import tkinter as tk

BLEU_FONCE = "#145a8d"


class EdfPage:
    """Page de suivi de la consommation électrique (EDF)."""

    def __init__(self, parent, retour_menu=None):
        self.parent = parent
        self.retour_menu = retour_menu
        self.creer_interface()

    def creer_interface(self):
        tk.Label(
            self.parent,
            text="CONSO EDF",
            font=("Segoe UI", 24, "bold"),
            fg=BLEU_FONCE,
            bg="white"
        ).pack(pady=70)

        tk.Label(
            self.parent,
            text="Espace de suivi de la consommation électrique",
            font=("Segoe UI", 13),
            fg="#777777",
            bg="white"
        ).pack()

        tk.Label(
            self.parent,
            text="Cette page sera aménagée prochainement.",
            font=("Segoe UI", 11),
            fg="#999999",
            bg="white"
        ).pack(pady=18)
