from marshmallow import EXCLUDE, Schema, ValidationError, fields, pre_load, validate, validates_schema

OBRIGATORIO = {
    "required": "Campo obrigatório.",
    "null": "Campo obrigatório.",
}

_MAPA_STATUS_MVP = {
    "planejado": "planejado",
    "em_andamento": "em_andamento",
    "validado": "validado",
    "nao_validado": "nao_validado",
    "em andamento": "Em andamento",
    "meta atingida": "Meta atingida",
    "meta não atingida": "Meta não atingida",
    "meta nao atingida": "Meta não atingida",
}
STATUS_MVP = tuple(_MAPA_STATUS_MVP.values())


class _MvpBaseSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    @pre_load
    def normalizar(self, dados, **kwargs):
        if not isinstance(dados, dict):
            return dados
        out = {k: v.strip() if isinstance(v, str) else v for k, v in dados.items()}
        if "prazo" in out and "data_prazo" not in out:
            out["data_prazo"] = out.pop("prazo")
        if "criterioSucesso" in out and "criterio_sucesso" not in out:
            out["criterio_sucesso"] = out.pop("criterioSucesso")
        if isinstance(out.get("status"), str):
            chave = out["status"].strip().casefold()
            out["status"] = _MAPA_STATUS_MVP.get(chave, out["status"])
        return out


class MvpCriarSchema(_MvpBaseSchema):
    id_projeto = fields.Int(required=True, strict=True, error_messages=OBRIGATORIO,
                            validate=validate.Range(min=1, error="Informe um projeto válido."))
    objetivo_hipotese = fields.Str(allow_none=True, validate=validate.Length(max=5000))
    objetivo = fields.Str(allow_none=True, validate=validate.Length(max=5000))
    hipotese = fields.Str(allow_none=True, validate=validate.Length(max=5000))
    criterio_sucesso = fields.Str(allow_none=True, validate=validate.Length(max=5000))
    metrica = fields.Str(allow_none=True, validate=validate.Length(max=200))
    data_prazo = fields.Date(allow_none=True)
    status = fields.Str(
        load_default="planejado",
        validate=validate.OneOf(STATUS_MVP, error="Status de MVP inválido."))
    resultado_validacao = fields.Str(allow_none=True, validate=validate.Length(max=5000))

    @validates_schema
    def exigir_objetivo_ou_hipotese(self, dados, **kwargs):
        if not any((dados.get("objetivo_hipotese"), dados.get("objetivo"), dados.get("hipotese"))):
            raise ValidationError(
                {"objetivo_hipotese": ["Informe o objetivo ou a hipótese do MVP."]})


class MvpAtualizarSchema(_MvpBaseSchema):
    objetivo_hipotese = fields.Str(validate=validate.Length(min=3, max=5000))
    objetivo = fields.Str(allow_none=True, validate=validate.Length(max=5000))
    hipotese = fields.Str(allow_none=True, validate=validate.Length(max=5000))
    criterio_sucesso = fields.Str(allow_none=True, validate=validate.Length(max=5000))
    metrica = fields.Str(allow_none=True, validate=validate.Length(max=200))
    data_prazo = fields.Date(allow_none=True)
    status = fields.Str(validate=validate.OneOf(STATUS_MVP, error="Status de MVP inválido."))
    resultado_validacao = fields.Str(allow_none=True, validate=validate.Length(max=5000))

    @validates_schema
    def exigir_campo(self, dados, **kwargs):
        if not dados:
            raise ValidationError({"_schema": ["Informe ao menos um campo válido para atualizar."]})


class MvpFiltroSchema(_MvpBaseSchema):
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    page_size = fields.Int(load_default=10, validate=validate.Range(min=1, max=100))
    id_projeto = fields.Int(validate=validate.Range(min=1))
    status = fields.Str(validate=validate.OneOf(STATUS_MVP, error="Status de MVP inválido."))
    q = fields.Str(validate=validate.Length(max=100))


class EvidenciaMvpCriarSchema(_MvpBaseSchema):
    titulo = fields.Str(required=True, error_messages=OBRIGATORIO,
                        validate=validate.Length(min=2, max=150))
    descricao = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=5000))
    url_anexo = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=500))
