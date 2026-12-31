class Document:

    def __init__(self, titre, auteur, date, url, texte):
        self.titre = titre
        self.auteur = auteur
        self.date = date
        self.url = url
        self.texte = texte
        self.type = "Document"

    def afficher(self):
        print("Titre :", self.titre)
        print("Auteur :", self.auteur)
        print("Date :", self.date)
        print("URL :", self.url)
        print("Texte :", self.texte)

    def getType(self):
        return self.type

    def __str__(self):
        return self.titre


#CLASSE HACKER NEWS

class HackerNewsDocument(Document):

    def __init__(self, titre, auteur, date, url, texte, nb_commentaires):
        super().__init__(titre, auteur, date, url, texte)

        self.nb_commentaires = nb_commentaires
        self.type = "Hacker News"

    #Accesseur
    def getNbCommentaires(self):
        return self.nb_commentaires

    #Mutateur
    def setNbCommentaires(self, nb_commentaires):
        self.nb_commentaires = nb_commentaires

    def getType(self):
        return "Hacker News"

    def __str__(self):
        return (
            self.titre
            + " (Hacker News - "
            + str(self.nb_commentaires)
            + " commentaires)"
        )


#CLASSE ARXIV

class ArxivDocument(Document):

    def __init__(self, titre, auteurs, date, url, texte):
        auteur_principal = auteurs[0] if auteurs else "Auteur inconnu"

        super().__init__(
            titre,
            auteur_principal,
            date,
            url,
            texte
        )

        self.auteurs = auteurs
        self.type = "Arxiv"

    #Getters
    def getAuteurs(self):
        return self.auteurs

    #Setters
    def setAuteurs(self, auteurs):
        self.auteurs = auteurs

        if auteurs:
            self.auteur = auteurs[0]
        else:
            self.auteur = "Auteur inconnu"

    def getType(self):
        return "Arxiv"

    def __str__(self):
        return (
            self.titre
            + " (Arxiv - "
            + ", ".join(self.auteurs)
            + ")"
        )