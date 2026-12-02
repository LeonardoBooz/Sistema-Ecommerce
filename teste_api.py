"""Teste ponta a ponta da API contra um MongoDB real (banco separado: loja_teste).

Uso (com o container rodando):  pip install httpx  &&  python teste_api.py
"""

import os

os.environ.setdefault("MONGO_DB", "loja_teste")

from fastapi.testclient import TestClient  # noqa: E402

import seed  # noqa: E402
from app.db import client, produtos  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    seed.main()
    with TestClient(app) as c:
        # filtro por categoria + faixa de preço, ordenado por preço
        r = c.get("/produtos", params={"categoria": "eletronicos", "preco_max": 3000, "ordenar": "preco"}).json()
        precos = [p["preco"] for p in r["itens"]]
        assert precos == sorted(precos) and all(p <= 3000 for p in precos), precos
        assert all("avaliacoes" not in p for p in r["itens"])

        # busca textual em português: "livros" (plural) encontra descrições com "Livro"
        r = c.get("/produtos", params={"q": "livros"}).json()
        assert r["total"] == 2, r

        # ordenação por nota (campo nota_media indexado)
        r = c.get("/produtos", params={"ordenar": "nota"}).json()["itens"]
        notas = [p["nota_media"] for p in r if p["nota_media"] is not None]
        assert notas == sorted(notas, reverse=True)

        # CRUD + categoria nova sem nenhuma mudança no banco
        r = c.post("/produtos", json={"nome": "Caneca", "categoria": "casa", "preco": 30, "estoque": 5,
                                      "atributos": {"capacidade_ml": 350}})
        assert r.status_code == 201
        pid = r.json()["id"]

        # avaliação: push + recálculo da média de forma atômica
        c.post(f"/produtos/{pid}/avaliacoes", json={"cliente": "X", "nota": 4, "comentario": "$nome"})
        r = c.post(f"/produtos/{pid}/avaliacoes", json={"cliente": "Y", "nota": 5}).json()
        assert r["produto"]["nota_media"] == 4.5 and r["produto"]["qtd_avaliacoes"] == 2, r
        av = c.get(f"/produtos/{pid}/avaliacoes").json()["avaliacoes"]
        assert {a["comentario"] for a in av} == {"$nome", ""}

        # PATCH com notação de ponto: altera/remove só a chave indicada
        r = c.patch(f"/produtos/{pid}", json={"preco": 25.5, "atributos": {"cor": "branca", "capacidade_ml": None}}).json()
        assert r["atributos"] == {"cor": "branca"} and r["preco"] == 25.5, r
        assert c.patch(f"/produtos/{pid}", json={"atributos": {"$x": 1}}).status_code == 422
        assert c.post(f"/produtos/{pid}/avaliacoes", json={"cliente": "Z", "nota": 9}).status_code == 422

        assert c.delete(f"/produtos/{pid}").status_code == 204
        assert c.get(f"/produtos/{pid}").status_code == 404
        assert c.get("/produtos/abc").status_code == 404

        # relatórios
        cats = {x["categoria"]: x for x in c.get("/relatorios/categorias").json()}
        assert cats["livros"]["qtd_produtos"] == 4 and abs(cats["livros"]["preco_medio"] - 113.58) < 0.011, cats["livros"]
        top = c.get("/relatorios/mais-bem-avaliados").json()
        assert top[0]["nota_media"] == 5 and all(t["qtd_avaliacoes"] >= 2 for t in top), top
        assert len(c.get("/relatorios/nota-media").json()) == len(seed.PRODUTOS)

        # índices: com índice x sem índice
        com = c.get("/diagnostico/explain", params={"categoria": "livros", "preco_max": 100}).json()
        sem = c.get("/diagnostico/explain", params={"categoria": "livros", "preco_max": 100, "sem_indice": True}).json()
        assert "IXSCAN (categoria_preco)" in com["plano"], com
        assert "COLLSCAN" in sem["plano"] and sem["documentos_examinados"] > com["documentos_examinados"], sem
        txt = c.get("/diagnostico/explain", params={"q": "notebook"}).json()
        assert "busca_texto" in txt["plano"], txt

    # validador $jsonSchema do banco barra documento inválido mesmo fora da API
    try:
        produtos.insert_one({"nome": "sem preço", "categoria": "x"})
        raise AssertionError("o validador deveria ter rejeitado")
    except Exception as e:
        assert type(e).__name__ == "WriteError", e

    client.drop_database("loja_teste")
    print("OK: todos os testes passaram")


if __name__ == "__main__":
    main()
