import tornado.web
import asyncio
from bson import ObjectId
from pymongo import AsyncMongoClient

client = AsyncMongoClient("localhost", 27017)
db = client['publishing_db']
publishers=db['publishers']
books= db['books'] 

class PublishersHandler(tornado.web.RequestHandler):
    async def get(self, id=None):
        self.set_header("Content-Type", "application/json")
        name = self.get_query_argument("name", None)
        country=self.get_query_argument("country", None)


        if id:
            filtered_publisher = await publishers.find_one({"_id": ObjectId(id) })
            filtered_publisher["_id"]= str(filtered_publisher["_id"])
            self.write(filtered_publisher)
        else:
            if name and country:
                all_publishers= publishers.find({"$and": [{"name": name},{"country": country}]})
                list = []
                async for publisher in all_publishers:
                    publisher["_id"] = str(publisher["_id"])
                    list.append(publisher)
                filtered_publisher = {"publishers":list}
                self.write(filtered_publisher)
            elif name:
                all_publishers = publishers.find({"name": name})
                list = []
                async for publisher in all_publishers:
                    publisher["_id"] = str(publisher["_id"])
                    list.append(publisher)
                filtered_publisher = {"publishers":list}
                self.write(filtered_publisher)
            elif country:
                all_publishers = publishers.find({"country": country})
                list = []
                async for publisher in all_publishers:
                    publisher["_id"] = str(publisher["_id"])
                    list.append(publisher)
                filtered_publisher = {"publishers":list}
                self.write(filtered_publisher)
            else:
                all_publishers= publishers.find()
                list = []
                async for publisher in all_publishers:
                    publisher["_id"] = str(publisher["_id"])
                    list.append(publisher)
                filtered_publisher = {"publishers":list}
                self.write(filtered_publisher)


async def post(self, id=None):
        self.set_header("Content-Type", "application/json")
        if id:
            self.set_status(400)
            self.write({"error": "POST non permesso su /publishers/{id}"})
            return
        data = tornado.escape.json_decode(self.request.body)
        res = await publishers.insert_one(data)
        data["_id"] = str(res.inserted_id)
        self.write({
            "message": "Casa editrice creata",
            "publisher": data
        })


    async def put(self, id):
        self.set_header("Content-Type", "application/json")
        data = tornado.escape.json_decode(self.request.body)
        result = await publishers.update_one(
            {"_id": ObjectId(id)},
            {"$set": data}
        )

        if result.matched_count == 0:
            self.set_status(404)
            self.write({"error": "Publisher non trovato"})
            return

        updated = await publishers.find_one({"_id": ObjectId(id)})
        updated["_id"] = str(updated["_id"])
        self.write({
            "message": "Publisher aggiornato",
            "publisher": updated
        })


    async def delete(self, id):
        self.set_header("Content-Type", "application/json")
        result = await publishers.delete_one({"_id": ObjectId(id)})
        if result.deleted_count == 0:
            self.set_status(404)
            self.write({"error": "Publisher non trovato"})
            return
        self.write({"message": "Publisher eliminato"})


class BooksHandler(tornado.web.RequestHandler):
    async def get(self, publisher_id, book_id=None):
        self.set_header("Content-Type", "application/json")

        if book_id:
            book = await books.find_one({
                "_id": ObjectId(book_id),
                "publisher_id": ObjectId(publisher_id)
            })

            if not book:
                self.set_status(404)
                self.write({"error": "libro non trovato"})
                return

            book["_id"] = str(book["_id"])
            book["publisher_id"] = str(book["publisher_id"])
            self.write(book)
            return

        title = self.get_query_argument("title", None)
        author = self.get_query_argument("author", None)
        genre = self.get_query_argument("genre", None)

        query = {"publisher_id": ObjectId(publisher_id)}

        if title:
            query["title"] = title
        if author:
            query["author"] = author
        if genre:
            query["genre"] = genre

        cursor = books.find(query)
        results = []

        async for b in cursor:
            b["_id"] = str(b["_id"])
            b["publisher_id"] = str(b["publisher_id"])
            results.append(b)

        self.write({"books": results})


    async def post(self, publisher_id, book_id=None):
        self.set_header("Content-Type", "application/json")
        if book_id:
            self.set_status(400)
            self.write({"error": "POST not allowed on this endpoint"})
            return

        data = tornado.escape.json_decode(self.request.body)
        publisher = await publishers.find_one({"_id": ObjectId(publisher_id)})

        if not publisher:
            self.set_status(404)
            self.write({"error": "Publisher not found"})
            return

        data["publisher_id"] = ObjectId(publisher_id)
        result = await books.insert_one(data)
        response_book = {
            "id": str(result.inserted_id),
            "title": data.get("title"),
            "author": data.get("author"),
            "genre": data.get("genre"),
            "year": data.get("year"),
            "publisher_id": publisher_id
        }

        self.write({
            "message": "Libro aggiunto con successo",
            "book": response_book
        })

    async def put(self, publisher_id, book_id):
        self.set_header("Content-Type", "application/json")
        data = tornado.escape.json_decode(self.request.body)

        result = await books.update_one(
            {
                "_id": ObjectId(book_id),
                "publisher_id": ObjectId(publisher_id)
            },
            {"$set": data}
        )

        if result.matched_count == 0:
            self.set_status(404)
            self.write({"error": "Book not found"})
            return

        updated = await books.find_one({"_id": ObjectId(book_id)})

        updated["_id"] = str(updated["_id"])
        updated["publisher_id"] = str(updated["publisher_id"])

        self.write({
            "message": "Libro aggiornato",
            "book": updated
        })


    async def delete(self, publisher_id, book_id):
        self.set_header("Content-Type", "application/json")

        result = await books.delete_one({
            "_id": ObjectId(book_id),
            "publisher_id": ObjectId(publisher_id)
        })

        if result.deleted_count == 0:
            self.set_status(404)
            self.write({"error": "libro non trovato"})
            return

        self.write({"message": "Libro eliminato"})



def make_app():
    return tornado.web.Application([
        (r"/publishers", PublishersHandler),  # Per la lista di publisher
        (r"/publishers/([a-f0-9]{24})", PublishersHandler),  # Per il publisher con un ID esadecimale
        (r"/publishers/([a-f0-9]{24})/books", BooksHandler),          # GET list + POST
        (r"/publishers/([a-f0-9]{24})/books/([a-f0-9]{24})", BooksHandler),  # GET, PUT, DELETE
    ])
        

    ])

async def main(shutdown_event):
    app = make_app()
    app.listen(8888)
    print("Server attivo su http://localhost:8888/publishers")
    await shutdown_event.wait()
    print("Chiusura server...")


if __name__ == "__main__":
    shutdown_event = asyncio.Event()
    try:
        asyncio.run(main(shutdown_event))
    except KeyboardInterrupt:
        shutdown_event.set()
