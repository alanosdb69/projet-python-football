class Author:

    def __init__(self, name):
        self.name = name
        self.ndoc = 0
        self.production = {}

    def add(self, document, id_document=None):

        #si aucun identifiant n'est fourni, on utilise le nombre actuel de documents
        if id_document is None:
            id_document = self.ndoc

        #Ajout du document dans la production de l'auteur
        self.production[id_document] = document

        #Mise à jour du nombre de documents
        self.ndoc = len(self.production)

    def __str__(self):
        return self.name + " (" + str(self.ndoc) + " documents)"