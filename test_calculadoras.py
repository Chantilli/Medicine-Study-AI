import pytest

from calculadoras_clinicas import (
    calcular_aclaramiento_creatinina,
    calcular_dosis_por_peso,
    calcular_egfr_ckd_epi,
    calcular_imc,
    calcular_superficie_corporal,
    obtener_ajuste_renal,
)


def test_imc_normal():
    assert calcular_imc(70, 175)["valor"] == 22.9


def test_imc_error_peso_negativo():
    assert "error" in calcular_imc(-5, 175)


def test_superficie_corporal_mosteller():
    resultado = calcular_superficie_corporal(70, 175)
    assert resultado["valor"] == pytest.approx(1.84, abs=0.01)


def test_aclaramiento_rechaza_datos_invalidos():
    assert "error" in calcular_aclaramiento_creatinina(
        edad=-1, peso_kg=70, creatinina_mg_dl=1, sexo="M", altura_cm=175
    )


def test_egfr_ckd_epi_restringe_la_ecuacion_adulta_sin_tope_superior_arbitrario():
    assert "error" in calcular_egfr_ckd_epi(17, 1, "M")
    assert "error" not in calcular_egfr_ckd_epi(18, 1, "M")
    assert "error" not in calcular_egfr_ckd_epi(150, 1, "M")


@pytest.mark.parametrize("valor", [float("nan"), float("inf"), float("-inf"), "nan", "inf", True])
def test_calculadoras_rechazan_valores_no_finitos_o_tipos_invalidos(valor):
    assert "error" in calcular_imc(valor, 175)
    assert "error" in calcular_superficie_corporal(70, valor)
    assert "error" in calcular_aclaramiento_creatinina(50, valor, 1, "M")
    assert "error" in calcular_egfr_ckd_epi(50, valor, "M")
    assert "error" in calcular_dosis_por_peso(70, valor)
    assert "error" in obtener_ajuste_renal("metformina", valor)


@pytest.mark.parametrize(
    "tomas",
    [0, -1, 0.5, 1.2, float("inf"), "no numérico", True],
)
def test_dosis_rechaza_tomas_invalidas_sin_redondear(tomas):
    resultado = calcular_dosis_por_peso(70, 10, tomas_por_dia=tomas)
    assert "error" in resultado


@pytest.mark.parametrize(
    "opciones",
    [
        {"dosis_max_mg": "no numérico"},
        {"dosis_max_mg": 0},
        {"dosis_max_mg": float("nan")},
        {"dosis_min_mg": -1},
        {"dosis_min_mg": float("inf")},
        {"dosis_min_mg": 200, "dosis_max_mg": 100},
    ],
)
def test_dosis_rechaza_limites_invalidos(opciones):
    assert "error" in calcular_dosis_por_peso(70, 10, **opciones)


def test_dosis_divide_por_tomas_enteras_y_omite_opcionales_vacios():
    resultado = calcular_dosis_por_peso(70, 10, tomas_por_dia="2")
    assert resultado["dosis_total_mg"] == 700.0
    assert resultado["dosis_por_toma_mg"] == 350.0
    assert resultado["tomas_por_dia"] == 2
    assert "dosis_por_toma_mg" not in calcular_dosis_por_peso(
        70, 10, tomas_por_dia=" "
    )


def test_calculadoras_rechazan_resultados_fuera_del_rango_seguro():
    assert "error" in calcular_imc(70, 1e-200)
    assert "error" in calcular_superficie_corporal(1e308, 1e308)
    assert "error" in calcular_aclaramiento_creatinina(
        50, 1e308, 1e-308, "M"
    )
    assert "error" in calcular_egfr_ckd_epi(1e308, 1, "M")
    assert "error" in calcular_dosis_por_peso(1e308, 1e308)
    assert "error" in calcular_aclaramiento_creatinina(140, 70, 1, "M")
    assert "error" in obtener_ajuste_renal("metformina", -1)
    assert "error" in calcular_dosis_por_peso(70, 10, tomas_por_dia=1e20)
    assert "error" in calcular_dosis_por_peso(0.001, 0.001)
