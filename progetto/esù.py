import tornado.ioloop
import tornado.web
import asyncio
from bson import ObjectId
from pymongo import AsyncMongoClient


''''Sviluppare un'applicazione web asincrona che esponga un'API REST per la gestione di case editrici e relative pubblicazioni, utilizzando il framework Tornado e MongoDB come sistema di persistenza dei dati.

ROUTES

GET tutte le case editrici o ris. filtrati, POST nuova casa editrice	/publishers
GET, PUT, DLETE casa editrice 						/publishers/{publisher_id}
GET tutti i libri o ris. filtrati, POST nuovo libro			/publishers/{publisher_id}/books
GET, PUT, DELETE libro							/publishers/{publisher_id}/books/{book_id}

STRUTTURA DEL DATABASE

db = client["publisher_db"]
publishers_collection = db["publishers"]
books_collection = db["books"]


Collezione "publishers":

			  {
			    _id: ObjectId('69174945d4c8f7953a3abc53'),
			    name: 'Mondadori',
			    founded_year: 1907,
			    country: 'Italia'
			  }

Collezione "books":

			  {
			    _id: ObjectId('69174a71d4c8f7953a3abc5d'),
			    publisher_id: ObjectId('69174945d4c8f7953a3abc53'),
			    title: 'Hunger Games',
			    author: 'Suzanne Collins',
			    genre: 'Fantasy',
			    year: 2008
			  }


NOTE IMPORTANTI:

- MongoDB genera automaticamente il campo _id come ObjectId quando viene creato un documento.
- Un ObjectId non è serializzabile in JSON, per questo convertirlo prima in stringa, quando necessario per le risposte dell'API.


Durante la creazione di un documento "book" nella collezione, oltre ai dati provenienti dal body della richiesta POST, è necessario includere un riferimento al documento "publisher" tramite il campo "publisher_id".
Questo campo deve contenere l'ObjectID dell'editore corrispondente, stabilendo così la relazione tra i due documenti nel database.


Esempio POST di un libro all'endpoint /publishers/publisher_id/books

Aggiunge il libro alla Mondadori con ObjectId 69174945d4c8f7953a3abc53:

			curl -X POST http://localhost:8888/publishers/69174945d4c8f7953a3abc53/books \
			  -H "Content-Type: application/json" \
			  -d '{
			    "title": "La fattoria degli animali",
			    "author": "George Orwell",
			    "genre": "Romanzo",
			    "year": 1945
			  }'

Documento creato nel database, collezione "books":

			{
			   _id: ObjectId('69174d1fd4c8f7953a3abc66'),  <-----  (ObjectID del documento creato automaticamente da MongoDB)
			   publisher_id: ObjectId('69174945d4c8f7953a3abc53'),  <-----  (ObjectID del documento publisher, non convertito in str)
			   title: 'La fattoria degli animali',
			   author: 'George Orwell',
			   genre: 'Romanzo',
			   year: 1945
			}

Risposta HTTP API in json:

			{
			  "message": "Libro aggiunto con successo",
			  "book": {
			    "id": "69174d1fd4c8f7953a3abc66", 	<-----  (ObjectID del documento book convertito in str)
			    "title": "La fattoria degli animali",
			    "author": "George Orwell",
			    "genre": "Romanzo",
			    "year": 1945,
			    "publisher_id": "69174945d4c8f7953a3abc53"   <-----  (ObjectID del documento publisher convertito in str)
			  }
			}

FILTRI

Possono essere combinati o utilizzati singolarmente:

GET /publishers:

	?name=... - Filtra per nome
	?country=... - Filtra per paese

GET /publishers/{publisher_id}/books:

	?title=... - Filtra per titolo
	?author=... - Filtra per autore
	?genre=... - Filtra per genere
'''

client = AsyncMongoClient("localhost", 27017)
db = client['pulishing_db']
publishers = db["publishers"]
books = db["books"]


# GET: tutte le case editrici o risultati filtrati(se ho l'id me ne da una)
# POST: nuova casa editrice
# PUT: modifica la casa editrice chiesta
# DELETE: cancella la casa editrice rihciesta
class PublishersHandler(tornado.web.RequestHandler):
    async def get(self, id=None):
        if id == None:
            case_editrici = publishers.find()
            async for case in case_editrici:
                print(case)
        else:
            pass

    async def post(self, id=None):
        pass

    async def put(self, id=None):
        pass

    async def delete(self, id=None):
        pass


# GET:tutti i libri o risultati filtrati
# POST: creo nuovo libro
# PUT: modifico  libro
# DELETE: cancello libro con id
class BooksHandler(tornado.web.RequestHandler):
    async def get(self, id=None):
        if id == None:

            cursor = books.find()
            libri = await cursor.to_list(None)  # Restituisce una lista di case editrici
            libri = str(libri)
            self.write({"publishers": libri})
        else:
            filters = {}
            name = self.get_argument("name", None)
            autore = self.get_argument("author", None)
            genere= self.get_argument("genre", None)
            if name:
                filters["name"] = name
            if author:
                filters["author"] = autore

            publisher = await publishers.find_one({"_id": ObjectId(id)})
            if publisher:
                publisher = str(publisher)
                self.write(publisher)
            else:
                self.set_status(404)
                self.write({"error": "Publisher not found"})

    async def post(self, id=None):
        if id == None:
            self.set_status(400)
            self.write({"error": "need id"})
            return

        data = tornado.escape.json_decode(self.request.body)
        result = await publishers.insert_one(data)
        publisher_id = str(result.inserted_id)
        self.write({"message": "Publisher created", "id": publisher_id})

    async def put(self, id=None):
        if id == None:
            self.set_status(400)
            self.write({"error": "need id"})
            return

        data = tornado.escape.json_decode(self.request.body)
        result = await publishers.update_one(
            {"_id": ObjectId(id)},
            {"$set": data}
        )
        if result.matched_count:
            self.write({"message": "Publisher updated"})
        else:
            self.set_status(404)
            self.write({"error": "Publisher not found"})

    async def delete(self, id=None):
        if id == None:
            self.set_status(400)
            self.write({"error": "Publisher ID is required"})
            return

        result = await publishers.delete_one({"_id": ObjectId(id)})
        if result.deleted_count:
            self.write({"message": "Publisher deleted"})
        else:
            self.set_status(404)
            self.write({"error": "Publisher not found"})


def make_app():
    return tornado.web.Application([
        (r"/publishers", PublishersHandler),
        (r"/publishers/([a-f0-9]{24})", PublishersHandler),
        (r"/publishers/([a-f0-9]{24})/books", BooksHandler),
        (r"/publishers/([a-f0-9]{24})/books/([a-f0-9]{24})", BooksHandler)
    ], template_path="templates", static_path="static", debug=True)


if __name__ == "__main__":
    app = make_app()
    app.listen(8888)
    print("Server avviato su http://localhost:8888/main")
    tornado.ioloop.IOLoop.current().start()
