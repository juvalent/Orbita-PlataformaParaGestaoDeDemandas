from marshmallow import EXCLUDE, Schema, fields, validate


class AuditoriaFiltroSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    page_size = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    modulo = fields.Str(validate=validate.Length(max=50))
    entidade = fields.Str(validate=validate.Length(max=50))
    acao = fields.Str(validate=validate.Length(max=50))
    id_usuario = fields.Int(validate=validate.Range(min=1))
    data_inicio = fields.DateTime()
    data_fim = fields.DateTime()
    q = fields.Str(validate=validate.Length(max=100))
