from app.db import engine, one


def test_seed():
    with engine.connect() as c:
        assert one(c, "select count(distinct customer) n from orders")["n"] == 2
        assert one(c, "select vector_dims('[1,2]'::vector) n")["n"] == 2
