import urllib.request
import urllib.parse
import json
import html
import xmltodict
import pandas as pd
import os
import ssl
import certifi

from Document import Document, HackerNewsDocument, ArxivDocument
from Author import Author
from Corpus import Corpus, supprimer_balises, nettoyer_texte
from DocumentFactory import DocumentFactory
from SearchEngine import SearchEngine

#PARAMETRES DU PROGRAMME

theme = "football"
nom_fichier = "corpus_complet.csv"


#CHARGEMENT OU RECUPERATION DES DONNEES

if os.path.exists(nom_fichier):

    print("Chargement du corpus existant")

    df = pd.read_csv(
        nom_fichier,
        sep="\t",
        keep_default_na=False
    )

    #Compatibilité avec les anciens fichiers du TD4
    if "nb_commentaires" not in df.columns:
        df["nb_commentaires"] = 0

    if "auteurs" not in df.columns:
        df["auteurs"] = ""

else:

    print("Récupération des données depuis les API")

    #Listes qui contient les informations des documents
    docs = []
    origines = []
    documents = []


    #HACKER NEWS

    print("Récupération des données Hacker News")

    parametres = {
        "query": theme,
        "tags": "story",
        "hitsPerPage": 50
    }

    url = "https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(parametres)

    reponse = urllib.request.urlopen(url)
    donnees = json.load(reponse)

    print("Nombre total de résultats :", donnees["nbHits"])
    print("Nombre de résultats reçus :", len(donnees["hits"]))

    for hit in donnees["hits"]:

        #Récupération du titre et du texte
        titre = hit.get("title") or ""
        texte = hit.get("story_text") or titre

        #Nettoyage du texte
        texte = html.unescape(texte)
        texte = texte.replace("<p>", " ").strip()

        #Récupération des métadonnées
        auteur = hit.get("author") or "Auteur inconnu"
        date = hit.get("created_at") or ""

        url_doc = (
            hit.get("url")
            or hit.get("story_url")
            or ""
        )

        #Récupération du nombre de commentaires
        nb_commentaires = hit.get("num_comments") or 0

        #Conservation des données du TD3
        docs.append(texte)
        origines.append("hackernews")

        #Conservation des données complètes
        documents.append({
            "titre": titre,
            "auteur": auteur,
            "date": date[:10],
            "url": url_doc,
            "texte": texte,
            "origine": "hackernews",
            "nb_commentaires": nb_commentaires,
            "auteurs": []
        })

    print("Documents Hacker News récupérés :", len(docs))


    #ARXIV

    print("Récupération des données Arxiv")

    parametres_arxiv = {
        "search_query": "all:" + theme,
        "start": 0,
        "max_results": 50
    }

    url_arxiv = (
        "https://export.arxiv.org/api/query?"
        + urllib.parse.urlencode(parametres_arxiv)
    )

    #Préparation de la connexion HTTPS
    contexte = ssl.create_default_context(
        cafile=certifi.where()
    )

    reponse_arxiv = urllib.request.urlopen(
        url_arxiv,
        context=contexte
    )

    donnees_arxiv = xmltodict.parse(
        reponse_arxiv.read()
    )

    #Récupération des articles
    entrees = donnees_arxiv["feed"].get("entry", [])

    #si un seul article est retourné, on le transforme en liste
    if isinstance(entrees, dict):
        entrees = [entrees]

    print("Nombre d'articles Arxiv récupérés :", len(entrees))

    for entree in entrees:

        #Récupération du titre et du résumé
        titre = (entree.get("title") or "").replace("\n", " ").strip()
        texte = (entree.get("summary") or "").replace("\n", " ").strip()

        #Récupération des auteurs
        auteurs_api = entree.get("author", [])

        #Si un seul auteur est présent, on le transforme en liste
        if isinstance(auteurs_api, dict):
            auteurs_api = [auteurs_api]

        #On récupère tous les noms des auteurs
        auteurs = []

        for auteur_api in auteurs_api:
            auteurs.append(
                auteur_api.get("name", "Auteur inconnu")
            )

        #On récupère le premier auteur pour les statistiques du TD4
        if auteurs:
            auteur = auteurs[0]
        else:
            auteur = "Auteur inconnu"

        #Récupération de la date et de l'URL
        date = entree.get("published", "")
        url_doc = entree.get("id", "")

        #Conservation des données du TD3
        docs.append(texte)
        origines.append("arxiv")

        #Conservation des données complètes
        documents.append({
            "titre": titre,
            "auteur": auteur,
            "date": date[:10],
            "url": url_doc,
            "texte": texte,
            "origine": "arxiv",
            "nb_commentaires": 0,
            "auteurs": auteurs
        })

    print("Documents Arxiv récupérés :", len(entrees))


    #CREATION DU DATAFRAME

    df = pd.DataFrame({
        "id": range(len(documents)),
        "titre": [doc["titre"] for doc in documents],
        "auteur": [doc["auteur"] for doc in documents],
        "date": [doc["date"] for doc in documents],
        "url": [doc["url"] for doc in documents],
        "texte": [doc["texte"] for doc in documents],
        "origine": [doc["origine"] for doc in documents],
        "nb_commentaires": [doc["nb_commentaires"] for doc in documents],
        "auteurs": [json.dumps(doc["auteurs"], ensure_ascii=False) for doc in documents]
    })

    print("Nombre total de documents :", len(df))

    print("Répartition des documents :")
    print(df["origine"].value_counts())


#AFFICHAGE ET STATISTIQUES DU TD3

print("Aperçu du corpus :")
print(df.head())

print("Nombre total de documents :", len(df))

#Comptage des mots et des phrases
print("Statistiques des documents :")

for index, ligne in df.iterrows():

    texte = ligne["texte"]
    nombre_mots = len(texte.split())

    nombre_phrases = len([
        phrase for phrase in texte.split(".")
        if phrase.strip()
    ])

    print(
        "Document", ligne["id"],
        "| Origine :", ligne["origine"],
        "| Mots :", nombre_mots,
        "| Phrases :", nombre_phrases
    )


#NETTOYAGE DU CORPUS

nombre_avant = len(df)

#On conserve les documents d'au moins 20 caractères
df = df[df["texte"].str.len() >= 20].copy()

nombre_apres = len(df)

print("Nettoyage du corpus :")
print("Documents avant :", nombre_avant)
print("Documents après :", nombre_apres)
print("Documents supprimés :", nombre_avant - nombre_apres)


#Concaténation des textes
chaine = " ".join(df["texte"].astype(str))
print("Longueur de la chaîne :", len(chaine))
print("Début de la chaîne :")
print(chaine[:500])


#CREATION DU CORPUS ET DES OBJETS DOCUMENT

corpus = Corpus("Football")

for index, ligne in df.iterrows():

    #Préparation des informations pour la Factory
    origine = ligne["origine"]

    #On uniformise le nom des sources
    if origine in ["Hacker News", "hackernews"]:
        origine = "hackernews"

    elif origine in ["Arxiv", "arxiv"]:
        origine = "arxiv"

    #Récupération de la liste des auteurs Arxiv
    auteurs = ligne["auteurs"]

    if auteurs:
        auteurs = json.loads(auteurs)
    else:
        auteurs = [ligne["auteur"]]

    #Création du dictionnaire transmis à la Factory
    donnees_document = {
        "titre": ligne["titre"],
        "auteur": ligne["auteur"],
        "date": ligne["date"],
        "url": ligne["url"],
        "texte": ligne["texte"],
        "origine": origine,
        "nb_commentaires": int(ligne["nb_commentaires"] or 0),
        "auteurs": auteurs
    }

    #Création automatique du document avec la Factory
    document = DocumentFactory.create_document(donnees_document)

    #Ajout du document au corpus
    corpus.add_document(
        document,
        int(ligne["id"])
    )


#AFFICHAGE DU CORPUS

print("Présentation du corpus :")
print(corpus)


#AFFICHAGE DES DOCUMENTS

print("Documents triés par titre :")
corpus.show(10, "titre")
print("Documents triés par date :")
corpus.show(10, "date")


#VERIFICATION DES TYPES DE DOCUMENTS

print("Vérification des types de documents :")
for identifiant, document in list(corpus.id2doc.items())[:5]:
    print(
        "Document", identifiant,
        ":", document.getType(),
        "-", document.titre
    )


#STATS D'UN AUTEUR

print("Auteurs présents dans le corpus :")
for auteur in corpus.authors.values():
    print(auteur)


#Demande du nom de l'auteur
nom_recherche = input("Entrez le nom d'un auteur pour obtenir ses statistiques : ")
#Recherche de l'auteur sans tenir compte des majuscules
auteur_trouve = None

for auteur in corpus.authors.values():

    if auteur.name.lower() == nom_recherche.lower():
        auteur_trouve = auteur
        break


if auteur_trouve is not None:
    print("Statistiques de l'auteur :", auteur_trouve.name)
    #Nombre de documents
    print("Nombre de documents :", auteur_trouve.ndoc)
    #Calcul de la taille moyenne des documents
    taille_totale = 0
    for document in auteur_trouve.production.values():
        taille_totale += len(document.texte)
    if auteur_trouve.ndoc > 0:
        taille_moyenne = taille_totale / auteur_trouve.ndoc
    else:
        taille_moyenne = 0
    print("Taille moyenne des documents :", round(taille_moyenne, 2),"caractères")
else:
    print("Auteur introuvable.")


#Sauvegarde du corpus

nombre_documents_avant = corpus.ndoc
nombre_auteurs_avant = corpus.naut
corpus.save(nom_fichier)


#TEST DU SINGLETON

print("Test du Singleton :")
corpus_test = Corpus("Autre nom")
print("Le corpus est-il le même objet ?", corpus is corpus_test)


#Test du chargement du corpus
print("Test du chargement du corpus :")
corpus_charge = Corpus("Football")
corpus_charge.load(nom_fichier)
print("Corpus chargé :")
print(corpus_charge)


#Vérification du nombre de documents et d'auteurs
print("Vérification :")
print("Documents avant sauvegarde :", nombre_documents_avant)
print("Documents après chargement :", corpus_charge.ndoc)
print("Auteurs avant sauvegarde :", nombre_auteurs_avant)
print("Auteurs après chargement :", corpus_charge.naut)

#Affichage de documents après chargement
print("Documents du corpus chargé :")
corpus_charge.show(5, "titre")


#ANALYSE DU CONTENU TEXTUEL

#Test de la supression des balises HTML
texte_test = 'Hello <a href="https://example.com">world</a>'
print("Test suppression des balises :")
print(supprimer_balises(texte_test))

#Test du nettoyage du texte
texte_test = 'Hello WORLD! <b>Football</b> 2026'
print("Test nettoyage du texte :")
print(nettoyer_texte(texte_test))

#Test recherche
resultats = corpus.search("football")
print("Recherche du mot football :")
print("Nombre de passages trouves :", len(resultats))
for passage in resultats[:3]:
    print(passage[:300])
    print("--------------------")

#Test concordancier
concordancier = corpus.concorde("football", 30)
print("Concordancier :")
print(concordancier.head(10))

#Test des stats textuelles
print("Statistiques textuelles :")
freq = corpus.stats(10)
print("Apercu du tableau des frequences :")
print(freq.head(10))


#IMPLEMENTATION D'UN MOTEUR DE RECHERCHE
#Création du moteur de recheche
moteur = SearchEngine(corpus)

#Affichage de certaines infos
print("Nombre de documents :", moteur.n_documents)
print("Nombre de mots dans le vocabulaire :", len(moteur.vocab))
print("Dimensions de la matrice TF :", moteur.mat_TF.shape)
print("Dimensions de la matrice TF-IDF :", moteur.mat_TFxIDF.shape)

#saisie de la requete
print("\nMOTEUR DE RECHERCHE")
mots_cles = input("Entrez vos mots-cles : ")
nb_documents = int(input("Nombre de documents a afficher : "))

#Exécution de la recherche
resultats = moteur.search(mots_cles, nb_documents)

#Résultats
print("Resultats de la recherche :")
if resultats.empty:
    print("Aucun document trouve.")
else:
    print(resultats.to_string(index=False))
