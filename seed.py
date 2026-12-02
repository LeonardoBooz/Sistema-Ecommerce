"""Popula o banco com produtos de exemplo. Uso: python seed.py

ATENÇÃO: apaga a coleção `produtos` antes de inserir.
"""

from datetime import datetime, timedelta, timezone

from app.db import MONGO_DB, configurar_banco, produtos

AGORA = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


def av(cliente: str, nota: int, comentario: str, dias_atras: int) -> dict:
    return {"cliente": cliente, "nota": nota, "comentario": comentario, "data": AGORA - timedelta(days=dias_atras)}


PRODUTOS = [
    # ----------------------------------------------------------- eletrônicos
    {
        "nome": 'Notebook 15,6" Core i5',
        "categoria": "eletronicos",
        "preco": 3499.90,
        "estoque": 12,
        "descricao": "Notebook para estudo e trabalho, tela Full HD",
        "atributos": {"marca": "Lenovo", "processador": "Intel Core i5", "memoria_gb": 8, "armazenamento_gb": 512},
        "avaliacoes": [
            av("Ana", 5, "Ótimo custo-benefício", 28),
            av("Bruno", 4, "Bom, mas a bateria dura pouco", 15),
            av("Carla", 5, "Rápido e leve", 3),
        ],
    },
    {
        "nome": "Notebook Gamer Ryzen 7",
        "categoria": "eletronicos",
        "preco": 7299.00,
        "estoque": 4,
        "descricao": "Notebook gamer com placa de vídeo dedicada",
        "atributos": {
            "marca": "Acer",
            "processador": "AMD Ryzen 7",
            "memoria_gb": 16,
            "armazenamento_gb": 1024,
            "placa_video": "RTX 4060",
        },
        "avaliacoes": [av("Diego", 5, "Roda tudo no ultra", 20), av("Elisa", 3, "Esquenta bastante", 9)],
    },
    {
        "nome": "Smartphone 128GB 5G",
        "categoria": "eletronicos",
        "preco": 1899.00,
        "estoque": 25,
        "descricao": "Smartphone com câmera tripla e bateria de longa duração",
        "atributos": {"marca": "Motorola", "armazenamento_gb": 128, "tela_pol": 6.7, "cores_disponiveis": ["azul", "preto"]},
        "avaliacoes": [av("Fábio", 4, "Câmera muito boa", 40), av("Gabi", 4, "Bateria excelente", 12), av("Hugo", 2, "Veio com risco na tela", 2)],
    },
    {
        "nome": "Fone de Ouvido Bluetooth",
        "categoria": "eletronicos",
        "preco": 249.90,
        "estoque": 60,
        "descricao": "Fone sem fio com cancelamento de ruído",
        "atributos": {"marca": "JBL", "bluetooth": "5.3", "autonomia_h": 30, "cancelamento_ruido": True},
        "avaliacoes": [av("Igor", 5, "Som muito limpo", 33), av("Julia", 5, "Cancelamento de ruído excelente", 7)],
    },
    {
        "nome": 'Monitor 27" 4K',
        "categoria": "eletronicos",
        "preco": 2199.00,
        "estoque": 8,
        "descricao": "Monitor IPS 4K para design e programação",
        "atributos": {"marca": "LG", "resolucao": "3840x2160", "painel": "IPS", "taxa_hz": 60, "entradas": ["HDMI", "DisplayPort", "USB-C"]},
        "avaliacoes": [],
    },
    # ----------------------------------------------------------- livros
    {
        "nome": "Introdução a Banco de Dados",
        "categoria": "livros",
        "preco": 89.90,
        "estoque": 30,
        "descricao": "Livro introdutório sobre modelagem e SQL",
        "atributos": {"autor": "Maria Souza", "isbn": "978-85-0000-000-0", "paginas": 320, "editora": "Editora Exemplo"},
        "avaliacoes": [av("Leo", 5, "Didático", 50), av("Marina", 4, "Bons exercícios", 22)],
    },
    {
        "nome": "MongoDB na Prática",
        "categoria": "livros",
        "preco": 119.00,
        "estoque": 18,
        "descricao": "Modelagem de documentos, índices e aggregation pipeline",
        "atributos": {"autor": "Carlos Lima", "isbn": "978-85-0000-001-7", "paginas": 280, "edicao": 2},
        "avaliacoes": [av("Nina", 5, "Explica bem o pipeline", 18), av("Otávio", 5, "Muito prático", 10), av("Paula", 4, "Faltou falar de sharding", 1)],
    },
    {
        "nome": "Algoritmos e Estruturas de Dados",
        "categoria": "livros",
        "preco": 145.50,
        "estoque": 10,
        "descricao": "Livro clássico de algoritmos com exercícios resolvidos",
        "atributos": {"autor": "João Pereira", "isbn": "978-85-0000-002-4", "paginas": 640, "idioma": "português"},
        "avaliacoes": [av("Rafa", 3, "Denso demais", 60)],
    },
    {
        "nome": "Python para Ciência de Dados",
        "categoria": "livros",
        "preco": 99.90,
        "estoque": 22,
        "descricao": "Análise de dados com Python, pandas e visualização",
        "atributos": {
            "autor": "Fernanda Alves",
            "isbn": "978-85-0000-003-1",
            "paginas": 410,
            "formatos": {"impresso": True, "ebook": True},
        },
        "avaliacoes": [av("Sofia", 4, "Bons exemplos", 14), av("Tiago", 5, "Recomendo", 5)],
    },
    # ----------------------------------------------------------- roupas
    {
        "nome": "Camiseta Básica Algodão",
        "categoria": "roupas",
        "preco": 49.90,
        "estoque": 100,
        "descricao": "Camiseta 100% algodão, corte reto",
        "atributos": {"tamanho": "M", "cor": "preta", "material": "algodão", "genero": "unissex"},
        "avaliacoes": [av("Úrsula", 4, "Tecido bom", 25), av("Vitor", 4, "Tamanho certo", 8), av("Wagner", 5, "Já comprei três", 4)],
    },
    {
        "nome": "Calça Jeans Slim",
        "categoria": "roupas",
        "preco": 159.90,
        "estoque": 35,
        "descricao": "Calça jeans com elastano",
        "atributos": {"tamanho": "42", "cor": "azul escuro", "material": "jeans com elastano"},
        "avaliacoes": [av("Xavier", 3, "Encolheu na lavagem", 30)],
    },
    {
        "nome": "Jaqueta Corta-Vento",
        "categoria": "roupas",
        "preco": 229.00,
        "estoque": 15,
        "descricao": "Jaqueta leve e impermeável para corrida",
        "atributos": {"tamanho": "G", "cor": "verde", "impermeavel": True, "bolsos": 3},
        "avaliacoes": [av("Yara", 5, "Leve e não molha", 11), av("Zeca", 5, "Perfeita para corrida", 6)],
    },
    {
        "nome": "Tênis de Corrida",
        "categoria": "roupas",
        "preco": 399.90,
        "estoque": 20,
        "descricao": "Tênis com amortecimento para treinos de corrida",
        "atributos": {"numeracao": 41, "cor": "branco", "tipo_pisada": "neutra", "peso_g": 260},
        "avaliacoes": [],
    },
]


def main() -> None:
    produtos.drop()
    configurar_banco()
    for p in PRODUTOS:
        notas = [a["nota"] for a in p["avaliacoes"]]
        p["qtd_avaliacoes"] = len(notas)
        p["nota_media"] = round(sum(notas) / len(notas), 2) if notas else None
    produtos.insert_many(PRODUTOS)
    print(f"{len(PRODUTOS)} produtos inseridos no banco '{MONGO_DB}'.")


if __name__ == "__main__":
    main()
