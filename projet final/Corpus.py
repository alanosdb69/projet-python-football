import pandas as pd
import json
import re
from collections import Counter
from Document import Document, HackerNewsDocument, ArxivDocument
from Author import Author
from nltk.corpus import stopwords

#FONCTIONS DE NETTOYAGE

def supprimer_balises(texte):
    texte = re.sub(r"<[^>]*>", " ", texte)
    return texte


def nettoyer_texte(texte):
    #Suppression des balises HTML
    texte = supprimer_balises(texte)
    #Passage en minuscules
    texte = texte.lower()
    #Remplacement des passages a la ligne et des tabulations
    texte = texte.replace("\n", " ")
    texte = texte.replace("\r", " ")
    texte = texte.replace("\t", " ")
    #Suppression des chiffres
    texte = re.sub(r"\d+", " ", texte)
    #Remplacement de la ponctuation par des espaces
    texte = re.sub(r"[^\w\s]", " ", texte)
    #Suppression des separateurs restants
    texte = texte.replace("_", " ")
    #Suppression des espaces multiples
    texte = re.sub(r"\s+", " ", texte)
    return texte.strip()

#SUPPRESSION DES STOPWORDS

def supprimer_stopwords(texte):
    stopwords_fr = set(stopwords.words("french"))
    stopwords_en = set(stopwords.words("english"))
    stopwords_total = stopwords_fr | stopwords_en

    mots = texte.split()
    mots_filtres = [mot for mot in mots if mot not in stopwords_total]

    return " ".join(mots_filtres)

#CLASSE CORPUS AVEC SINGLETON

class Corpus:
    _instance = None

    def __new__(cls, nom):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, nom):
        if hasattr(self, "initialise"):
            return

        self.nom = nom
        self.authors = {}
        self.id2doc = {}
        self.ndoc = 0
        self.naut = 0

        #variables utilisés pour l'analyse textuelle
        self.texte_global = None
        self.vocabulaire = {}
        self.freq = pd.DataFrame()

        self.initialise = True

    #Ajout d'un auteur
    def add_author(self, author):
        self.authors[author.name] = author
        self.naut = len(self.authors)

    #Ajout d'un document
    def add_document(self, document, id_document=None):

        if id_document is None:
            id_document = self.ndoc

        self.id2doc[id_document] = document
        self.ndoc = len(self.id2doc)

        nom_auteur = document.auteur

        if nom_auteur not in self.authors:
            auteur = Author(nom_auteur)
            self.add_author(auteur)

        self.authors[nom_auteur].add(document, id_document)

        #Le corpus a change, il faut reconstruire le texte global
        self.texte_global = None

    #Construction du texte global
    def construire_texte_global(self):
        if self.texte_global is None:
            textes = []
            for document in self.id2doc.values():
                textes.append(document.texte)
            self.texte_global = "\n\n---DOCUMENT---\n\n".join(textes)
        return self.texte_global

    #RECHERCHE D'UN MOT-CLE

    def search(self, mot_cle):
        #Construction du texte global
        texte = self.construire_texte_global()
        #Separation des textes des documents
        passages = texte.split("\n\n---DOCUMENT---\n\n")
        resultats = []
        #Recherche du mot-cle dans chaque passage
        for passage in passages:
            if re.search(re.escape(mot_cle), passage, re.IGNORECASE):
                resultats.append(passage)
        return resultats

    #CONSTRUCTION D'UN CONCORDANCIER

    def concorde(self, expression, taille_contexte=30):
        #Construction du texte global
        texte = self.construire_texte_global()
        #Separation des textes des documents
        passages = texte.split("\n\n---DOCUMENT---\n\n")
        resultats = []
        #Recherche de chaque occurrence
        for passage in passages:
            for occurrence in re.finditer(
                re.escape(expression),
                passage,
                re.IGNORECASE
            ):
                debut = occurrence.start()
                fin = occurrence.end()
                contexte_gauche = passage[
                    max(0, debut - taille_contexte):debut
                ]
                motif_trouve = passage[debut:fin]
                contexte_droit = passage[
                    fin:fin + taille_contexte
                ]
                resultats.append({
                    "contexte gauche": contexte_gauche,
                    "motif trouve": motif_trouve,
                    "contexte droit": contexte_droit
                })
        return pd.DataFrame(resultats)

    #STATISTIQUES TEXTUELLES

    def stats(self, n=10):

        #Compteurs des occurrences et des documents
        compteur_mots = Counter()
        compteur_documents = Counter()

        #Parcours des documents
        for document in self.id2doc.values():
            #Nettoyage du texte
            texte = nettoyer_texte(document.texte)
            #Separation du texte en mots
            mots = texte.split()
            #Comptage des occurrences
            compteur_mots.update(mots)
            #Comptage des documents contenant chaque mot
            compteur_documents.update(set(mots))

        #Construction du vocabulaire
        self.vocabulaire = dict(compteur_mots)
        #Construction du tableau des frequences
        donnees = []

        for mot, frequence in compteur_mots.items():
            donnees.append({
                "mot": mot,
                "frequence": frequence,
                "frequence_documentaire": compteur_documents[mot]
            })

        self.freq = pd.DataFrame(donnees)

        #Tri des mots du plus fréquent au moins fréquent
        self.freq = self.freq.sort_values(
            by="frequence",
            ascending=False
        ).reset_index(drop=True)

        #Affichage des statistiques
        print("Nombre de mots differents :", len(self.vocabulaire))
        print("Les", n, "mots les plus frequents :")
        print(self.freq.head(n).to_string(index=False))
        return self.freq

    #Affichage des documents
    def show(self, n=10, tri="titre"):
        documents = list(self.id2doc.values())
        if tri == "titre":
            documents.sort(key=lambda doc: doc.titre.lower())
        elif tri == "date":
            documents.sort(key=lambda doc: doc.date)
        else:
            print("Critere de tri inconnu.")
            return

        for document in documents[:n]:
            print(
                document.titre,
                "-",
                document.date,
                "-",
                document.getType()
            )

    #Conversion du corpus en DataFrame
    def to_dataframe(self):
        donnees = []
        for identifiant, document in self.id2doc.items():

            if isinstance(document, HackerNewsDocument):
                nb_commentaires = document.getNbCommentaires()
                auteurs = ""

            elif isinstance(document, ArxivDocument):
                nb_commentaires = 0
                auteurs = json.dumps(
                    document.getAuteurs(),
                    ensure_ascii=False
                )

            else:
                nb_commentaires = 0
                auteurs = ""

            donnees.append({
                "id": identifiant,
                "titre": document.titre,
                "auteur": document.auteur,
                "date": document.date,
                "url": document.url,
                "texte": document.texte,
                "origine": document.getType(),
                "nb_commentaires": nb_commentaires,
                "auteurs": auteurs
            })

        return pd.DataFrame(donnees)

    #Sauvegarde du corpus
    def save(self, nom_fichier):

        df = self.to_dataframe()
        df.to_csv(nom_fichier, sep="\t", index=False)

        print("Corpus enregistre dans", nom_fichier)

    #Chargement du corpus
    def load(self, nom_fichier):

        df = pd.read_csv(
            nom_fichier,
            sep="\t",
            keep_default_na=False
        )

        self.authors = {}
        self.id2doc = {}
        self.ndoc = 0
        self.naut = 0

        #Reinitialisation des variables textuelles
        self.texte_global = None
        self.vocabulaire = {}
        self.freq = pd.DataFrame()

        for _, ligne in df.iterrows():

            origine = ligne.get("origine", "")

            if origine == "Hacker News" or origine == "hackernews":

                document = HackerNewsDocument(
                    ligne["titre"],
                    ligne["auteur"],
                    ligne["date"],
                    ligne["url"],
                    ligne["texte"],
                    int(ligne.get("nb_commentaires", 0) or 0)
                )

            elif origine == "Arxiv" or origine == "arxiv":

                auteurs = ligne.get("auteurs", "")

                if auteurs:
                    auteurs = json.loads(auteurs)
                else:
                    auteurs = [ligne["auteur"]]

                document = ArxivDocument(
                    ligne["titre"],
                    auteurs,
                    ligne["date"],
                    ligne["url"],
                    ligne["texte"]
                )

            else:

                document = Document(
                    ligne["titre"],
                    ligne["auteur"],
                    ligne["date"],
                    ligne["url"],
                    ligne["texte"]
                )

            self.add_document(document, int(ligne["id"]))

        print("Corpus charge depuis", nom_fichier)

    def __repr__(self):

        return (
            "Corpus : " + self.nom
            + "\nNombre de documents : " + str(self.ndoc)
            + "\nNombre d'auteurs : " + str(self.naut)
        )