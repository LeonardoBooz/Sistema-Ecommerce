"""Modelos de entrada da API (validação feita pelo Pydantic antes de chegar ao banco)."""

from typing import Any

from pydantic import BaseModel, Field, field_validator


def _checar_chaves(valor: Any) -> Any:
    """Impede chaves que o MongoDB interpreta como operadores ($) ou caminhos (.)."""
    if isinstance(valor, dict):
        for chave, v in valor.items():
            if not chave or chave.startswith("$") or "." in chave:
                raise ValueError(f"nome de atributo inválido: {chave!r}")
            _checar_chaves(v)
    elif isinstance(valor, list):
        for v in valor:
            _checar_chaves(v)
    return valor


class ProdutoIn(BaseModel):
    nome: str = Field(min_length=1, max_length=200)
    categoria: str = Field(min_length=1, max_length=50, pattern=r"^[a-z0-9_-]+$")
    preco: float = Field(ge=0)
    estoque: int = Field(ge=0)
    descricao: str = Field(default="", max_length=2000)
    atributos: dict[str, Any] = Field(default_factory=dict)

    @field_validator("atributos")
    @classmethod
    def valida_atributos(cls, v):
        return _checar_chaves(v)

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "nome": "Camiseta Básica Algodão",
                    "categoria": "roupas",
                    "preco": 49.9,
                    "estoque": 40,
                    "descricao": "Camiseta 100% algodão",
                    "atributos": {"tamanho": "M", "cor": "preta", "material": "algodão"},
                }
            ]
        }
    }


class ProdutoPatch(BaseModel):
    """Atualização parcial. Em `atributos`, cada chave é alterada individualmente;
    valor `null` remove o atributo do documento."""

    nome: str | None = Field(default=None, min_length=1, max_length=200)
    categoria: str | None = Field(default=None, min_length=1, max_length=50, pattern=r"^[a-z0-9_-]+$")
    preco: float | None = Field(default=None, ge=0)
    estoque: int | None = Field(default=None, ge=0)
    descricao: str | None = Field(default=None, max_length=2000)
    atributos: dict[str, Any] | None = None

    @field_validator("atributos")
    @classmethod
    def valida_atributos(cls, v):
        return _checar_chaves(v)

    model_config = {
        "json_schema_extra": {
            "examples": [{"preco": 3299.9, "atributos": {"memoria_gb": 16, "armazenamento_gb": None}}]
        }
    }


class AvaliacaoIn(BaseModel):
    cliente: str = Field(min_length=1, max_length=100)
    nota: int = Field(ge=1, le=5)
    comentario: str = Field(default="", max_length=1000)
