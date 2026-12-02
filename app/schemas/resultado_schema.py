from marshmallow import EXCLUDE, Schema, ValidationError, fields, pre_load, validate, validates_schema

OBRIGATORIO = {
    "required": "Campo obrigatório.",
    "null": "Campo obrigatório.",
}

_MAPA_STATUS_RESULTADO = {
    "pendente": "Pendente",
    "atingido": "Atingido",
    "superado": "Superado",
    "não atingido": "Não atingido",
    "nao atingido": "Não atingido",
    "nao_atingido": "Não atingido",
}
STATUS_RESULTADO = ("Pendente", "Atingido", "Superado", "Não atingido")


class _ResultadoBaseSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    @pre_load
    def normalizar(self, dados, **kwargs):
        if not isinstance(dados, dict):
            return dados
        out = {k: v.strip() if isinstance(v, str) else v for k, v in dados.items()}
        if "esperado" in out and "valor_esperado" not in out:
            out["valor_esperado"] = out.pop("esperado")
        if "alcancado" in out and "valor_alcancado" not in out:
            out["valor_alcancado"] = out.pop("alcancado")
        if isinstance(out.get("status"), str):
            chave = out["status"].strip().casefold()
            out["status"] = _MAPA_STATUS_RESULTADO.get(chave, out["status"])
        return out


class ResultadoCriarSchema(_ResultadoBaseSchema):
    id_projeto = fields.Int(required=True, strict=True, error_messages=OBRIGATORIO,
                            validate=validate.Range(min=1, error="Informe um projeto válido."))
    id_mvp = fields.Int(load_default=None, allow_none=True, strict=True,
                        validate=validate.Range(min=1, error="Informe um MVP válido."))
    indicador = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=150))
    valor_esperado = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=200))
    valor_alcancado = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=200))
    status = fields.Str(
        load_default="Pendente",
        validate=validate.OneOf(STATUS_RESULTADO, error="Status inválido. Use: " + ", ".join(STATUS_RESULTADO) + "."))
    descricao = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=5000))
    observacao = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=5000))

    @validates_schema
    def exigir_descricao_ou_indicador(self, dados, **kwargs):
        if not dados.get("descricao") and not dados.get("indicador"):
            raise ValidationError(
                {"descricao": ["Informe a descrição ou o indicador do resultado."]})


class ResultadoAtualizarSchema(_ResultadoBaseSchema):
    id_mvp = fields.Int(allow_none=True, strict=True, validate=validate.Range(min=1))
    indicador = fields.Str(allow_none=True, validate=validate.Length(max=150))
    valor_esperado = fields.Str(allow_none=True, validate=validate.Length(max=200))
    valor_alcancado = fields.Str(allow_none=True, validate=validate.Length(max=200))
    status = fields.Str(
        validate=validate.OneOf(STATUS_RESULTADO, error="Status inválido. Use: " + ", ".join(STATUS_RESULTADO) + "."))
    descricao = fields.Str(validate=validate.Length(min=3, max=5000))
    observacao = fields.Str(allow_none=True, validate=validate.Length(max=5000))

    @validates_schema
    def exigir_campo(self, dados, **kwargs):
        if not dados:
            raise ValidationError({"_schema": ["Informe ao menos um campo válido para atualizar."]})


class ResultadoFiltroSchema(_ResultadoBaseSchema):
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    page_size = fields.Int(load_default=10, validate=validate.Range(min=1, max=100))
    id_projeto = fields.Int(validate=validate.Range(min=1))
    id_mvp = fields.Int(validate=validate.Range(min=1))
    status = fields.Str(validate=validate.OneOf(STATUS_RESULTADO))
    q = fields.Str(validate=validate.Length(max=100))


class EvidenciaResultadoCriarSchema(_ResultadoBaseSchema):
    titulo = fields.Str(required=True, error_messages=OBRIGATORIO,
                        validate=validate.Length(min=2, max=150))
    descricao = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=5000))
    url_anexo = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=500))
