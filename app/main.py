"""API REST do catálogo de produtos (FastAPI + PyMongo)."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException, Query, Response
from pymongo import ASCENDING, DESCENDING, ReturnDocument
from pymongo.errors import WriteError

from .db import configurar_banco, db, produtos
from .schemas import AvaliacaoIn, ProdutoIn, ProdutoPatch


@asynccontextmanager
async def lifespan(app: FastAPI):
    configurar_banco()
    yield


app = FastAPI(
    title="Catálogo de Produtos – MongoDB",
    description="Trabalho final de Banco de Dados Avançado (FURB).",
    lifespan=lifespan,
)


# ---------------------------------------------------------------- utilitários

def _oid(id_: str) -> ObjectId:
    try:
        return ObjectId(id_)
    except (InvalidId, TypeError):
        raise HTTPException(404, "Produto não encontrado")


def _saida(doc: dict[str, Any]) -> dict[str, Any]:
    """Converte o _id (ObjectId) em string para o JSON de resposta."""
    doc["id"] = str(doc.pop("_id"))
    return doc


def _buscar_ou_404(id_: str, projecao: dict | None = None) -> dict:
    doc = produtos.find_one({"_id": _oid(id_)}, projecao)
    if doc is None:
        raise HTTPException(404, "Produto não encontrado")
    return doc


# ---------------------------------------------------------------- produtos

@app.post("/produtos", status_code=201, tags=["Produtos"])
def criar_produto(produto: ProdutoIn):
    doc = produto.model_dump()
    doc.update(avaliacoes=[], nota_media=None, qtd_avaliacoes=0)
    try:
        resultado = produtos.insert_one(doc)
    except WriteError as e:
        raise HTTPException(400, f"Documento rejeitado pelo validador do banco: {e.details}")
    return _saida(doc | {"_id": resultado.inserted_id})


@app.get("/produtos", tags=["Produtos", "Busca"])
def listar_produtos(
    q: str | None = Query(None, description="Busca textual em nome e descrição"),
    categoria: str | None = None,
    preco_min: float | None = Query(None, ge=0),
    preco_max: float | None = Query(None, ge=0),
    ordenar: Literal["preco", "nota", "relevancia"] | None = None,
    ordem: Literal["asc", "desc"] | None = None,
    pular: int = Query(0, ge=0),
    limite: int = Query(20, ge=1, le=100),
):
    filtro: dict[str, Any] = {}
    if categoria:
        filtro["categoria"] = categoria
    if preco_min is not None or preco_max is not None:
        filtro["preco"] = {}
        if preco_min is not None:
            filtro["preco"]["$gte"] = preco_min
        if preco_max is not None:
            filtro["preco"]["$lte"] = preco_max

    # Na listagem não trazemos as avaliações (projeção): só o resumo do produto.
    projecao: dict[str, Any] = {"avaliacoes": 0}
    if q:
        filtro["$text"] = {"$search": q}
        projecao["relevancia"] = {"$meta": "textScore"}
    elif ordenar == "relevancia":
        raise HTTPException(400, "Ordenar por relevância exige o parâmetro q")

    ordenar = ordenar or ("relevancia" if q else None)
    if ordenar == "preco":
        sort = [("preco", DESCENDING if ordem == "desc" else ASCENDING)]
    elif ordenar == "nota":
        sort = [("nota_media", ASCENDING if ordem == "asc" else DESCENDING)]
    elif ordenar == "relevancia":
        sort = [("relevancia", {"$meta": "textScore"})]
    else:
        sort = []
    sort.append(("_id", ASCENDING))  # desempate estável para paginação

    cursor = produtos.find(filtro, projecao).sort(sort).skip(pular).limit(limite)
    return {"total": produtos.count_documents(filtro), "itens": [_saida(d) for d in cursor]}


@app.get("/produtos/{id}", tags=["Produtos"])
def obter_produto(id: str):
    # Uma única leitura traz o produto completo, já com as avaliações embutidas.
    return _saida(_buscar_ou_404(id))


@app.patch("/produtos/{id}", tags=["Produtos"])
def atualizar_produto(id: str, alteracoes: ProdutoPatch):
    dados = alteracoes.model_dump(exclude_unset=True)
    set_: dict[str, Any] = {}
    unset: dict[str, str] = {}

    for campo, valor in dados.items():
        if campo == "atributos":
            # Notação de ponto: altera só a chave informada, sem sobrescrever os demais atributos.
            for chave, v in (valor or {}).items():
                if v is None:
                    unset[f"atributos.{chave}"] = ""
                else:
                    set_[f"atributos.{chave}"] = v
        elif valor is not None:
            set_[campo] = valor

    update: dict[str, Any] = {}
    if set_:
        update["$set"] = set_
    if unset:
        update["$unset"] = unset
    if not update:
        raise HTTPException(400, "Nenhuma alteração informada")

    try:
        doc = produtos.find_one_and_update(
            {"_id": _oid(id)}, update, return_document=ReturnDocument.AFTER
        )
    except WriteError as e:
        raise HTTPException(400, f"Alteração rejeitada pelo banco: {e.details}")
    if doc is None:
        raise HTTPException(404, "Produto não encontrado")
    return _saida(doc)


@app.delete("/produtos/{id}", status_code=204, tags=["Produtos"])
def excluir_produto(id: str):
    if produtos.delete_one({"_id": _oid(id)}).deleted_count == 0:
        raise HTTPException(404, "Produto não encontrado")
    return Response(status_code=204)


# ---------------------------------------------------------------- avaliações

@app.post("/produtos/{id}/avaliacoes", status_code=201, tags=["Avaliações"])
def adicionar_avaliacao(id: str, avaliacao: AvaliacaoIn):
    nova = avaliacao.model_dump() | {"data": datetime.now(timezone.utc)}
    # Update com pipeline: em UMA operação atômica no documento, adiciona a avaliação
    # e recalcula os campos derivados (nota_media e qtd_avaliacoes).
    # $literal evita que um texto começando com "$" seja lido como nome de campo.
    pipeline = [
        {"$set": {"avaliacoes": {"$concatArrays": [{"$ifNull": ["$avaliacoes", []]}, [{"$literal": nova}]]}}},
        {
            "$set": {
                "qtd_avaliacoes": {"$size": "$avaliacoes"},
                "nota_media": {"$round": [{"$avg": "$avaliacoes.nota"}, 2]},
            }
        },
    ]
    doc = produtos.find_one_and_update(
        {"_id": _oid(id)},
        pipeline,
        projection={"nome": 1, "nota_media": 1, "qtd_avaliacoes": 1},
        return_document=ReturnDocument.AFTER,
    )
    if doc is None:
        raise HTTPException(404, "Produto não encontrado")
    return {"avaliacao": nova, "produto": _saida(doc)}


@app.get("/produtos/{id}/avaliacoes", tags=["Avaliações"])
def listar_avaliacoes(id: str):
    doc = _buscar_ou_404(id, {"nome": 1, "nota_media": 1, "qtd_avaliacoes": 1, "avaliacoes": 1})
    doc["avaliacoes"].sort(key=lambda a: a["data"], reverse=True)
    return _saida(doc)


# ---------------------------------------------------------------- relatórios (aggregation pipeline)

@app.get("/relatorios/nota-media", tags=["Relatórios"])
def relatorio_nota_media():
    """Nota média de cada produto, calculada a partir do array de avaliações."""
    pipeline = [
        {
            "$project": {
                "_id": 0,
                "id": {"$toString": "$_id"},
                "nome": 1,
                "categoria": 1,
                "qtd_avaliacoes": {"$size": "$avaliacoes"},
                "nota_media": {"$round": [{"$avg": "$avaliacoes.nota"}, 2]},
            }
        },
        {"$sort": {"nota_media": -1, "qtd_avaliacoes": -1, "nome": 1}},
    ]
    return list(produtos.aggregate(pipeline))


@app.get("/relatorios/categorias", tags=["Relatórios"])
def relatorio_categorias():
    """Quantidade de produtos, preço médio e estoque por categoria."""
    pipeline = [
        {
            "$group": {
                "_id": "$categoria",
                "qtd_produtos": {"$sum": 1},
                "preco_medio": {"$avg": "$preco"},
                "preco_min": {"$min": "$preco"},
                "preco_max": {"$max": "$preco"},
                "estoque_total": {"$sum": "$estoque"},
                "total_avaliacoes": {"$sum": {"$size": "$avaliacoes"}},
            }
        },
        {
            "$project": {
                "_id": 0,
                "categoria": "$_id",
                "qtd_produtos": 1,
                "preco_medio": {"$round": ["$preco_medio", 2]},
                "preco_min": 1,
                "preco_max": 1,
                "estoque_total": 1,
                "total_avaliacoes": 1,
            }
        },
        {"$sort": {"qtd_produtos": -1, "categoria": 1}},
    ]
    return list(produtos.aggregate(pipeline))


@app.get("/relatorios/mais-bem-avaliados", tags=["Relatórios"])
def relatorio_mais_bem_avaliados(
    min_avaliacoes: int = Query(2, ge=1, description="Mínimo de avaliações para entrar no ranking"),
    categoria: str | None = None,
    limite: int = Query(5, ge=1, le=50),
):
    """Ranking: desmonta o array com $unwind e reagrupa por produto."""
    pipeline: list[dict] = []
    if categoria:
        pipeline.append({"$match": {"categoria": categoria}})  # usa o índice categoria_preco
    pipeline += [
        {"$unwind": "$avaliacoes"},
        {
            "$group": {
                "_id": "$_id",
                "nome": {"$first": "$nome"},
                "categoria": {"$first": "$categoria"},
                "nota_media": {"$avg": "$avaliacoes.nota"},
                "qtd_avaliacoes": {"$sum": 1},
                "notas_5": {"$sum": {"$cond": [{"$eq": ["$avaliacoes.nota", 5]}, 1, 0]}},
            }
        },
        {"$match": {"qtd_avaliacoes": {"$gte": min_avaliacoes}}},
        {"$sort": {"nota_media": -1, "qtd_avaliacoes": -1}},
        {"$limit": limite},
        {
            "$project": {
                "_id": 0,
                "id": {"$toString": "$_id"},
                "nome": 1,
                "categoria": 1,
                "nota_media": {"$round": ["$nota_media", 2]},
                "qtd_avaliacoes": 1,
                "notas_5": 1,
            }
        },
    ]
    return list(produtos.aggregate(pipeline))


# ---------------------------------------------------------------- diagnóstico (para a apresentação)

def _estagios(plano: dict) -> list[str]:
    """Percorre a árvore do plano de execução e lista os estágios (ex.: FETCH -> IXSCAN)."""
    saida = [plano.get("stage", "?") + (f" ({plano['indexName']})" if "indexName" in plano else "")]
    for filho in [plano.get("inputStage")] + plano.get("inputStages", []):
        if filho:
            saida += _estagios(filho)
    return saida


@app.get("/diagnostico/explain", tags=["Diagnóstico"])
def explicar_consulta(
    q: str | None = None,
    categoria: str | None = None,
    preco_max: float | None = None,
    sem_indice: bool = Query(False, description="Força varredura completa ($natural) para comparar"),
):
    """Mostra se a consulta usa índice (IXSCAN) ou varre a coleção (COLLSCAN)."""
    filtro: dict[str, Any] = {}
    if q:
        filtro["$text"] = {"$search": q}
    if categoria:
        filtro["categoria"] = categoria
    if preco_max is not None:
        filtro["preco"] = {"$lte": preco_max}
    if sem_indice and q:
        raise HTTPException(400, "Busca textual sempre exige o índice de texto")

    comando: dict[str, Any] = {"find": "produtos", "filter": filtro}
    if sem_indice:
        comando["hint"] = {"$natural": 1}
    resultado = db.command("explain", comando, verbosity="executionStats")

    plano = resultado["queryPlanner"]["winningPlan"]
    plano = plano.get("queryPlan", plano)  # formato do motor SBE (MongoDB 7+)
    stats = resultado["executionStats"]
    return {
        "filtro": filtro,
        "plano": " -> ".join(_estagios(plano)),
        "documentos_retornados": stats["nReturned"],
        "chaves_de_indice_examinadas": stats["totalKeysExamined"],
        "documentos_examinados": stats["totalDocsExamined"],
        "tempo_ms": stats["executionTimeMillis"],
    }
