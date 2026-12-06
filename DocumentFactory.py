from Document import HackerNewsDocument, ArxivDocument


#FACTORY DE DOCUMENTS

class DocumentFactory:

    @staticmethod
    def create_document(donnees):
        origine = donnees["origine"]
        if origine == "hackernews":
            document = HackerNewsDocument(
                donnees["titre"],
                donnees["auteur"],
                donnees["date"],
                donnees["url"],
                donnees["texte"],
                donnees["nb_commentaires"]
            )
        elif origine == "arxiv":
            document = ArxivDocument(
                donnees["titre"],
                donnees["auteurs"],
                donnees["date"],
                donnees["url"],
                donnees["texte"]
            )
        else:
            raise ValueError("Origine du document inconnue.")
        return document