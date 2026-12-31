import pandas as pd
import numpy as np
from collections import Counter
from scipy.sparse import lil_matrix, csr_matrix
from Corpus import nettoyer_texte
from tqdm.auto import tqdm

class SearchEngine:
    def __init__(self, corpus):
        self.corpus = corpus
        self.documents = list(corpus.id2doc.items())
        self.n_documents = len(self.documents)
        self.vocab = {}
        self.mat_TF = None
        self.mat_TFxIDF = None
        self.idf = None
        self.construire_vocabulaire()
        self.construire_matrice_TF()
        self.completer_vocabulaire()
        self.construire_matrice_TFxIDF()

    #Construction du vocabulaire
    def construire_vocabulaire(self):
        tous_les_mots = set()
        for identifiant, document in self.documents:
            texte = nettoyer_texte(document.texte)
            mots = texte.split()
            tous_les_mots.update(mots)
        mots_tries = sorted(tous_les_mots)
        for identifiant, mot in enumerate(mots_tries):
            self.vocab[mot] = {
                "id": identifiant,
                "occurrences": 0,
                "nb_documents": 0
            }

    #Matrice TF
    def construire_matrice_TF(self):
        n_mots = len(self.vocab)
        matrice = lil_matrix((self.n_documents, n_mots), dtype=float)
        for i, (identifiant, document) in enumerate(tqdm(self.documents, desc="Construction matrice TF")):
            texte = nettoyer_texte(document.texte)
            compteur = Counter(texte.split())
            for mot, frequence in compteur.items():
                if mot in self.vocab:
                    j = self.vocab[mot]["id"]
                    matrice[i, j] = frequence
        self.mat_TF = matrice.tocsr()

    #Completer le vocabulaire
    def completer_vocabulaire(self):
        occurrences = np.asarray(self.mat_TF.sum(axis=0)).ravel()
        nb_documents = self.mat_TF.getnnz(axis=0)
        for mot, informations in self.vocab.items():
            identifiant = informations["id"]
            informations["occurrences"] = int(occurrences[identifiant])
            informations["nb_documents"] = int(nb_documents[identifiant])

    #Matrice TF-IDF
    def construire_matrice_TFxIDF(self):
        if self.n_documents == 0:
            self.idf = np.array([])
            self.mat_TFxIDF = self.mat_TF.copy()
            return
        nb_documents = self.mat_TF.getnnz(axis=0)
        self.idf = np.log(self.n_documents / nb_documents)
        self.mat_TFxIDF = self.mat_TF.multiply(
            self.idf.reshape(1, -1)
        ).tocsr()

    #recherche de documents
    def search(self, mots_cles, nb_documents=10):
        if isinstance(mots_cles, str):
            texte_requete = mots_cles
        else:
            texte_requete = " ".join(mots_cles)
        texte_requete = nettoyer_texte(texte_requete)
        compteur = Counter(texte_requete.split())
        vecteur_requete = lil_matrix((1, len(self.vocab)), dtype=float)
        for mot, frequence in compteur.items():
            if mot in self.vocab:
                identifiant = self.vocab[mot]["id"]
                vecteur_requete[0, identifiant] = frequence * self.idf[identifiant]
        vecteur_requete = vecteur_requete.tocsr()
        colonnes = [
            "id", "titre", "auteur", "date",
            "origine", "score", "url"
        ]
        if vecteur_requete.nnz == 0:
            return pd.DataFrame(columns=colonnes)
        produit = self.mat_TFxIDF.dot(vecteur_requete.T).toarray().ravel()
        normes_documents = np.sqrt(
            np.asarray(
                self.mat_TFxIDF.multiply(self.mat_TFxIDF).sum(axis=1)
            ).ravel()
        )
        norme_requete = np.sqrt(
            float(vecteur_requete.multiply(vecteur_requete).sum())
        )
        denominateur = normes_documents * norme_requete
        scores = np.zeros(self.n_documents)
        np.divide(
            produit,
            denominateur,
            out=scores,
            where=denominateur != 0
        )
        resultats = []
        for i, (identifiant, document) in enumerate(self.documents):
            if scores[i] > 0:
                resultats.append({
                    "id": identifiant,
                    "titre": document.titre,
                    "auteur": document.auteur,
                    "date": document.date,
                    "origine": document.getType(),
                    "score": scores[i],
                    "url": document.url
                })
        df = pd.DataFrame(resultats, columns=colonnes)
        df = df.sort_values(
            by="score",
            ascending=False
        ).head(nb_documents)
        return df.reset_index(drop=True)