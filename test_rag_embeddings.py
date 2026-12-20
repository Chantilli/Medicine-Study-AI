import sqlite3

import database


def _assert_fragment_user_index(db_path):
    with sqlite3.connect(db_path) as conn:
        indexes = {
            row[1]: row
            for row in conn.execute("PRAGMA index_list(fragmentos)").fetchall()
        }
        assert "idx_fragmentos_usuario" in indexes
        columns = conn.execute(
            "PRAGMA index_info(idx_fragmentos_usuario)"
        ).fetchall()
        assert [row[2] for row in columns] == ["usuario_id"]
        plan = conn.execute(
            "EXPLAIN QUERY PLAN "
            "SELECT fuente, texto, vector, tipo_texto FROM fragmentos WHERE usuario_id = ?",
            (7,),
        ).fetchall()
        assert any("idx_fragmentos_usuario" in row[3] for row in plan)


def test_inicializacion_crea_indice_de_fragmentos_en_base_nueva(tmp_path, monkeypatch):
    db_path = tmp_path / "fresh.sqlite"
    monkeypatch.setattr(database, "DB_PATH", db_path)

    database.inicializar_db()
    database.inicializar_db()

    _assert_fragment_user_index(db_path)


def test_inicializacion_migra_fragmentos_existentes_sin_perder_datos(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "legacy.sqlite"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE fragmentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                fuente TEXT,
                texto TEXT,
                vector BLOB,
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            "INSERT INTO fragmentos (usuario_id, fuente, texto, vector) "
            "VALUES (?, ?, ?, ?)",
            (7, "notas.pdf", "contenido", b"vector"),
        )
    monkeypatch.setattr(database, "DB_PATH", db_path)

    database.inicializar_db()

    with sqlite3.connect(db_path) as conn:
        fragmento = conn.execute(
            "SELECT usuario_id, fuente, texto, vector, tipo_texto "
            "FROM fragmentos"
        ).fetchone()
    assert fragmento == (7, "notas.pdf", "contenido", b"vector", "normal")
    _assert_fragment_user_index(db_path)
