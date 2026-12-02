-- Como o MESMO cenário ficaria em um banco relacional (apenas para comparação na apresentação).
-- Abordagem "uma tabela por categoria" (a mais comum e normalizada).

CREATE TABLE produto (
    id         SERIAL PRIMARY KEY,
    nome       VARCHAR(200)  NOT NULL,
    categoria  VARCHAR(50)   NOT NULL,
    preco      NUMERIC(10,2) NOT NULL CHECK (preco >= 0),
    estoque    INT           NOT NULL CHECK (estoque >= 0),
    descricao  TEXT
);

-- Uma tabela para cada categoria. Nova categoria = nova tabela + migração + código novo.
CREATE TABLE produto_eletronico (
    produto_id       INT PRIMARY KEY REFERENCES produto(id) ON DELETE CASCADE,
    marca            VARCHAR(100),
    processador      VARCHAR(100),
    memoria_gb       INT,
    armazenamento_gb INT,
    placa_video      VARCHAR(100),   -- só notebooks gamer usam: NULL na maioria
    tela_pol         NUMERIC(3,1)    -- só smartphones usam: NULL na maioria
    -- cores_disponiveis (lista) e entradas (lista) exigiriam MAIS tabelas
);

CREATE TABLE produto_livro (
    produto_id INT PRIMARY KEY REFERENCES produto(id) ON DELETE CASCADE,
    autor      VARCHAR(200),
    isbn       VARCHAR(20) UNIQUE,
    paginas    INT
);

CREATE TABLE produto_roupa (
    produto_id INT PRIMARY KEY REFERENCES produto(id) ON DELETE CASCADE,
    tamanho    VARCHAR(5),
    cor        VARCHAR(50),
    material   VARCHAR(100)
);

-- Avaliações em tabela separada (1:N)
CREATE TABLE avaliacao (
    id         SERIAL PRIMARY KEY,
    produto_id INT NOT NULL REFERENCES produto(id) ON DELETE CASCADE,
    cliente    VARCHAR(100) NOT NULL,
    nota       INT NOT NULL CHECK (nota BETWEEN 1 AND 5),
    comentario TEXT,
    data       TIMESTAMP NOT NULL DEFAULT now()
);

CREATE INDEX ix_produto_categoria_preco ON produto (categoria, preco);
CREATE INDEX ix_avaliacao_produto ON avaliacao (produto_id);

-- Mostrar UM produto completo (o que no MongoDB é um único find_one):
-- precisa saber a categoria antes, ou fazer LEFT JOIN com TODAS as tabelas de categoria.
SELECT p.*, e.*, l.*, r.*, a.cliente, a.nota, a.comentario, a.data
FROM produto p
LEFT JOIN produto_eletronico e ON e.produto_id = p.id
LEFT JOIN produto_livro      l ON l.produto_id = p.id
LEFT JOIN produto_roupa      r ON r.produto_id = p.id
LEFT JOIN avaliacao          a ON a.produto_id = p.id
WHERE p.id = 1;
-- Resultado: uma linha por avaliação, com os dados do produto repetidos em cada uma
-- e várias colunas NULL das categorias que não se aplicam.

-- Equivalente em MongoDB:
--   db.produtos.findOne({ _id: ObjectId("...") })
