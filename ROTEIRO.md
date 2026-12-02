# Roteiro de apresentação (~12 min)

**L** = Leonardo · **E** = Enzo
Deixar aberto antes de começar: Swagger (`localhost:8000/docs`), Compass na coleção `produtos` e `docs/comparacao-relacional.sql`.
Rodar `python seed.py` antes, para os dados estarem limpos.

---

## 1. Problema (L, 1 min)
- Loja com categorias diferentes: notebook tem processador, livro tem ISBN, camiseta tem tamanho.
- No relacional: uma tabela por categoria (JOINs, migração a cada categoria nova) ou tabela única cheia de NULL.
- **Mostrar:** `comparacao-relacional.sql`, a parte do SELECT com 4 LEFT JOINs para trazer um único produto.

## 2. Por que MongoDB (L, 1 min)
- Banco de documentos: cada produto é um documento JSON com só os campos que tem.
- O formato do documento é o mesmo do JSON da API, então não precisamos de ORM.
- Recursos que usamos: esquema flexível, documentos embutidos, índices (compostos e de texto) e aggregation pipeline.

## 3. Modelo de dados: cada decisão e o motivo (L, 3 min)
**Mostrar:** Compass, com um notebook e um livro lado a lado.

| Decisão | Motivo |
|---|---|
| Uma coleção `produtos` | Categorias diferentes convivem e uma categoria nova não exige mudar o banco |
| Campos comuns no topo, específicos em `atributos` | O que todo produto tem (preço, categoria) pode ser filtrado e indexado de forma uniforme. O resto fica livre |
| Avaliações **embutidas** no produto | São sempre lidas com o produto, então **1 leitura e zero JOIN**. Há poucas por produto (limite de 16 MB não preocupa) |
| `nota_media` guardada no documento | Desnormalização consciente: ordenar por nota usando índice, sem recalcular a média em toda consulta |
| Validador `$jsonSchema` | Flexível não é bagunçado: o banco exige nome, preço e nota de 1 a 5, e deixa `atributos` livre |

- Frase-chave: **"No MongoDB, modelamos pelo jeito que os dados são lidos, não pela normalização."**
- Quando **não** embutir: se as avaliações crescessem sem limite (milhares por produto), iriam para uma coleção separada.

## 4. Demo: CRUD e flexibilidade (E, 2 min)
1. `POST /produtos` com uma categoria **nova** (`"casa"`, atributo `capacidade_ml`). Funciona sem alterar nada no banco.
2. `PATCH /produtos/{id}` com `{"atributos": {"cor": "branca", "capacidade_ml": null}}`. A notação de ponto altera só aquela chave, e `null` remove a chave.
3. `POST /produtos/{id}/avaliacoes`. Explicar que a **mesma operação atômica** adiciona a avaliação ao array e recalcula `nota_media`, sem precisar de transação.
4. `GET /produtos/{id}`: o produto completo vem com as avaliações numa só consulta.

## 5. Índices e busca (E, 2 min)
1. `GET /produtos?categoria=eletronicos&preco_max=3000&ordenar=preco`: usa o índice composto `{categoria, preco}` (igualdade primeiro, depois faixa).
2. `GET /produtos?q=livros`: o índice de texto em português encontra "Livro" (singular). O nome tem peso 3 e a descrição peso 1.
3. `GET /diagnostico/explain?categoria=livros&preco_max=100` e depois com `sem_indice=true`. Comparar **IXSCAN × COLLSCAN** e a quantidade de documentos examinados.

## 6. Relatórios com aggregation pipeline (E, 2 min)
- O cálculo é feito **dentro do banco**: a aplicação recebe só o resultado.
1. `/relatorios/categorias`: `$group` por categoria (quantidade, preço médio, estoque).
2. `/relatorios/mais-bem-avaliados`: `$unwind` desmonta o array de avaliações, `$group` reagrupa por produto, `$match` exige um mínimo de avaliações, depois `$sort` e `$limit`.
- Comentário: o equivalente em SQL seria `GROUP BY` com JOIN. Aqui não há JOIN porque as avaliações já estão no documento.

## 7. Trade-offs e conclusão (L, 1 min)
| Ganhamos | Pagamos |
|---|---|
| Esquema flexível por categoria | Consistência de `atributos` fica a cargo da aplicação |
| Leitura do produto completo em 1 consulta | Dado derivado (`nota_media`) que precisa ser mantido em sincronia |
| Escalabilidade horizontal (sharding) disponível | Consultas entre coleções (`$lookup`) são menos naturais que JOIN |

- Fechamento: **o MongoDB serviu porque o dado é heterogêneo e é lido como uma unidade (produto + avaliações).** Em um cenário com muitas relações entre entidades, como pedidos, pagamentos e estoque transacional, o relacional seria a escolha.

---

### Perguntas prováveis (respostas curtas)
- **Por que não guardar avaliações em outra coleção?** Elas são sempre lidas com o produto e há poucas por produto. Separá-las criaria um JOIN (`$lookup`) sem ganho.
- **E se um produto tiver milhares de avaliações?** Mover para a coleção `avaliacoes` com `produto_id` e manter no produto só as últimas N (*subset pattern*).
- **Esquema flexível não vira bagunça?** O validador `$jsonSchema` no banco e o Pydantic na API garantem os campos comuns.
- **Por que guardar `nota_media` se dá para calcular?** Para ordenar por nota com índice. O relatório `/nota-media` recalcula a partir das avaliações e confirma que o valor está correto.
- **E a consistência sem transação?** Cada operação num documento é atômica no MongoDB. Como produto e avaliações estão no mesmo documento, isso basta.
