# -*- coding: utf-8 -*-
"""
Created on Thu May 21 15:07:16 2026

@author: HP
"""

import sys
import sqlite3,smtplib
import pandas as pd           
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTextEdit, QLabel,
    QMessageBox, QTabWidget, QFormLayout, QDateEdit,
    QDialog, QTableWidget, QTableWidgetItem, QCheckBox,
    QHeaderView,QSizePolicy,QTabBar
)
from PyQt5.QtGui import QPixmap,QFont, QColor
from PyQt5.QtCore import Qt, QDate

# IA (Machine Learning)
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from email.mime.text import MIMEText
from datetime import datetime
import smtplib
from fpdf import FPDF


# ----- Nettoyage du fichier CSV -----
clean_rows = []
with open("data.csv", "r", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split(",")
        if len(parts) == 2:
            clean_rows.append(parts)
        else:
            password = ",".join(parts[:-1])
            strength = parts[-1]
            clean_rows.append([password, strength])

df = pd.DataFrame(clean_rows, columns=["password", "strength"])
df.to_csv("data_clean.csv", index=False)

# ----- Entraînement du modèle IA -----
passwords = df['password']
labels = df['strength']
vectorizer = CountVectorizer(analyzer='char')
X = vectorizer.fit_transform(passwords)
model = LogisticRegression(max_iter=1000)
model.fit(X, labels)

# ----- Fenêtre de connexion -----
class LoginPage(QWidget):
    def __init__(self):
        super().__init__()
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fullname TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL
                )
            """)
            conn.commit()


        self.setWindowTitle("Application de gestion de matériel de construction")
        self.setStyleSheet("background-color: #F5F5F5;")
        layout = QVBoxLayout()

        # Logo
        logo = QLabel()
        pixmap = QPixmap("C:/Users/HP/Desktop/stage/logo entreprise.png")
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaled(150, 150, Qt.KeepAspectRatio))
        logo.setAlignment(Qt.AlignCenter)
        layout.addWidget(logo)

        welcome = QLabel("Bienvenue dans l'application de gestion de matériel de construction")
        welcome.setAlignment(Qt.AlignCenter)
        welcome.setStyleSheet("font-size: 18px; font-weight: bold; color: #3E2723;")
        layout.addWidget(welcome)

        form_layout = QFormLayout()
        self.email = QLineEdit(); self.email.setPlaceholderText("Email")
        self.password = QLineEdit(); self.password.setPlaceholderText("Mot de passe")
        self.password.setEchoMode(QLineEdit.Password)

        # bouton afficher/masquer mot de passe
        self.show_pass = QCheckBox("Afficher")
        self.show_pass.stateChanged.connect(self.toggle_password)

        pass_layout = QHBoxLayout()
        pass_layout.addWidget(self.password)
        pass_layout.addWidget(self.show_pass)

        form_layout.addRow("Email:", self.email)
        form_layout.addRow("Mot de passe:", pass_layout)

        # force du mot de passe
        self.password_strength = QLabel("")
        self.password.textChanged.connect(self.evaluate_password)
        form_layout.addRow(self.password_strength)

        layout.addLayout(form_layout)

        btn_layout = QHBoxLayout()
        login_btn = QPushButton("Se connecter")
        login_btn.setStyleSheet(self.button_style())
        login_btn.clicked.connect(self.login_user)
        btn_layout.addWidget(login_btn)

        register_btn = QPushButton("Créer un compte")
        register_btn.setStyleSheet(self.button_style())
        register_btn.clicked.connect(self.open_registration)
        btn_layout.addWidget(register_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def button_style(self):
        return """
        QPushButton {
            background-color: #FFF176;
            color: #3E2723;
            font-size: 14px;
            font-weight: bold;
            border-radius: 10px;
            padding: 8px 16px;
        }
        QPushButton:hover {
            background-color: #FBC02D;
        }
        """

    def toggle_password(self, state):
        if state == Qt.Checked:
            self.password.setEchoMode(QLineEdit.Normal)
        else:
            self.password.setEchoMode(QLineEdit.Password)

    def evaluate_password(self):
        pwd = self.password.text().strip()
        if not pwd:
            self.password_strength.setText("")
            return
        test = vectorizer.transform([pwd])
        prediction = model.predict(test)[0]
        if prediction == "1":
            self.password_strength.setStyleSheet("color: red;")
            self.password_strength.setText("⚠️ Mot de passe faible")
        elif prediction == "2":
            self.password_strength.setStyleSheet("color: orange;")
            self.password_strength.setText("⚠️ Mot de passe moyen")
        else:
            self.password_strength.setStyleSheet("color: green;")
            self.password_strength.setText(" Mot de passe fort")

    def login_user(self):
        email = self.email.text().strip()
        password = self.password.text().strip()
        if not email or not password:
            QMessageBox.warning(self, "Erreur", "⚠️ Tous les champs sont obligatoires.")
            return

        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
            user = c.fetchone()

        if user:
            self.main_window = MainWindow(user_email=email, user_password=password)
            self.main_window.show()
            self.close()
        else:
            QMessageBox.warning(self, "Erreur", "⚠️ Email ou mot de passe incorrect.")

    def open_registration(self):
        dialog = RegistrationDialog()
        dialog.exec_()

# ----- Fenêtre d'inscription -----
class RegistrationDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Créer un compte")
        self.setStyleSheet("background-color: #F5F5F5;")
        layout = QVBoxLayout()

        form_layout = QFormLayout()
        self.fullname = QLineEdit(); self.fullname.setPlaceholderText("Nom complet")
        self.email = QLineEdit(); self.email.setPlaceholderText("Email")
        self.password = QLineEdit(); self.password.setPlaceholderText("Mot de passe")
        self.password.setEchoMode(QLineEdit.Password)

        self.show_pass = QCheckBox("Afficher")
        self.show_pass.stateChanged.connect(self.toggle_password)

        pass_layout = QHBoxLayout()
        pass_layout.addWidget(self.password)
        pass_layout.addWidget(self.show_pass)

        form_layout.addRow("Nom complet:", self.fullname)
        form_layout.addRow("Email:", self.email)
        form_layout.addRow("Mot de passe:", pass_layout)

        self.password_strength = QLabel("")
        self.password.textChanged.connect(self.evaluate_password)
        form_layout.addRow(self.password_strength)

        layout.addLayout(form_layout)

        register_btn = QPushButton("S’inscrire")
        register_btn.setStyleSheet(self.button_style())
        register_btn.clicked.connect(self.register_user)
        layout.addWidget(register_btn)

        self.setLayout(layout)

    def button_style(self):
        return """
        QPushButton {
            background-color: #FFF176;
            color: #3E2723;
            font-size: 14px;
            font-weight: bold;
            border-radius: 10px;
            padding: 8px 16px;
        }
        QPushButton:hover {
            background-color: #FBC02D;
        }
        """

    def toggle_password(self, state):
        if state == Qt.Checked:
            self.password.setEchoMode(QLineEdit.Normal)
        else:
            self.password.setEchoMode(QLineEdit.Password)

    def evaluate_password(self):
        pwd = self.password.text().strip()
        if not pwd:
            self.password_strength.setText("")
            return
        test = vectorizer.transform([pwd])
        prediction = model.predict(test)[0]
        if prediction == "1":
            self.password_strength.setStyleSheet("color: red;")
            self.password_strength.setText("⚠️ Mot de passe faible")
        elif prediction == "2":
            self.password_strength.setStyleSheet("color: orange;")
            self.password_strength.setText("⚠️ Mot de passe moyen")
        else:
            self.password_strength.setStyleSheet("color: green;")
            self.password_strength.setText("Mot de passe fort")

    def register_user(self):
        fullname = self.fullname.text().strip()
        email = self.email.text().strip()
        password = self.password.text().strip()
        if not fullname or not email or not password:
            QMessageBox.warning(self, "Erreur", "⚠️ Tous les champs sont obligatoires.")
            return

        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM users WHERE email=?", (email,))
            existing = c.fetchone()
            if existing:
                QMessageBox.warning(self, "Erreur", "⚠️ Cet email existe déjà.")
                return
            c.execute("INSERT INTO users (fullname, email, password) VALUES (?, ?, ?)", (fullname, email, password))
            conn.commit()

        QMessageBox.information(self, "Succès", "Compte créé avec succès !")
        self.accept()

# ----- Fenêtres secondaires -----
class ClientWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fenêtre - Informations Client")
        self.setStyleSheet("background-color: #FAFAFA;")
        layout = QVBoxLayout()

        # ----- Création du tableau locations -----
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS locations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fullname TEXT,
                    phone TEXT,
                    cin TEXT,
                    email TEXT,
                    nom_equipement TEXT,
                    quantite_louee INTEGER,
                    date_location TEXT,
                    date_retour TEXT,
                    prix_jour REAL,
                    total REAL
                )
            """)
            conn.commit()

        # ----- UI -----
        title = QLabel("Entrer l'infos du client")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #3E2723;")
        layout.addWidget(title)

        form_layout = QFormLayout()
        self.fullname = QLineEdit(); self.fullname.setPlaceholderText("Nom complet")
        self.phone = QLineEdit(); self.phone.setPlaceholderText("Téléphone")
        self.cin = QLineEdit(); self.cin.setPlaceholderText("CIN")
        self.email = QLineEdit(); self.email.setPlaceholderText("Email")
        self.nom_equipement = QLineEdit(); self.nom_equipement.setPlaceholderText("Nom de l'équipement")
        self.quantite_louee = QLineEdit(); self.quantite_louee.setPlaceholderText("Quantité louée")

        form_layout.addRow("Nom complet:", self.fullname)
        form_layout.addRow("Téléphone:", self.phone)
        form_layout.addRow("CIN:", self.cin)
        form_layout.addRow("Email:", self.email)
        form_layout.addRow("Équipement:", self.nom_equipement)
        form_layout.addRow("Quantité louée:", self.quantite_louee)

        self.date_location = QDateEdit(calendarPopup=True)
        self.date_location.setDate(QDate.currentDate())
        self.date_retour = QDateEdit(calendarPopup=True)
        self.date_retour.setDate(QDate.currentDate().addDays(1))

        form_layout.addRow("Date de location:", self.date_location)
        form_layout.addRow("Date de retour:", self.date_retour)

        self.prix_jour = QLineEdit(); self.prix_jour.setPlaceholderText("Prix par jour")
        form_layout.addRow("Prix par jour:", self.prix_jour)

        self.total_label = QLabel("Total: 0 MAD")
        self.total_label.setStyleSheet("font-size: 14px; font-weight: bold; color: green;")
        form_layout.addRow(self.total_label)

        self.delay_prediction = QLabel("Probabilité de retard: -")
        self.delay_prediction.setStyleSheet("font-size: 14px; font-weight: bold; color: blue;")
        form_layout.addRow(self.delay_prediction)

        layout.addLayout(form_layout)

        save_btn = QPushButton("Enregistrer")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFF9C4;
                font-weight: bold;
                border-radius: 8px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #FFEB3B;
            }
        """)
        save_btn.clicked.connect(self.save_data)
        layout.addWidget(save_btn)

        self.setLayout(layout)

    def save_data(self):
        fullname = self.fullname.text().strip()
        phone = self.phone.text().strip()
        cin = self.cin.text().strip()
        email = self.email.text().strip()
        nom_equipement = self.nom_equipement.text().strip()
        quantite_louee = self.quantite_louee.text().strip()
        prix = self.prix_jour.text().strip()

        if not fullname or not phone or not cin or not email or not nom_equipement or not quantite_louee or not prix:
            QMessageBox.warning(self, "Erreur", "⚠️ Tous les champs sont obligatoires.")
            return

        quantite_louee = int(quantite_louee)
        prix = float(prix)

        # Vérification du stock
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("SELECT quantite FROM equipements WHERE nom_equipement=?", (nom_equipement,))
            stock = c.fetchone()
            if not stock:
                QMessageBox.warning(self, "Erreur", f"⚠️ L'équipement '{nom_equipement}' n'existe pas dans le stock.")
                return
            if quantite_louee > stock[0]:
                QMessageBox.warning(self, "Erreur", f"⚠️ Quantité demandée ({quantite_louee}) dépasse le stock disponible ({stock[0]}).")
                return

        jours = self.date_location.date().daysTo(self.date_retour.date())
        if jours <= 0:
            QMessageBox.warning(self, "Erreur", "⚠️ La date de retour doit être après la date de location.")
            return

        total = prix * jours * quantite_louee
        self.total_label.setText(f"Total: {total} MAD")

        #  Prédiction retard
        if jours > 14:
            self.delay_prediction.setStyleSheet("color: red; font-weight: bold;")
            self.delay_prediction.setText("⚠️ Probabilité de retard: Élevée")
        elif jours > 7:
            self.delay_prediction.setStyleSheet("color: orange; font-weight: bold;")
            self.delay_prediction.setText("⚠️ Probabilité de retard: Moyenne")
        else:
            self.delay_prediction.setStyleSheet("color: green; font-weight: bold;")
            self.delay_prediction.setText("Probabilité de retard: Faible")

        #  Enregistrement du contrat + mise à jour du stock
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("""INSERT INTO locations 
                         (fullname, phone, cin, email, nom_equipement, quantite_louee, date_location, date_retour, prix_jour, total) 
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                      (fullname, phone, cin, email, nom_equipement, quantite_louee,
                       self.date_location.date().toString("yyyy-MM-dd"),
                       self.date_retour.date().toString("yyyy-MM-dd"),
                       prix, total))
            #  Mise à jour du stock
            c.execute("UPDATE equipements SET quantite = quantite - ? WHERE nom_equipement=?", (quantite_louee, nom_equipement))
            conn.commit()

        #  IA Suggestion si stock faible
        new_stock = stock[0] - quantite_louee
        if new_stock <= 0:
            QMessageBox.information(self, "IA Suggestion", f"⚠️ L'équipement '{nom_equipement}' est épuisé. Pensez à le réapprovisionner.")
        elif new_stock < 5:
            QMessageBox.information(self, "IA Suggestion", f"⚠️ Stock faible pour '{nom_equipement}' ({new_stock} restants). Pensez à réapprovisionner.")

        QMessageBox.information(self, "Succès", "Location enregistrée avec succès !")
# ----- Fenêtre Recherche -----
class SearchWindow(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Entrez le nom du client ou de l'équipement...")
        layout.addWidget(self.search_bar)

        search_btn = QPushButton("Recherche")
        search_btn.clicked.connect(self.search_data)
        layout.addWidget(search_btn)

        # Table pour afficher les résultats
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(10)
        self.result_table.setHorizontalHeaderLabels([
            "Nom", "Téléphone", "CIN", "Email",
            "Équipement", "Quantité louée", "Date location", "Date retour",
            "Prix/jour", "Total"
        ])

        header = self.result_table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.result_table, stretch=1)

        # Label pour notification
        self.ai_suggestion = QLabel("Suggestion : -")
        self.ai_suggestion.setStyleSheet("font-size: 14px; font-weight: bold; color: blue;")
        layout.addWidget(self.ai_suggestion)

        self.setLayout(layout)

    def search_data(self):
        query = self.search_bar.text().strip()
        if not query:
            QMessageBox.warning(self, "Erreur", "⚠️ Champ obligatoire.")
            return

        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("""SELECT fullname, phone, cin, email, nom_equipement, quantite_louee,
                                date_location, date_retour, prix_jour, total
                         FROM locations
                         WHERE fullname LIKE ? OR nom_equipement LIKE ?""",
                      (f"%{query}%", f"%{query}%"))
            results = c.fetchall()

        if results:
            self.result_table.setRowCount(len(results))
            clients = []
            equipements = []

            for row_idx, r in enumerate(results):
                for col_idx, value in enumerate(r):
                    self.result_table.setItem(row_idx, col_idx, QTableWidgetItem(str(value)))
                clients.append(r[0])
                equipements.append(r[4])

            # 🔹 Notification IA
            if query.lower() in [c.lower() for c in clients]:
                self.ai_suggestion.setText(
                    f" Le client '{query}' a des contrats. Il pourrait avoir besoin de ces équipements encore une fois."
                )
            elif query.lower() in [e.lower() for e in equipements]:
                count = sum(1 for e in equipements if e.lower() == query.lower())
                if count > 1:
                    self.ai_suggestion.setText(
                        f" L'équipement '{query}' est très demandé ({count} fois)."
                    )
                else:
                    self.ai_suggestion.setText(
                        f" L'équipement '{query}' est demandé par un client."
                    )
            else:
                self.ai_suggestion.setText("Suggestion : Résultats trouvés, mais vérifiez le nom exact.")
        else:
            self.result_table.setRowCount(0)
            self.ai_suggestion.setText(f"⚠️ Aucun contrat trouvé pour '{query}'.")

# ----- Fenêtre Retard -----

class RetardWindow(QWidget):
    def __init__(self, user_email=None, user_password=None):
        super().__init__()
        self.setWindowTitle("Gestion des retards")

        self.user_email = user_email
        self.user_password = user_password

        layout = QVBoxLayout(self)

        # ----- Table -----
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Nom client", "Email client", "Date retour", "Jours de retard", "Action"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # ----- Bouton Actualiser -----
        refresh_btn = QPushButton("Actualiser")
        refresh_btn.clicked.connect(self.load_data)
        layout.addWidget(refresh_btn)

        self.load_data()

    def load_data(self):
        today = datetime.today().date()
        with sqlite3.connect("gestionapp.db") as conn:
            c = conn.cursor()
            c.execute("SELECT fullname, email, date_retour FROM locations")
            results = c.fetchall()

        retard_clients = []
        for nom, email, date_retour in results:
            try:
                retour = datetime.strptime(date_retour, "%Y-%m-%d").date()
                jours_retard = (today - retour).days
                if jours_retard > 0:  # غير اللي متأخرين
                    retard_clients.append((nom, email, date_retour, jours_retard))
            except Exception as e:
                print("Erreur parsing date:", date_retour, e)

        self.table.setRowCount(len(retard_clients))
        for row_idx, (nom, email, date_retour, jours_retard) in enumerate(retard_clients):
            self.table.setItem(row_idx, 0, QTableWidgetItem(nom))
            self.table.setItem(row_idx, 1, QTableWidgetItem(email))
            self.table.setItem(row_idx, 2, QTableWidgetItem(date_retour))
            self.table.setItem(row_idx, 3, QTableWidgetItem(str(jours_retard)))

            btn = QPushButton("Envoyer rappel")
            btn.clicked.connect(lambda _, e=email, n=nom, d=date_retour, j=jours_retard:
                                self.envoyer_email(e, n, d, j))
            self.table.setCellWidget(row_idx, 4, btn)

        if not retard_clients:
            QMessageBox.information(self, "Info", " Aucun client en retard actuellement.")

    def generer_message(self, nom_client, date_retour, nb_retards):
        if nb_retards == 1:
            return (f"Bonjour {nom_client},\n\n"
                    f"Ceci est un rappel amical que vous devez retourner l'équipement avant le {date_retour}.\n"
                    f"Nous comprenons que cela peut arriver exceptionnellement.\n\nMerci.")
        elif nb_retards < 3:
            return (f"Bonjour {nom_client},\n\n"
                    f"Nous avons remarqué quelques retards. Merci de retourner l'équipement avant le {date_retour} "
                    f"pour éviter des pénalités.\n\nCordialement.")
        else:
            return (f"Bonjour {nom_client},\n\n"
                    f"Vos retards répétés causent des problèmes. Veuillez retourner l'équipement avant le {date_retour}, "
                    f"sinon des mesures supplémentaires seront prises.\n\nMerci.")

    def envoyer_email(self, email_client, nom_client, date_retour, nb_retards):
        if not self.user_email or not self.user_password:
            QMessageBox.warning(self, "Erreur", "⚠️ Email ou mot de passe non défini")
            return  

        body = self.generer_message(nom_client, date_retour, nb_retards)

        msg = MIMEText(body)
        msg['Subject'] = "Rappel de retour d'équipement"
        msg['From'] = self.user_email
        msg['To'] = email_client

        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(self.user_email, self.user_password)  
                server.send_message(msg)

            QMessageBox.information(self, "Succès", f"Rappel envoyé à {email_client}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Échec d'envoi: {e}")
            
# ----- Fenêtre Équipements -----
class EquipementsWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gestion des équipements")
        layout = QVBoxLayout()

        # ----- Création du tableau dans SQLite -----
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS equipements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nom_equipement TEXT NOT NULL,
                    quantite INTEGER NOT NULL
                )
            """)
            conn.commit()

        # ----- Formulaire -----
        form_layout = QFormLayout()
        self.nom_equipement = QLineEdit(); self.nom_equipement.setPlaceholderText("Nom de l'équipement")
        self.quantite = QLineEdit(); self.quantite.setPlaceholderText("Quantité disponible")

        form_layout.addRow("Équipement:", self.nom_equipement)
        form_layout.addRow("Quantité:", self.quantite)

        layout.addLayout(form_layout)

        # ----- Boutons -----
        save_btn = QPushButton("Enregistrer")
        save_btn.clicked.connect(self.add_equipement)
        layout.addWidget(save_btn)

        show_btn = QPushButton("Afficher tous les équipements")
        show_btn.clicked.connect(self.load_data)
        layout.addWidget(show_btn)

        update_btn = QPushButton("Enregistrer les modifications")
        update_btn.clicked.connect(self.save_changes)
        layout.addWidget(update_btn)

        delete_btn = QPushButton("Supprimer équipement sélectionné")
        delete_btn.clicked.connect(self.delete_equipement)
        layout.addWidget(delete_btn)

        # ----- Table -----
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Équipement", "Quantité"])
        header = self.table.horizontalHeader()
        header.setStretchLastSection(True)
        header.setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table, stretch=1)

        # ----- Label -----
        self.ai_suggestion = QLabel("Suggestion  : -")
        self.ai_suggestion.setStyleSheet("font-size: 14px; font-weight: bold; color: blue;")
        layout.addWidget(self.ai_suggestion)

        self.setLayout(layout)

    def add_equipement(self):
        nom = self.nom_equipement.text().strip()
        qte = self.quantite.text().strip()

        if not nom or not qte:
            QMessageBox.warning(self, "Erreur", "⚠️ Tous les champs sont obligatoires.")
            return

        try:
            qte = int(qte)
        except ValueError:
            QMessageBox.warning(self, "Erreur", "⚠️ Quantité doit être numérique.")
            return

        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO equipements (nom_equipement, quantite) VALUES (?, ?)", (nom, qte))
            conn.commit()

        QMessageBox.information(self, "Succès", "Équipement ajouté avec succès !")
        self.load_data()

    def load_data(self):
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("SELECT nom_equipement, quantite FROM equipements")
            rows = c.fetchall()

        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))

        #  IA Suggestion
        low_stock = [r[0] for r in rows if r[1] < 5]
        if low_stock:
            self.ai_suggestion.setText(f"⚠️ Stock faible pour: {', '.join(low_stock)}")
        else:
            self.ai_suggestion.setText("Stock suffisant pour tous les équipements.")

    def save_changes(self):
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            for i in range(self.table.rowCount()):
                nom = self.table.item(i, 0).text()
                qte = self.table.item(i, 1).text()
                try:
                    qte = int(qte)
                except ValueError:
                    continue
                c.execute("UPDATE equipements SET quantite=? WHERE nom_equipement=?", (qte, nom))
            conn.commit()

        QMessageBox.information(self, "Succès", "Modifications enregistrées avec succès !")
        self.load_data()

    def delete_equipement(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Erreur", "⚠️ Sélectionnez un équipement à supprimer.")
            return

        nom = self.table.item(row, 0).text()
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()
            c.execute("DELETE FROM equipements WHERE nom_equipement=?", (nom,))
            conn.commit()

        QMessageBox.information(self, "Succès", f"Équipement '{nom}' supprimé.")
        self.load_data()


# ----- Fenêtre Statistiques -----

class StatistiquesWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Statistiques")
        self.setStyleSheet("background-color: #FAFAFA;")
        layout = QVBoxLayout()

        title = QLabel("Tableau de bord - Statistiques")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #3E2723;")
        layout.addWidget(title)

        # ----- Top Clients -----
        self.clients_table = QTableWidget()
        self.clients_table.setColumnCount(3)
        self.clients_table.setHorizontalHeaderLabels(["Client", "Nombre de contrats", "Revenu total"])
        self.clients_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(QLabel("Top Clients"))
        layout.addWidget(self.clients_table)

        # ----- Top Équipements -----
        self.equipements_table = QTableWidget()
        self.equipements_table.setColumnCount(2)
        self.equipements_table.setHorizontalHeaderLabels(["Équipement", "Nombre de locations"])
        self.equipements_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(QLabel("Top Équipements"))
        layout.addWidget(self.equipements_table)

        # ----- Revenus du mois -----
        self.revenu_label = QLabel("Revenu du mois: 0 MAD")
        self.revenu_label.setStyleSheet("font-size: 16px; font-weight: bold; color: green;")
        layout.addWidget(self.revenu_label)

        # ----- Boutons -----
        export_btn = QPushButton("Exporter en PDF")
        export_btn.clicked.connect(self.export_pdf)
        layout.addWidget(export_btn)

        refresh_btn = QPushButton("Actualiser")
        refresh_btn.clicked.connect(self.load_data)
        layout.addWidget(refresh_btn)

        self.setLayout(layout)
        self.load_data()

    def load_data(self):
        with sqlite3.connect("gestionapp.db", timeout=10) as conn:
            c = conn.cursor()

            # Top Clients
            c.execute("""SELECT fullname, COUNT(*), SUM(total)
                         FROM locations
                         GROUP BY fullname
                         ORDER BY COUNT(*) DESC
                         LIMIT 5""")
            clients = c.fetchall()
            self.clients_table.setRowCount(len(clients))
            for i, row in enumerate(clients):
                for j, value in enumerate(row):
                    self.clients_table.setItem(i, j, QTableWidgetItem(str(value)))

            # Top Équipements
            c.execute("""SELECT nom_equipement, COUNT(*)
                         FROM locations
                         GROUP BY nom_equipement
                         ORDER BY COUNT(*) DESC
                         LIMIT 5""")
            equipements = c.fetchall()
            self.equipements_table.setRowCount(len(equipements))
            for i, row in enumerate(equipements):
                for j, value in enumerate(row):
                    self.equipements_table.setItem(i, j, QTableWidgetItem(str(value)))

            # Revenu du mois en cours
            mois_actuel = QDate.currentDate().toString("yyyy-MM")
            c.execute("""SELECT SUM(CASE WHEN total > 0 THEN total ELSE 0 END)
                         FROM locations
                         WHERE strftime('%Y-%m', date_location) = ?""", (mois_actuel,))
            revenu = c.fetchone()[0]
            if revenu is None:
                revenu = 0
            self.revenu_label.setText(f"Revenu du mois: {revenu} MAD")

    def export_pdf(self):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.cell(200, 10, "Rapport Statistiques", ln=True, align="C")

        pdf.set_font("Arial", "B", 12)
        pdf.cell(200, 10, "Top Clients", ln=True)
        pdf.set_font("Arial", "", 10)
        for i in range(self.clients_table.rowCount()):
            client = self.clients_table.item(i, 0).text()
            contrats = self.clients_table.item(i, 1).text()
            revenu = self.clients_table.item(i, 2).text()
            pdf.cell(200, 8, f"{client} - Contrats: {contrats} - Revenu: {revenu} MAD", ln=True)

        pdf.set_font("Arial", "B", 12)
        pdf.cell(200, 10, "Top Équipements", ln=True)
        pdf.set_font("Arial", "", 10)
        for i in range(self.equipements_table.rowCount()):
            equip = self.equipements_table.item(i, 0).text()
            count = self.equipements_table.item(i, 1).text()
            pdf.cell(200, 8, f"{equip} - Locations: {count}", ln=True)

        pdf.set_font("Arial", "B", 12)
        pdf.cell(200, 10, self.revenu_label.text(), ln=True)

        pdf.output("rapport_statistiques.pdf")
        QMessageBox.information(self, "Succès", "Rapport exporté en PDF: rapport_statistiques.pdf")
        
# ----- Fenêtre principale -----
class MainWindow(QWidget):
    def __init__(self, user_email=None, user_password=None):
        super().__init__()
        self.setWindowTitle("Gestion des clients, équipements, recherche , retard , statistique")
        self.resize(1200, 700)

        layout = QVBoxLayout()

        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)

        # Style général
        self.tabs.setStyleSheet("""
            QTabBar::tab {
                height: 50px;
                font-weight: bold;
                background: #D7CCC8;
                border-radius: 8px;
                margin: 2px;
            }
            QTabBar::tab:selected {
                background: #BCAAA4;
            }
            QTabWidget::pane {
                border: 0;
            }
        """)

        self.tabs.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.tabs.tabBar().setExpanding(True)

        # Ajout des onglets
        self.tabs.addTab(ClientWindow(), "")
        self.tabs.addTab(SearchWindow(), "")
        self.tabs.addTab(RetardWindow(user_email, user_password), "")
        self.tabs.addTab(EquipementsWindow(), "")
        self.tabs.addTab(StatistiquesWindow(), "")

        #  Personnaliser chaque titre avec QLabel
        tab_bar = self.tabs.tabBar()

        label1 = QLabel("Informations du client")
        font1 = QFont()
        font1.setPointSize(30)
        label1.setFont(font1)
        label1.setStyleSheet("color: red;")
        tab_bar.setTabButton(0, QTabBar.LeftSide, label1)

        label2 = QLabel("Recherche")
        font2 = QFont()
        font2.setPointSize(35)
        label2.setFont(font2)
        label2.setStyleSheet("color: blue;")
        tab_bar.setTabButton(1, QTabBar.LeftSide, label2)

        label3 = QLabel("Retard")
        font3 = QFont()
        font3.setPointSize(35)
        label3.setFont(font3)
        label3.setStyleSheet("color: green;")
        tab_bar.setTabButton(2, QTabBar.LeftSide, label3)

        label4 = QLabel("Équipements")
        font4 = QFont()
        font4.setPointSize(35)
        label4.setFont(font4)
        label4.setStyleSheet("color: purple;")
        tab_bar.setTabButton(3, QTabBar.LeftSide, label4)

        label5 = QLabel("Statistiques")
        font5 = QFont()
        font5.setPointSize(35)
        label5.setFont(font5)
        label5.setStyleSheet("color: orange;")
        tab_bar.setTabButton(4, QTabBar.LeftSide, label5)

        layout.addWidget(self.tabs)
        self.setLayout(layout)
# ----- Exemple de lancement -----
if __name__ == "__main__":
    app = QApplication(sys.argv)
    login = LoginPage()   
    login.show()
    sys.exit(app.exec_())