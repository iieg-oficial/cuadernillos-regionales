from pipelines.geografia.queries.regional import DETALLES, get_region_indicators


class _Result:
    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return self

    def one(self):
        return self.rows[0]

    def all(self):
        return self.rows


class _Session:
    def __init__(self):
        self.calls = []

    def execute(self, query, params):
        self.calls.append((str(query), params))
        if "ge_regiones" in str(query):
            return _Result([{"clave_region": "01", "nombre_region": "Centro"}])
        return _Result([])


def test_busca_por_nombre_y_usa_la_clave_de_la_db():
    session = _Session()

    scalars, details = get_region_indicators(session, "Centro")

    query, params = session.calls[0]
    assert "nombre_region = :nombre" in query
    assert params == {"nombre": "Centro"}
    assert scalars["clave_region"] == "01"
    assert set(details) == set(DETALLES)
    assert all(params == {"clave": "01"} for _, params in session.calls[1:])
