"""Conexão com o MongoDB, validação da coleção e índices."""

import os

from pymongo import ASCENDING, DESCENDING, TEXT, MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "loja")

client = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=5000)
db = client[MONGO_DB]
produtos = db["produtos"]

# Esquema flexível, mas não "sem regras": o banco valida só os campos comuns
# a todos os produtos. O conteúdo de `atributos` fica livre para cada categoria.
VALIDADOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["nome", "categoria", "preco", "estoque", "atributos", "avaliacoes"],
        "properties": {
            "nome": {"bsonType": "string", "minLength": 1},
            "categoria": {"bsonType": "string", "minLength": 1},
            "preco": {"bsonType": ["double", "int"], "minimum": 0},
            "estoque": {"bsonType": "int", "minimum": 0},
            "descricao": {"bsonType": "string"},
            "atributos": {"bsonType": "object"},
            "avaliacoes": {
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["cliente", "nota", "data"],
                    "properties": {
                        "cliente": {"bsonType": "string"},
                        "nota": {"bsonType": "int", "minimum": 1, "maximum": 5},
                        "comentario": {"bsonType": "string"},
                        "data": {"bsonType": "date"},
                    },
                },
            },
            "nota_media": {"bsonType": ["double", "int", "null"]},
            "qtd_avaliacoes": {"bsonType": "int", "minimum": 0},
        },
    }
}


def configurar_banco() -> None:
    """Cria a coleção com o validador (ou atualiza o validador) e os índices."""
    if "produtos" not in db.list_collection_names():
        db.create_collection("produtos", validator=VALIDADOR)
    else:
        db.command("collMod", "produtos", validator=VALIDADOR)

    # Filtro por categoria + faixa de preço (e ordenação por preço dentro da categoria).
    produtos.create_index([("categoria", ASCENDING), ("preco", ASCENDING)], name="categoria_preco")
    # Busca textual em português (reconhece plural/singular, ignora stopwords).
    produtos.create_index(
        [("nome", TEXT), ("descricao", TEXT)],
        name="busca_texto",
        default_language="portuguese",
        weights={"nome": 3, "descricao": 1},
    )
    # Ordenação por nota sem precisar recalcular a média a cada consulta.
    produtos.create_index([("nota_media", DESCENDING)], name="nota_media")
