# Sistema-Ecommerce

Catálogo de produtos de uma loja online usando **MongoDB** (banco NoSQL orientado a documentos).
Trabalho final de Banco de Dados Avançado – FURB. Equipe: Leonardo Booz e Enzo Kawakubo.

## Stack

| Camada | Tecnologia |
|---|---|
| Banco de dados | MongoDB 7 Community (Docker) |
| API REST | Python + FastAPI |
| Acesso ao banco | PyMongo |
| Demonstração | Swagger UI (`/docs`) |
| Visualização | MongoDB Compass |

## Como rodar

Pré-requisitos: Docker e Python 3.11 ou mais novo.

```bash
docker compose up -d                 # sobe o MongoDB em localhost:27017
python -m venv .venv
.venv\Scripts\activate               # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
python seed.py                       # APAGA e recria a coleção com 13 produtos de exemplo
uvicorn app.main:app --reload
```

Abra **http://localhost:8000/docs**. No Compass, conecte em `mongodb://localhost:27017`, banco `loja`.

Teste ponta a ponta, que usa o banco separado `loja_teste` e o apaga no final:

```bash
pip install httpx
python teste_api.py
```

Variáveis de ambiente opcionais: `MONGO_URI` (padrão `mongodb://localhost:27017`) e `MONGO_DB` (padrão `loja`).

## Modelo de dados

Uma coleção, `produtos`. Campos comuns no nível principal, campos de cada categoria em `atributos` e avaliações embutidas:

```json
{
  "_id": ObjectId("..."),
  "nome": "Notebook 15,6\" Core i5",
  "categoria": "eletronicos",
  "preco": 3499.90,
  "estoque": 12,
  "descricao": "Notebook para estudo e trabalho",
  "atributos": { "processador": "Intel Core i5", "memoria_gb": 8, "armazenamento_gb": 512 },
  "avaliacoes": [
    { "cliente": "Ana", "nota": 5, "comentario": "Ótimo custo-benefício", "data": ISODate("2026-11-02") }
  ],
  "nota_media": 5.0,
  "qtd_avaliacoes": 1
}
```

| Decisão | Por quê |
|---|---|
| Uma coleção para todas as categorias | Esquema flexível: cada documento tem só os atributos que usa. Uma categoria nova não exige alterar o banco. |
| `atributos` como subdocumento | Separa o que é comum (e filtrável/indexável) do que é específico de cada categoria. |
| Avaliações **embutidas** | São lidas junto com o produto. Uma consulta traz tudo, sem JOIN. Há poucas por produto, longe do limite de 16 MB. |
| `nota_media` e `qtd_avaliacoes` guardados (desnormalização) | Permite ordenar por nota com índice. São atualizados junto com a avaliação, numa única operação atômica (update com pipeline). |
| `$jsonSchema` na coleção | Flexível não significa sem regras: o banco garante os campos comuns e deixa `atributos` livre. |
| `data` como `Date` (ISODate) | Permite ordenar e filtrar por data. Uma string não permite isso direito. |

### Índices

| Índice | Uso |
|---|---|
| `{categoria: 1, preco: 1}` | Filtro por categoria + faixa de preço (e ordenação por preço dentro da categoria) |
| texto em `nome` (peso 3) e `descricao` (peso 1), idioma `portuguese` | Busca textual com reconhecimento de plural e singular |
| `{nota_media: -1}` | Ordenação por nota |

## Endpoints

| Método | Rota | O que faz |
|---|---|---|
| POST | `/produtos` | Cria produto (qualquer categoria) |
| GET | `/produtos` | Lista com `q` (texto), `categoria`, `preco_min`, `preco_max`, `ordenar=preco\|nota\|relevancia`, `ordem`, `pular` e `limite` |
| GET | `/produtos/{id}` | Produto completo com avaliações |
| PATCH | `/produtos/{id}` | Atualização parcial. Em `atributos`, altera só as chaves enviadas (`null` remove a chave) |
| DELETE | `/produtos/{id}` | Exclui |
| POST | `/produtos/{id}/avaliacoes` | Adiciona avaliação e recalcula a média |
| GET | `/produtos/{id}/avaliacoes` | Lista avaliações (mais recentes primeiro) |
| GET | `/relatorios/nota-media` | Nota média por produto (`$project` + `$avg` sobre o array) |
| GET | `/relatorios/categorias` | Qtd, preço médio/mín/máx e estoque por categoria (`$group`) |
| GET | `/relatorios/mais-bem-avaliados` | Ranking (`$unwind` + `$group` + `$match` + `$sort`) |
| GET | `/diagnostico/explain` | Mostra o plano da consulta: `IXSCAN` (com índice) × `COLLSCAN` (`sem_indice=true`) |

A comparação com o modelo relacional equivalente está em [`docs/comparacao-relacional.sql`](docs/comparacao-relacional.sql).
O roteiro da apresentação está em [`ROTEIRO.md`](ROTEIRO.md).
