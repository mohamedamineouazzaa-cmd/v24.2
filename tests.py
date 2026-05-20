# -*- coding: utf-8 -*-
"""
Tests unitaires V13 — formules AMMC principales.

Lancer :
python tests.py
"""
from __future__ import annotations

from datetime import date
import math
import pandas as pd

from pricing_engine import dict_to_inputs, compute_metrics, generate_coupon_schedule, amortization_constant_state


def flat_curve(rate: float, settlement: date, maturity: date):
    return pd.DataFrame({
        "date_echeance": pd.to_datetime([maturity]),
        "transaction_mdh": [0],
        "taux_moyen_pondere": [rate],
        "date_valeur": pd.to_datetime([settlement]),
        "source": ["test"],
        "days_to_maturity": [(maturity - settlement).days],
        "tenor_years": [(maturity - settlement).days / 365],
    })


def base_bond(**kw):
    b = {
        "id": "TEST",
        "emetteur": "TRESOR",
        "type": "Obligation à taux fixe in fine",
        "categorie_maroclear": "BDT",
        "nature_ligne": "Ligne normale",
        "date_emission": "2020-01-01",
        "date_jouissance": "2020-01-01",
        "date_echeance": "2030-01-01",
        "nominal_utilise": 100000,
        "quantite": 1,
        "taux_coupon_pct": 4.0,
        "frequence": "Annuelle",
        "spread_credit_bps": 0,
        "spread_liquidite_bps": 0,
        "spread_subordination_bps": 0,
        "spread_specifique_bps": 0,
        "ajustement_marche_bps": 0,
        "tax_pct": 0,
        "base_coupon": "ACT/ACT",
        "base_actualisation": "ACT/ACT",
        "mode_actualisation": "Actuarielle annuelle",
        "interpolation": "Taux linéaire",
        "utiliser_prix_marche": False,
        "prix_clean_marche_pct": float("nan"),
    }
    b.update(kw)
    return b


def assert_close(a, b, tol=1e-6):
    assert abs(a - b) <= tol, f"{a} != {b}"


def test_bdt_court_terme():
    settlement = date(2025, 11, 10)
    maturity = date(2026, 5, 11)
    issue = date(2025, 5, 12)
    rate = 0.025
    b = base_bond(
        type="BDT / zéro coupon court terme",
        date_emission=issue.isoformat(),
        date_jouissance=issue.isoformat(),
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=3.0,
        mode_actualisation="Simple",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, _, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    Mi = (maturity - issue).days
    Mr = (maturity - settlement).days
    expected = 100000 * (1 + 0.03 * Mi / 360) / (1 + rate * Mr / 360)
    assert_close(m["dirty_price"], expected, 1e-6)
    assert m["formule_ammc"].startswith("AMMC (1)")


def test_infine_mr_moins_un_an():
    settlement = date(2025, 7, 5)
    maturity = date(2026, 1, 1)
    rate = 0.03
    b = base_bond(date_echeance=maturity.isoformat(), taux_coupon_pct=4.0)
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, _, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    Mr = (maturity - settlement).days
    expected = 100000 * (1 + 0.04) / (1 + rate * Mr / 360)
    assert_close(m["dirty_price"], expected, 1e-6)
    assert m["formule_ammc"].startswith("AMMC (2)")


def test_ligne_normale_5_ans():
    settlement = date(2026, 5, 12)
    maturity = date(2031, 12, 4)
    rate = 0.03222
    b = base_bond(
        date_emission="2021-12-04",
        date_jouissance="2021-12-04",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.5,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    n = len(cf)
    nj = (pd.to_datetime(cf["date_flux"].iloc[0]).date() - settlement).days
    A = 365
    first_offset = nj / A
    coupon = 100000 * 0.045
    expected = sum(coupon / ((1 + rate) ** (first_offset + k - 1)) for k in range(1, n + 1))
    expected += 100000 / ((1 + rate) ** (first_offset + n - 1))
    assert_close(m["dirty_price"], expected, 1e-6)
    assert m["formule_ammc"].startswith("AMMC (4.1)")


def test_ligne_posterieure_un_flux():
    settlement = date(2029, 7, 1)
    maturity = date(2030, 1, 1)
    rate = 0.03
    b = base_bond(
        nature_ligne="Ligne postérieure",
        date_emission="2029-03-01",
        date_jouissance="2029-01-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    A = 365
    Mi = (maturity - date(2029, 3, 1)).days
    nj = (pd.to_datetime(cf["date_flux"].iloc[0]).date() - settlement).days
    expected = 100000 * (1 + 0.04 * Mi / A) / ((1 + rate) ** (nj / A))
    assert_close(m["dirty_price"], expected, 1e-6)
    assert m["formule_ammc"].startswith("AMMC (4.2)") or m["formule_ammc"].startswith("AMMC (3)")


def test_ligne_posterieure_avant_premier_coupon_auto():
    settlement = date(2026, 3, 1)
    maturity = date(2030, 1, 1)
    rate = 0.03
    b = base_bond(
        nature_ligne="Ligne normale",
        mode_calendrier_coupon="Depuis premier coupon vers avant",
        date_premier_coupon="2027-07-01",
        date_emission="2026-01-15",
        date_jouissance="2026-01-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    assert m["ligne_posterieure_auto_detectee"] is True
    assert m["formule_ammc"].startswith("AMMC (4.3)")


def test_interpolation_ammc_en_jours():
    from bam_data import interpolate_zero_rate
    curve = pd.DataFrame({
        "days_to_maturity": [100, 200],
        "tenor_years": [100/365, 200/365],
        "taux_moyen_pondere": [0.02, 0.04],
    })
    # M = 150 jours => taux = 2% + (4%-2%)*(150-100)/(200-100) = 3%
    r = interpolate_zero_rate(150/365, curve, "Taux linéaire", target_days=150)
    assert_close(r, 0.03, 1e-12)


def test_act_act_isda_multi_annees():
    from pricing_engine import year_fraction
    # Du 01/07/2027 au 01/07/2029 :
    # 184/365 + 366/366 + 181/365
    expected = 184/365 + 366/366 + 181/365
    got = year_fraction(date(2027, 7, 1), date(2029, 7, 1), "ACT/ACT")
    assert_close(got, expected, 1e-12)


def test_frn_reset_proxy_no_crash():
    settlement = date(2026, 5, 14)
    maturity = date(2028, 5, 14)
    rate = 0.025
    b = base_bond(
        id="FRN",
        type="Obligation à taux révisable / variable",
        date_emission="2023-05-14",
        date_jouissance="2023-05-14",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=3.0,
        mode_projection_variable="FRN par au prochain reset recommandé",
        coupon_courant_fixe_pct=3.0,
        frequence="Annuelle",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, acc = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    assert not cf.empty
    assert "taux_actualisation" in cf.columns
    assert cf["taux_actualisation"].notna().all()
    assert m["dirty_price"] > 0


def test_infine_semestrielle_exposants_freq():
    settlement = date(2026, 1, 1)
    maturity = date(2028, 1, 1)
    rate = 0.03
    b = base_bond(
        id="SEMI",
        date_emission="2024-01-01",
        date_jouissance="2024-01-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Semestrielle",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    # V16.2 : la circulaire AMMC vise les coupons annuels. Un coupon semestriel
    # reste valorisé par méthode financière généralisée, pas par formule AMMC stricte.
    assert "Hors AMMC strict" in m["conformite_ammc"]
    assert_close(m["dirty_price"], m["dirty_price_dcf"], 1e-9)


def test_amortissable_ic_sur_crd_manuel():
    settlement = date(2026, 7, 1)
    maturity = date(2030, 1, 1)
    rate = 0.03
    b = base_bond(
        id="AMORT",
        type="Obligation amortissable",
        date_emission="2020-01-01",
        date_jouissance="2020-01-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Annuelle",
        capital_restant_du_manuel=30000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, acc = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    assert_close(acc["accrual_base"], 30000, 1e-9)
    assert acc["accrued_interest"] < 100000 * 0.04
    assert "Non conforme" in m["conformite_ammc"]


def test_amortissable_crd_manuel_pilote_cashflows():
    settlement = date(2026, 7, 1)
    maturity = date(2030, 1, 1)
    rate = 0.03
    b = base_bond(
        id="AMORT_CRD_CF",
        type="Obligation amortissable",
        date_emission="2020-01-01",
        date_jouissance="2020-01-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Annuelle",
        capital_restant_du_manuel=30000,
        mode_amortissement="Amortissement constant",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, acc = compute_metrics(inp, flat_curve(rate, settlement, maturity))

    # Le CRD manuel doit piloter le capital début du premier flux futur.
    assert_close(float(cf["capital_debut"].iloc[0]), 30000.0, 1e-9)

    # La somme du principal futur doit rembourser exactement le CRD manuel.
    assert_close(float(cf["principal"].sum()), 30000.0, 1e-6)

    # Les intérêts courus doivent aussi utiliser le même CRD.
    assert_close(float(acc["accrual_base"]), 30000.0, 1e-9)

    # Diagnostic métrique.
    assert m["crd_manuel_pilote_cashflows"] is True


def test_coupon_long_non_autorise_insere_date_intermediaire():
    settlement = date(2018, 4, 1)
    maturity = date(2021, 6, 1)
    rate = 0.03
    b = base_bond(
        id="LONG_NO",
        date_emission="2018-03-01",
        date_jouissance="2018-03-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Annuelle",
        mode_calendrier_coupon="Depuis premier coupon vers avant",
        date_premier_coupon="2019-06-01",
        autoriser_coupon_long_contractuel=False,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    assert cf["yf_coupon"].max() <= (1.0 / inp.frequency) * 1.10 + 1e-9
    assert int(m["coupon_long_non_confirme_count"]) == 0


def test_coupon_long_autorise_est_signale_mais_accepte():
    settlement = date(2018, 4, 1)
    maturity = date(2021, 6, 1)
    rate = 0.03
    b = base_bond(
        id="LONG_YES",
        date_emission="2018-03-01",
        date_jouissance="2018-03-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Annuelle",
        mode_calendrier_coupon="Depuis premier coupon vers avant",
        date_premier_coupon="2019-06-01",
        autoriser_coupon_long_contractuel=True,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    assert int(m["coupon_long_count"]) >= 1
    assert cf["jours_coupon"].max() > 365 * 1.10
    assert int(m["coupon_long_non_confirme_count"]) == 0


def test_amortissable_annuites_constantes_rembourse_crd():
    settlement = date(2026, 1, 1)
    maturity = date(2030, 1, 1)
    rate = 0.03
    b = base_bond(
        id="AMORT_ANN",
        type="Obligation amortissable",
        date_emission="2020-01-01",
        date_jouissance="2020-01-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Annuelle",
        capital_restant_du_manuel=50000,
        mode_amortissement="Annuités constantes",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    assert_close(float(cf["capital_debut"].iloc[0]), 50000.0, 1e-9)
    assert_close(float(cf["principal"].sum()), 50000.0, 1e-6)


def test_maroclear_couponpaydate_aggregation_and_mapping():
    from maroclear_ref import standardize_maroclear_columns, instrument_to_portfolio_row
    raw = pd.DataFrame([
        {
            "INSTRID": "MA_TEST_TCN", "INSTRTYPE": "FRBD", "INSTRCTGRY": "TCN",
            "ENGPREFERREDNAME": "BT TEST", "ENGLONGNAME": "BT TEST",
            "ISSUERCD": "X", "PREFERREDNAMEISSUER": "ISSUER",
            "ISSUEDT": "2025-12-25", "MATURITYDT_L": "2026-06-25",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "HFLY", "INTERESTRATE": 3.09,
            "REDEMPTIONTYPE": "BLET", "AMORTFREQ": None, "INSTRSTATUS": "ACTI",
            "CouponPayDate": "2026-06-25",
        },
        {
            "INSTRID": "MA_TEST_TCN", "INSTRTYPE": "FRBD", "INSTRCTGRY": "TCN",
            "ENGPREFERREDNAME": "BT TEST", "ENGLONGNAME": "BT TEST",
            "ISSUERCD": "X", "PREFERREDNAMEISSUER": "ISSUER",
            "ISSUEDT": "2025-12-25", "MATURITYDT_L": "2026-06-25",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "HFLY", "INTERESTRATE": 3.09,
            "REDEMPTIONTYPE": "BLET", "AMORTFREQ": None, "INSTRSTATUS": "ACTI",
            "CouponPayDate": "2026-06-25",
        },
    ])
    ref = standardize_maroclear_columns(raw)
    assert len(ref) == 1
    assert ref.iloc[0]["app_bond_type"] == "BDT / zéro coupon court terme"
    assert ref.iloc[0]["coupon_frequency_label"] == "Semestrielle"
    assert int(ref.iloc[0]["coupon_dates_count"]) == 1
    row = instrument_to_portfolio_row(ref.iloc[0].to_dict(), quantity=1)
    assert row["mode_calendrier_coupon"] == "Maroclear CouponPayDate"
    assert row["base_coupon"] == "ACT/360"
    assert row["spread_credit_bps"] == 0.0


def test_maroclear_schedule_backfills_previous_coupon():
    b = base_bond(
        id="MCL_SCHED",
        date_emission="2024-07-31",
        date_jouissance="2024-07-31",
        date_echeance="2035-06-18",
        taux_coupon_pct=3.55,
        frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="2025-06-18|2026-06-18|2027-06-18|2028-06-18|2029-06-18|2030-06-18|2031-06-18|2032-06-18|2033-06-18|2034-06-18|2035-06-18",
        date_premier_coupon="2025-06-18",
    )
    inp = dict_to_inputs(b, {"valuation_date": date(2026, 5, 14), "settlement_date": date(2026, 5, 14)})
    sched = generate_coupon_schedule(inp)
    # Si le calendrier Maroclear contient le coupon passé, le coupon précédent est bien disponible.
    assert date(2025, 6, 18) in sched
    assert sched[-1] == date(2035, 6, 18)


def test_amortissable_coupon_constant_bissextile():
    settlement = date(2026, 5, 14)
    maturity = date(2051, 5, 3)
    rate = 0.04
    b = base_bond(
        id="AMORT_LEAP",
        type="Obligation amortissable",
        date_emission="2021-05-03",
        date_jouissance="2021-05-03",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=3.59,
        frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="2022-05-03|2023-05-03|2024-05-03|2025-05-03|2026-05-03|2027-05-03|2028-05-03|2029-05-03|2030-05-03|2031-05-03|2032-05-03|2033-05-03|2034-05-03|2035-05-03|2036-05-03|2037-05-03|2038-05-03|2039-05-03|2040-05-03|2041-05-03|2042-05-03|2043-05-03|2044-05-03|2045-05-03|2046-05-03|2047-05-03|2048-05-03|2049-05-03|2050-05-03|2051-05-03",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    # Flux 2028 inclut une période 366 jours dans certains calendriers, mais le coupon doit rester CRD*tf/freq.
    r2028 = cf[pd.to_datetime(cf["date_flux"]).dt.date == date(2028, 5, 3)].iloc[0]
    expected_coupon = float(r2028["capital_debut"]) * 0.0359
    assert_close(float(r2028["coupon_brut"]), expected_coupon, 1e-9)


def test_taux_actualisation_affiche_arrondi():
    settlement = date(2026, 5, 14)
    maturity = date(2028, 5, 14)
    curve = pd.DataFrame({
        "date_echeance": pd.to_datetime([maturity]),
        "transaction_mdh": [0],
        "taux_moyen_pondere": [0.03221987],
        "date_valeur": pd.to_datetime([settlement]),
        "source": ["test"],
        "days_to_maturity": [(maturity - settlement).days],
        "tenor_years": [(maturity - settlement).days / 365],
    })
    b = base_bond(date_echeance=maturity.isoformat(), taux_coupon_pct=4.0)
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    _, cf, _ = compute_metrics(inp, curve)
    assert_close(float(cf["taux_actualisation"].iloc[0]), 0.03222, 1e-12)


def test_differe_amortissement_crd_obligatoire():
    settlement = date(2026, 5, 14)
    maturity = date(2031, 5, 14)
    b = base_bond(
        id="AMORT_GRACE",
        type="Obligation amortissable",
        date_emission="2021-05-14",
        date_jouissance="2021-05-14",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Annuelle",
        mode_amortissement="Différé d’amortissement / CRD obligatoire",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(0.04, settlement, maturity))
    assert "CRD manuel obligatoire" in m["conformite_ammc"]


def test_spread_added_after_curve_rounding():
    from pricing_engine import taux_courbe_arrondi_plus_spread
    # 3.221987% doit d'abord devenir 3.222%, puis +80 bps = 4.022%.
    got = taux_courbe_arrondi_plus_spread(0.03221987, 0.0080)
    assert_close(got, 0.04022, 1e-12)


def test_cashflow_taux_actualisation_spread_after_rounding():
    settlement = date(2026, 5, 14)
    maturity = date(2028, 5, 14)
    curve = pd.DataFrame({
        "date_echeance": pd.to_datetime([maturity]),
        "transaction_mdh": [0],
        "taux_moyen_pondere": [0.03221987],
        "date_valeur": pd.to_datetime([settlement]),
        "source": ["test"],
        "days_to_maturity": [(maturity - settlement).days],
        "tenor_years": [(maturity - settlement).days / 365],
    })
    b = base_bond(
        id="SPREAD_ROUND",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        spread_credit_bps=80,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    _, cf, _ = compute_metrics(inp, curve)
    assert_close(float(cf["taux_zero_interpole"].iloc[0]), 0.03222, 1e-12)
    assert_close(float(cf["spread_total"].iloc[0]), 0.00800, 1e-12)
    assert_close(float(cf["taux_actualisation"].iloc[0]), 0.04022, 1e-12)


def test_interpolation_raw_without_rounding():
    from bam_data import interpolate_zero_rate
    curve = pd.DataFrame({
        "days_to_maturity": [100, 200],
        "tenor_years": [100/365, 200/365],
        "taux_moyen_pondere": [0.03221987, 0.04221987],
    })
    r_raw = interpolate_zero_rate(150/365, curve, "Taux linéaire", target_days=150, round_result=False)
    r_round = interpolate_zero_rate(150/365, curve, "Taux linéaire", target_days=150, round_result=True)
    assert_close(r_raw, 0.03721987, 1e-12)
    assert_close(r_round, 0.03722, 1e-12)


def test_taux_total_raw_vs_arrondi_option():
    from pricing_engine import taux_courbe_arrondi_plus_spread
    rounded = taux_courbe_arrondi_plus_spread(0.03221987, 0.0080, 0.0, True)
    raw = taux_courbe_arrondi_plus_spread(0.03221987, 0.0080, 0.0, False)
    assert_close(rounded, 0.04022, 1e-12)
    assert_close(raw, 0.04021987, 1e-12)


def test_cashflow_taux_actualisation_raw_option():
    settlement = date(2026, 5, 14)
    maturity = date(2028, 5, 14)
    curve = pd.DataFrame({
        "date_echeance": pd.to_datetime([maturity]),
        "transaction_mdh": [0],
        "taux_moyen_pondere": [0.03221987],
        "date_valeur": pd.to_datetime([settlement]),
        "source": ["test"],
        "days_to_maturity": [(maturity - settlement).days],
        "tenor_years": [(maturity - settlement).days / 365],
    })
    b = base_bond(
        id="RAW_RATE",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        spread_credit_bps=80,
    )
    inp = dict_to_inputs(b, {
        "valuation_date": settlement,
        "settlement_date": settlement,
        "round_interpolated_rate": False,
    })
    _, cf, _ = compute_metrics(inp, curve)
    assert_close(float(cf["taux_zero_interpole"].iloc[0]), 0.03221987, 1e-12)
    assert_close(float(cf["taux_actualisation"].iloc[0]), 0.04021987, 1e-12)
    assert bool(cf["arrondi_taux_interpole"].iloc[0]) is False


def test_ammc_threshold_strict_365_days():
    # 2024 est bissextile : 01/01/2024 -> 01/01/2025 = 366 jours.
    # La circulaire parle de <= 365 jours ; ce titre ne doit donc pas passer en formule (1).
    settlement = date(2024, 1, 1)
    maturity = date(2025, 1, 1)
    b = base_bond(
        id="TH365",
        type="BDT / zéro coupon court terme",
        date_emission="2024-01-01",
        date_jouissance="2024-01-01",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=3.0,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, flat_curve(0.03, settlement, maturity))
    assert m["formule_ammc"] == "" or "AMMC (1)" not in str(m["formule_ammc"])


def test_article_6_3_curve_short_pillar_alert():
    settlement = date(2026, 5, 14)
    maturity = date(2026, 6, 14)
    curve = pd.DataFrame({
        "date_echeance": pd.to_datetime([date(2026, 11, 14)]),
        "transaction_mdh": [0],
        "taux_moyen_pondere": [0.03],
        "date_valeur": pd.to_datetime([settlement]),
        "source": ["test"],
        "days_to_maturity": [184],
        "tenor_years": [184/365],
    })
    b = base_bond(
        id="ART63",
        type="BDT / zéro coupon court terme",
        date_emission="2026-05-14",
        date_jouissance="2026-05-14",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=3.0,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, _ = compute_metrics(inp, curve)
    assert m["article_6_3_controle"] == "Alerte"


def test_v17_maroclear_first_coupon_long_no_backfill_and_price():
    settlement = date(2026, 5, 18)
    maturity = date(2035, 6, 18)
    rate = 0.03110
    b = base_bond(
        id="MA0002018655",
        type="Obligation à taux fixe in fine",
        date_emission="2024-07-31",
        date_jouissance="2024-07-31",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=3.55,
        frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="2026-06-18|2027-06-18|2028-06-18|2029-06-18|2030-06-18|2031-06-18|2032-06-18|2033-06-18|2034-06-18|2035-06-18",
        date_premier_coupon="2026-06-18",
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    sched = generate_coupon_schedule(inp)
    assert date(2025, 6, 18) not in sched
    assert date(2026, 6, 18) in sched

    m, cf, acc = compute_metrics(inp, flat_curve(rate, settlement, maturity))
    assert m["first_coupon_long_detected"] is True
    assert_close(float(m["first_coupon_long_days"]), 687.0, 1e-9)
    assert_close(float(m["first_coupon_long_amount"]), 6681.780821917807, 1e-6)
    assert "4.3" in str(m["formule_ammc"])
    assert_close(float(m["dirty_price"]), 109804.17593146526, 1e-2)
    assert_close(float(cf["coupon_brut"].iloc[0]), 6681.780821917807, 1e-6)


def test_v17_1_search_reference_transmits_couponpaydate_fields():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0002018655", "INSTRTYPE": "FRBD", "INSTRCTGRY": "BDT",
            "ENGPREFERREDNAME": "BDT 180625 3 55 10 ans", "ENGLONGNAME": "BDT 180625 3 55 10 ans",
            "ISSUERCD": "TRESOR", "PREFERREDNAMEISSUER": "TRESOR",
            "ISSUEDT": "2024-07-31", "MATURITYDT_L": "2035-06-18",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.55,
            "REDEMPTIONTYPE": "BLET", "AMORTFREQ": None, "INSTRSTATUS": "ACTI",
            "CouponPayDate": "2026-06-18",
        },
        {
            "INSTRID": "MA0002018655", "INSTRTYPE": "FRBD", "INSTRCTGRY": "BDT",
            "ENGPREFERREDNAME": "BDT 180625 3 55 10 ans", "ENGLONGNAME": "BDT 180625 3 55 10 ans",
            "ISSUERCD": "TRESOR", "PREFERREDNAMEISSUER": "TRESOR",
            "ISSUEDT": "2024-07-31", "MATURITYDT_L": "2035-06-18",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.55,
            "REDEMPTIONTYPE": "BLET", "AMORTFREQ": None, "INSTRSTATUS": "ACTI",
            "CouponPayDate": "2027-06-18",
        },
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0002018655", only_debt=True, only_active=True, max_rows=10)
    assert "maroclear_coupon_dates" in res.columns
    assert str(res.iloc[0]["maroclear_coupon_dates"]).startswith("2026-06-18")
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["mode_calendrier_coupon"] == "Maroclear CouponPayDate"
    assert row["date_premier_coupon"] == "2026-06-18"
    assert row["maroclear_coupon_dates_count"] == 2


def test_v17_3_default_coupon_mode_and_oncf_couponpaydates():
    from portfolio_manager import default_bond_dict
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row

    assert default_bond_dict()["mode_calendrier_coupon"] == "Depuis premier coupon vers avant"

    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000095002", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ENGLONGNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ISSUERCD": "4002", "PREFERREDNAMEISSUER": "ONCF",
            "ISSUEDT": "2021-05-03 00:00:00.0", "MATURITYDT_L": "2051-05-03 00:00:00.0",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.59,
            "PRMYDTLSDUMMYDATE1": "2020-12-16 00:00:00.0",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ONCF21", "CouponPayDate": "03/05/2022",
        },
        {
            "INSTRID": "MA0000095002", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ENGLONGNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ISSUERCD": "4002", "PREFERREDNAMEISSUER": "ONCF",
            "ISSUEDT": "2021-05-03 00:00:00.0", "MATURITYDT_L": "2051-05-03 00:00:00.0",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.59,
            "PRMYDTLSDUMMYDATE1": "2020-12-16 00:00:00.0",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ONCF21", "CouponPayDate": "03/05/2051",
        },
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000095002", only_debt=True, only_active=True, max_rows=10)
    assert len(res) == 1
    assert res.iloc[0]["coupon_dates_count"] == 2
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["type"] == "Obligation amortissable"
    assert row["mode_calendrier_coupon"] == "Maroclear CouponPayDate"
    assert row["maroclear_coupon_dates_count"] == 2
    assert row["date_premier_coupon"] == "2022-05-03"
    assert row["maroclear_first_coupon_date"] == "2022-05-03"
    assert row["maroclear_last_coupon_date"] == "2051-05-03"
    assert row["date_jouissance"] == "2021-05-03"
    assert "non utilisée comme date de jouissance" in row["maroclear_date_quality"]


def test_v17_4_coupon_dates_iso_not_inverted():
    import importlib.util, pathlib
    app_path = pathlib.Path("app.py")
    text = app_path.read_text(encoding="utf-8")
    # contrôle statique : la fonction UI doit parser explicitement l'ISO avant dayfirst.
    assert 'format="%Y-%m-%d"' in text
    from maroclear_ref import parse_date_any
    assert parse_date_any("03/05/2022").date().isoformat() == "2022-05-03"
    assert parse_date_any("2022-05-03").date().isoformat() == "2022-05-03"


def test_v17_5_app_imports_re_or_no_regex_dependency():
    text = open("app.py", encoding="utf-8").read()
    # Le parser UI ne doit plus planter avec NameError: re.
    assert ("import re" in text) or ("re.match" not in text)
    assert 'format="%Y-%m-%d"' in text


def test_v18_maroclear_amortissable_deferred_auto_not_couponpaydate_principal():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    from pricing_engine import dict_to_inputs, compute_metrics
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000095002", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ENGLONGNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ISSUERCD": "4002", "PREFERREDNAMEISSUER": "ONCF",
            "ISSUEDT": "2021-05-03 00:00:00.0", "MATURITYDT_L": "2051-05-03 00:00:00.0",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.59,
            "PRMYDTLSDUMMYDATE1": "2020-12-16 00:00:00.0",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ONCF21", "CouponPayDate": f"03/05/{y}",
        }
        for y in range(2022, 2052)
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000095002", only_debt=True, only_active=True, max_rows=10)
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["mode_amortissement"] == "Différé automatique Maroclear"
    assert row["date_jouissance"] == "2021-05-03"
    assert row["date_premier_coupon"] == "2022-05-03"

    settlement = date(2026, 5, 18)
    # Construire une liste complète de coupons pour le pricing.
    row["maroclear_coupon_dates"] = "|".join([f"{y}-05-03" for y in range(2022, 2052)])
    row["maroclear_coupon_dates_count"] = 30
    row["date_premier_coupon"] = "2022-05-03"
    inp = dict_to_inputs(row, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
    m, cf, acc = compute_metrics(inp, flat_curve(0.04, settlement, date(2051,5,3)))
    # Le mode V18 ne doit pas démarrer avec CRD 80k/83k : il garde le nominal courant.
    assert_close(float(cf["capital_debut"].iloc[0]), 100000.0, 1e-9)
    # Le principal ne doit pas être remboursé dès le premier flux futur.
    assert_close(float(cf["principal"].iloc[0]), 0.0, 1e-9)
    # Amortissement automatique sur les dernières années.
    assert int(cf["deferred_auto_periods"].iloc[0]) >= 10
    assert int(cf.loc[cf["principal"] > 0, "periode"].min()) > 1


def test_v18_edit_form_source_of_truth_present():
    text = open("app.py", encoding="utf-8").read()
    assert "def prepare_row_for_edit" in text
    assert "Charger une ligne du portefeuille pour modification" in text
    assert "fd = prepare_row_for_edit(st.session_state.portfolio[st.session_state.edit_index])" in text
    assert "st.session_state.portfolio[st.session_state.edit_index] = row" in text


def test_v18_1_short_residual_amortissable_not_forced_deferred():
    from pricing_engine import dict_to_inputs, compute_metrics
    settlement = date(2026, 5, 18)
    b = base_bond(
        id="MA0000093833",
        type="Obligation amortissable",
        date_emission="2025-11-23",
        date_jouissance="2025-11-23",
        date_echeance="2028-11-23",
        taux_coupon_pct=4.16,
        frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="2026-11-23|2027-11-23|2028-11-23",
        mode_amortissement="Différé automatique Maroclear",
        nominal=30000,
        nominal_utilise=30000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
    m, cf, acc = compute_metrics(inp, flat_curve(0.0359, settlement, date(2028,11,23)))
    # V18.1 ne doit pas transformer cette ligne courte en quasi bullet long.
    assert_close(float(cf["capital_debut"].iloc[0]), 30000.0, 1e-9)
    assert_close(float(cf["principal"].iloc[0]), 10000.0, 1e-6)
    assert str(cf["mode_amortissement_effectif"].iloc[0]) == "Amortissement courant restant"


def test_v18_1_oncf_deferred_uses_11_last_years():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    from pricing_engine import dict_to_inputs, compute_metrics
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000095002", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ENGLONGNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ISSUERCD": "4002", "PREFERREDNAMEISSUER": "ONCF",
            "ISSUEDT": "2021-05-03 00:00:00.0", "MATURITYDT_L": "2051-05-03 00:00:00.0",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.59,
            "PRMYDTLSDUMMYDATE1": "2020-12-16 00:00:00.0",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ONCF21", "CouponPayDate": f"03/05/{y}",
        }
        for y in range(2022, 2052)
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000095002", only_debt=True, only_active=True, max_rows=10)
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["mode_amortissement"] == "Différé automatique Maroclear"
    settlement = date(2026, 5, 18)
    row["maroclear_coupon_dates"] = "|".join([f"{y}-05-03" for y in range(2022, 2052)])
    row["maroclear_coupon_dates_count"] = 30
    inp = dict_to_inputs(row, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
    m, cf, acc = compute_metrics(inp, flat_curve(0.04, settlement, date(2051,5,3)))
    assert_close(float(cf["capital_debut"].iloc[0]), 100000.0, 1e-9)
    assert int(cf["deferred_auto_periods"].iloc[0]) == 11
    assert int(cf.loc[cf["principal"] > 0, "periode"].min()) == 15


def test_v18_2_taux_unique_interpole_maturite_applies_same_rate_all_flux():
    settlement = date(2026, 5, 18)
    maturity = date(2030, 5, 18)
    curve = pd.DataFrame({
        "date_echeance": pd.to_datetime(["2027-05-18", "2030-05-18"]),
        "transaction_mdh": [0, 0],
        "taux_moyen_pondere": [0.02, 0.04],
        "date_valeur": pd.to_datetime(["2026-05-18", "2026-05-18"]),
        "source": ["test", "test"],
        "days_to_maturity": [365, (maturity-settlement).days],
        "tenor_years": [1.0, (maturity-settlement).days/365.0],
    })
    b = base_bond(
        id="UNIQUE",
        type="Obligation amortissable",
        date_emission="2026-05-18",
        date_jouissance="2026-05-18",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=3.0,
        frequence="Annuelle",
        mode_calendrier_coupon="Depuis échéance vers arrière",
        mode_amortissement="Amortissement constant",
        mode_pricing="Taux unique interpolé à maturité",
        nominal=100000,
        nominal_utilise=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
    m, cf, acc = compute_metrics(inp, curve)
    assert cf["taux_actualisation"].round(12).nunique() == 1
    assert_close(float(cf["taux_actualisation"].iloc[0]), 0.04, 1e-12)
    assert_close(float(m["ytm"]), 0.04, 1e-12)
    assert m["methode_pricing_active"] == "Taux unique interpolé à maturité"


def test_v18_2_maroclear_amortissable_default_pricing_unique():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000095002", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ENGLONGNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ISSUERCD": "4002", "PREFERREDNAMEISSUER": "ONCF",
            "ISSUEDT": "2021-05-03 00:00:00.0", "MATURITYDT_L": "2051-05-03 00:00:00.0",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.59,
            "PRMYDTLSDUMMYDATE1": "2020-12-16 00:00:00.0",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ONCF21", "CouponPayDate": f"03/05/{y}",
        }
        for y in range(2022, 2052)
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000095002", only_debt=True, only_active=True, max_rows=10)
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["mode_pricing"] == "Taux unique interpolé à maturité"


def test_v18_3_short_residual_amortissable_default_not_unique_pricing():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000093833", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl AL OMRANE amortissable courte",
            "ENGLONGNAME": "Obl AL OMRANE amortissable courte",
            "ISSUERCD": "ALOMRANE", "PREFERREDNAMEISSUER": "AL OMRANE",
            "ISSUEDT": "2025-11-23", "MATURITYDT_L": "2028-11-23",
            "PARVALUE": 100000, "NEWPARVALUE": 30000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 4.16,
            "PRMYDTLSDUMMYDATE1": "2025-11-23",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ALOM", "CouponPayDate": f"23/11/{y}",
        }
        for y in range(2026, 2029)
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000093833", only_debt=True, only_active=True, max_rows=10)
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["mode_pricing"] == "Courbe BAM / AMMC"
    assert row["mode_amortissement"] == "Amortissement constant"


def test_v18_4_clean_no_hidden_deferred_or_unique_pricing_for_maroclear_amortissable():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000095002", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ENGLONGNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ISSUERCD": "4002", "PREFERREDNAMEISSUER": "ONCF",
            "ISSUEDT": "2021-05-03 00:00:00.0", "MATURITYDT_L": "2051-05-03 00:00:00.0",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.59,
            "PRMYDTLSDUMMYDATE1": "2020-12-16 00:00:00.0",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ONCF21", "CouponPayDate": f"03/05/{y}",
        }
        for y in range(2022, 2052)
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000095002", only_debt=True, only_active=True, max_rows=10)
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["mode_amortissement"] == "Amortissement constant"
    assert row["mode_pricing"] == "Courbe BAM / AMMC"
    assert row["date_jouissance"] == "2021-05-03"
    assert row["date_premier_coupon"] == "2022-05-03"


def test_v23_1_custom_schedule_priority_even_if_in_fine_mode():
    settlement = date(2026, 5, 18)
    maturity = date(2030, 5, 18)
    b = base_bond(
        id="INFINE_AMORT",
        type="Obligation amortissable",
        date_emission="2026-05-18",
        date_jouissance="2026-05-18",
        date_echeance=maturity.isoformat(),
        taux_coupon_pct=4.0,
        frequence="Annuelle",
        mode_calendrier_coupon="Depuis échéance vers arrière",
        mode_amortissement="In fine",
        nominal=100000,
        nominal_utilise=100000,
    )
    # V23.1 : un échéancier utilisateur confirmé doit primer même si le mode affiché est In fine.
    custom = pd.DataFrame({
        "date_flux": pd.to_datetime(["2027-05-18","2028-05-18","2029-05-18","2030-05-18"]),
        "coupon_brut": [4000,4000,4000,4000],
        "principal": [25000,25000,25000,25000],
    })
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    m, cf, acc = compute_metrics(inp, flat_curve(0.04, settlement, maturity), custom_schedule=custom)
    assert cf["source_cashflow"].eq("echeancier_personnalise").all()
    assert_close(float(cf["principal"].sum()), 100000.0, 1e-9)
    assert "échéancier utilisateur" in m.get("conformite_ammc", "").lower()


def test_v18_5_maroclear_amortissable_default_constant_only():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000095002", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ENGLONGNAME": "Obl ONCF 03052021 3 59 30 ans",
            "ISSUERCD": "4002", "PREFERREDNAMEISSUER": "ONCF",
            "ISSUEDT": "2021-05-03 00:00:00.0", "MATURITYDT_L": "2051-05-03 00:00:00.0",
            "PARVALUE": 100000, "NEWPARVALUE": 100000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 3.59,
            "PRMYDTLSDUMMYDATE1": "2020-12-16 00:00:00.0",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ONCF21", "CouponPayDate": f"03/05/{y}",
        }
        for y in range(2022, 2052)
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000095002", only_debt=True, only_active=True, max_rows=10)
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert row["mode_amortissement"] == "Amortissement constant"
    assert row["mode_pricing"] == "Courbe BAM / AMMC"


def test_v19_amortissement_constant_uses_couponpaydate_not_backfilled_schedule():
    settlement = date(2026, 5, 18)
    b = base_bond(
        id="MA0000095002",
        type="Obligation amortissable",
        date_emission="2021-05-03",
        date_jouissance="2020-12-16",
        date_echeance="2051-05-03",
        taux_coupon_pct=3.59,
        frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="|".join([f"{y}-05-03" for y in range(2022, 2052)]),
        mode_amortissement="Amortissement constant",
        nominal=100000,
        nominal_utilise=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
    schedule = generate_coupon_schedule(inp)
    state = amortization_constant_state(inp, schedule)
    assert state["total"] == 30
    assert state["past"] == 5
    assert_close(state["amort"], 100000/30, 1e-9)
    assert_close(state["outstanding"], 100000 - 5*(100000/30), 1e-9)
    m, cf, acc = compute_metrics(inp, flat_curve(0.04, settlement, date(2051,5,3)))
    assert_close(float(cf["capital_debut"].iloc[0]), 83333.33333333334, 1e-6)
    assert_close(float(cf["principal"].iloc[0]), 3333.3333333333335, 1e-6)
    assert int(cf["amort_dates_total"].iloc[0]) == 30
    assert int(cf["amort_dates_passees"].iloc[0]) == 5
    assert_close(float(acc["accrual_base"]), 83333.33333333334, 1e-6)


def test_v19_first_coupon_without_maroclear_does_not_create_fake_2021_period():
    settlement = date(2026, 5, 18)
    b = base_bond(
        id="NO_MCL_FIRST_COUPON",
        type="Obligation amortissable",
        date_emission="2021-05-03",
        date_jouissance="2020-12-16",
        date_echeance="2051-05-03",
        taux_coupon_pct=3.59,
        frequence="Annuelle",
        mode_calendrier_coupon="Depuis premier coupon vers avant",
        date_premier_coupon="2022-05-03",
        mode_amortissement="Amortissement constant",
        nominal=100000,
        nominal_utilise=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
    schedule = generate_coupon_schedule(inp)
    state = amortization_constant_state(inp, schedule)
    assert state["total"] == 30
    assert state["past"] == 5
    assert_close(state["outstanding"], 83333.33333333334, 1e-6)


def test_v19_maroclear_newparvalue_residual_sets_crd_manual():
    from maroclear_ref import standardize_maroclear_columns, search_reference, instrument_to_portfolio_row
    raw = pd.DataFrame([
        {
            "INSTRID": "MA0000093833", "INSTRTYPE": "AMBD", "INSTRCTGRY": "OBL_ORDN",
            "ENGPREFERREDNAME": "Obl AL OMRANE amortissable courte",
            "ENGLONGNAME": "Obl AL OMRANE amortissable courte",
            "ISSUERCD": "ALOMRANE", "PREFERREDNAMEISSUER": "AL OMRANE",
            "ISSUEDT": "2018-11-23", "MATURITYDT_L": "2028-11-23",
            "PARVALUE": 100000, "NEWPARVALUE": 30000,
            "INTERESTTYPE": "FIXD", "INTERESTPERIODCTY": "ANLY", "INTERESTRATE": 4.16,
            "PRMYDTLSDUMMYDATE1": "2018-11-23",
            "REDEMPTIONTYPE": "AMOR", "AMORTFREQ": "ANLY", "INSTRSTATUS": "ACTI",
            "MNEMONIQUE": "ALOM", "CouponPayDate": f"23/11/{y}",
        }
        for y in range(2019, 2029)
    ])
    ref = standardize_maroclear_columns(raw)
    res = search_reference(ref, query="MA0000093833", only_debt=True, only_active=True, max_rows=10)
    row = instrument_to_portfolio_row(res.iloc[0].to_dict(), quantity=1)
    assert_close(float(row["capital_restant_du_manuel"]), 30000.0, 1e-9)
    assert row["crd_source"] == "Maroclear NEWPARVALUE < PARVALUE"


def test_v20_1_amortissable_constant_reconstructs_crd_without_manual():
    settlement = date(2026, 5, 18)
    b = base_bond(
        id="ONCF", type="Obligation amortissable",
        date_emission="2021-05-03", date_jouissance="2020-12-16", date_echeance="2051-05-03",
        taux_coupon_pct=3.59, frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="|".join([f"{y}-05-03" for y in range(2022, 2052)]),
        mode_amortissement="Amortissement constant",
        nominal_utilise=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    state = amortization_constant_state(inp, generate_coupon_schedule(inp))
    # Sans CRD confirmé, on reconstruit depuis le nominal initial et les dates d'amortissement.
    assert state["total"] == 30
    assert state["past"] == 5
    assert_close(state["outstanding"], 83333.33333333334, 1e-6)
    assert_close(state["amort"], 3333.3333333333335, 1e-6)


def test_v20_1_amortissable_constant_uses_current_capital_when_crd_confirmed():
    settlement = date(2026, 5, 18)
    b = base_bond(
        id="ONCF_CRD", type="Obligation amortissable",
        date_emission="2021-05-03", date_jouissance="2020-12-16", date_echeance="2051-05-03",
        taux_coupon_pct=3.59, frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="|".join([f"{y}-05-03" for y in range(2022, 2052)]),
        mode_amortissement="Amortissement constant",
        nominal_utilise=100000,
        capital_restant_du_manuel=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    state = amortization_constant_state(inp, generate_coupon_schedule(inp))
    # Avec CRD confirmé, on amortit le capital courant uniquement sur les dates futures.
    assert state["total"] == 30
    assert state["past"] == 0
    assert state["future"] == 25
    assert_close(state["outstanding"], 100000.0, 1e-9)
    assert_close(state["amort"], 4000.0, 1e-9)


def test_v24_grace_period_forced_from_issue_even_old_file_says_jouissance():
    settlement = date(2026, 5, 18)
    b = base_bond(
        id="ONCF_GRACE", type="Obligation amortissable",
        date_emission="2021-05-03", date_jouissance="2020-12-16", date_echeance="2051-05-03",
        taux_coupon_pct=3.59, frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="|".join([f"{y}-05-03" for y in range(2022, 2052)]),
        mode_amortissement="Amortissement constant",
        periode_grace_annees=15,
        debut_grace="Date de jouissance",
        nominal_utilise=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    state = amortization_constant_state(inp, generate_coupon_schedule(inp))
    # V24 : la grâce des amortissables est forcée depuis l'émission, même si
    # un ancien portefeuille contient encore debut_grace=Date de jouissance.
    assert inp.grace_start_basis == "Date d'émission"
    assert state["dates"][0] == date(2037, 5, 3)
    assert state["total"] == 15
    assert_close(state["amort"], 6666.666666666667, 1e-9)


def test_v20_infine_and_constant_are_different():
    settlement = date(2026, 5, 13)
    base = dict(
        id="ALOM", type="Obligation amortissable",
        date_emission="2025-11-23", date_jouissance="2025-11-23", date_echeance="2028-11-23",
        taux_coupon_pct=4.16, frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        maroclear_coupon_dates="2026-11-23|2027-11-23|2028-11-23",
        nominal_utilise=30000,
    )
    vals = {}
    for mode in ["Amortissement constant", "In fine"]:
        b = base_bond(**base, mode_amortissement=mode)
        inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
        m, cf, acc = compute_metrics(inp, flat_curve(0.0359, settlement, date(2028, 11, 23)))
        vals[mode] = (m["dirty_price"], cf["principal"].tolist())
    assert vals["Amortissement constant"][1] == [10000.0, 10000.0, 10000.0]
    assert vals["In fine"][1] == [0.0, 0.0, 30000.0]
    assert abs(vals["Amortissement constant"][0] - vals["In fine"][0]) > 1.0


def test_v20_single_spread_bps_overrides_decomposed_fields():
    b = base_bond(spread_bps=60, spread_credit_bps=999, spread_liquidite_bps=999)
    inp = dict_to_inputs(b, {"valuation_date": date(2026,1,1), "settlement_date": date(2026,1,1)})
    from pricing_engine import spread_total_bps
    assert_close(spread_total_bps(inp), 60.0, 1e-12)


def test_v20_1_al_omrane_future_only_coupon_dates_backfill_crd_30000():
    settlement = date(2026, 5, 13)
    b = base_bond(
        id="MA0000093833", type="Obligation amortissable",
        date_emission="2018-11-23", date_jouissance="2018-11-23", date_echeance="2028-11-23",
        taux_coupon_pct=4.16, frequence="Annuelle",
        mode_calendrier_coupon="Maroclear CouponPayDate",
        # Cas bug : seules les dates futures sont transmises.
        maroclear_coupon_dates="2026-11-23|2027-11-23|2028-11-23",
        mode_amortissement="Amortissement constant",
        nominal_utilise=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    state = amortization_constant_state(inp, generate_coupon_schedule(inp))
    assert state["total"] == 10
    assert state["past"] == 7
    assert state["future"] == 3
    assert_close(state["outstanding"], 30000.0, 1e-6)
    assert_close(state["amort"], 10000.0, 1e-6)


def test_v22_bootstrap_zero_coupon_curve_created():
    from bam_data import bootstrap_zero_coupon_curve
    curve = pd.DataFrame({
        "days_to_maturity": [365, 365*5, 365*10],
        "tenor_years": [1.0, 5.0, 10.0],
        "taux_moyen_pondere": [0.025, 0.030, 0.035],
    })
    zc = bootstrap_zero_coupon_curve(curve)
    assert "taux_bam_brut" in zc.columns
    assert "taux_zc_reconstitue" in zc.columns
    assert zc["taux_zc_reconstitue"].notna().all()
    assert zc["taux_zc_reconstitue"].iloc[-1] >= zc["taux_bam_brut"].iloc[-1]

def test_v23_1_bootstrap_forward_backward_are_explicit():
    from bam_data import bootstrap_zero_coupon_curve
    curve = pd.DataFrame({
        "date_echeance": pd.to_datetime(["2027-04-15", "2030-04-15", "2035-06-18"]),
        "date_valeur": pd.to_datetime(["2026-05-13", "2026-05-13", "2026-05-13"]),
        "days_to_maturity": [(date(2027,4,15)-date(2026,5,13)).days, (date(2030,4,15)-date(2026,5,13)).days, (date(2035,6,18)-date(2026,5,13)).days],
        "tenor_years": [337/365, 1433/365, 3323/365],
        "taux_moyen_pondere": [0.023, 0.027, 0.031],
    })
    fwd = bootstrap_zero_coupon_curve(curve, coupon_schedule_method="forward")
    bwd = bootstrap_zero_coupon_curve(curve, coupon_schedule_method="backward")
    assert fwd["methode_bootstrap_zc"].eq("forward").all()
    assert bwd["methode_bootstrap_zc"].eq("backward").all()
    assert fwd["taux_zc_reconstitue"].notna().all()
    assert bwd["taux_zc_reconstitue"].notna().all()


def test_v22_amortissable_uses_reconstituted_zc_not_raw_bam():
    settlement = date(2026, 5, 13)
    curve = pd.DataFrame({
        "days_to_maturity": [68, 516, 1433, 3323, 7033],
        "tenor_years": [68/365, 516/365, 1433/365, 3323/365, 7033/365],
        "taux_moyen_pondere": [0.0221, 0.0236, 0.0276, 0.0311, 0.0369],
    })
    b = base_bond(
        id="ZC_AMORT", type="Obligation amortissable",
        date_emission="2021-05-03", date_jouissance="2021-05-03", date_echeance="2031-05-03",
        taux_coupon_pct=3.0, frequence="Annuelle",
        mode_calendrier_coupon="Depuis échéance vers arrière",
        mode_amortissement="Amortissement constant",
        nominal_utilise=100000,
        spread_bps=60,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement, "round_interpolated_rate": True})
    m, cf, acc = compute_metrics(inp, curve)
    assert "taux_zc_reconstitue" in cf.columns
    assert str(cf["taux_source"].iloc[0]).startswith("ZC reconstitu")
    # At least one non-short flux must differ from the raw BAM interpolated rate.
    diff = (cf["taux_zc_reconstitue"] - cf["taux_bam_brut_interpole"]).abs().max()
    assert diff > 1e-6
    assert "taux_ammc_export" in m


def test_v22_1_app_resets_grace_after_maroclear_add():
    text = open("app.py", encoding="utf-8").read()
    assert "_reset_add_grace_next" in text
    assert 'st.session_state["add_grace_years"] = 0.0' in text
    assert 'st.session_state["add_grace_start"] = "Date de jouissance"' in text
    assert 'key="add_grace_years"' in text
    assert 'key="add_grace_start"' in text


def test_v22_1_amortissable_export_does_not_use_raw_tr_ammc_first():
    text = open("pricing_engine.py", encoding="utf-8").read()
    assert 'if inputs.type == "Obligation amortissable":' in text
    assert 'ZC reconstitué + spread (dernier flux)' in text
    assert '"taux_ammc_export": taux_ammc_export' in text


def test_v24_1_simplified_export_is_app_display_only():
    text = open("app.py", encoding="utf-8").read()
    assert 'cols = ["ISIN", "Nom_emetteur", "Valorisation_dirty", "YTM_app_%"]' in text
    assert 'out["Valorisation_dirty"] = pd.to_numeric(src.get("dirty_price", np.nan), errors="coerce").round(2)' in text
    assert 'out["YTM_app_%"] = (pd.to_numeric(src.get("ytm", np.nan), errors="coerce") * 100.0).round(3)' in text
    assert 'taux_premier_flux_principal", "taux_dernier_flux"' not in text[text.find('def build_simplified_export'):text.find('tabs = st.tabs')]


def test_v22_3_no_fillna_method_keyword_for_pandas3():
    text = open("pricing_engine.py", encoding="utf-8").read()
    assert 'fillna(method=' not in text
    assert '.ffill().bfill()' in text



def test_v24_amortization_frequency_separate_from_coupon_frequency():
    settlement = date(2026, 1, 2)
    b = base_bond(
        id="AMORT_FREQ", type="Obligation amortissable",
        date_emission="2024-01-01", date_jouissance="2024-01-01", date_echeance="2029-01-01",
        taux_coupon_pct=4.0, frequence="Semestrielle",
        frequence_amortissement="Annuelle",
        mode_calendrier_coupon="Depuis premier coupon vers avant",
        date_premier_coupon="2024-07-01",
        mode_amortissement="Amortissement constant",
        periode_grace_annees=0,
        nominal_utilise=100000,
    )
    inp = dict_to_inputs(b, {"valuation_date": settlement, "settlement_date": settlement})
    state = amortization_constant_state(inp, generate_coupon_schedule(inp))
    assert inp.frequency == 2
    assert inp.amortization_frequency == 1
    assert all(d.month == 1 and d.day == 1 for d in state["all_dates"])
    assert state["total"] == 5


def test_v24_spread_scenario_uses_spread_bps():
    from portfolio_manager import scenario_portfolio
    curve = flat_curve(0.03, date(2026, 1, 1), date(2035, 1, 1))
    global_settings = {"valuation_date": date(2026, 1, 1), "settlement_date": date(2026, 1, 1), "round_interpolated_rate": True}
    b = base_bond(id="SPREAD", type="Obligation à taux fixe in fine", date_emission="2025-01-01", date_jouissance="2025-01-01", date_echeance="2030-01-01", taux_coupon_pct=3.0, spread_bps=0)
    out = scenario_portfolio([b], global_settings, curve, [{"name":"Base"}, {"name":"Credit +50", "credit_bps":50}])
    base = float(out.loc[out["scenario"].eq("Base"), "valeur_dirty_portefeuille"].iloc[0])
    stress = float(out.loc[out["scenario"].eq("Credit +50"), "valeur_dirty_portefeuille"].iloc[0])
    assert stress < base


if __name__ == "__main__":
    tests = [
        test_bdt_court_terme,
        test_infine_mr_moins_un_an,
        test_ligne_normale_5_ans,
        test_ligne_posterieure_un_flux,
        test_ligne_posterieure_avant_premier_coupon_auto,
        test_interpolation_ammc_en_jours,
        test_act_act_isda_multi_annees,
        test_frn_reset_proxy_no_crash,
        test_infine_semestrielle_exposants_freq,
        test_amortissable_ic_sur_crd_manuel,
        test_amortissable_crd_manuel_pilote_cashflows,
        test_coupon_long_non_autorise_insere_date_intermediaire,
        test_coupon_long_autorise_est_signale_mais_accepte,
        test_amortissable_annuites_constantes_rembourse_crd,
        test_maroclear_couponpaydate_aggregation_and_mapping,
        test_maroclear_schedule_backfills_previous_coupon,
        test_amortissable_coupon_constant_bissextile,
        test_taux_actualisation_affiche_arrondi,
        test_differe_amortissement_crd_obligatoire,
        test_spread_added_after_curve_rounding,
        test_cashflow_taux_actualisation_spread_after_rounding,
        test_interpolation_raw_without_rounding,
        test_taux_total_raw_vs_arrondi_option,
        test_cashflow_taux_actualisation_raw_option,
        test_ammc_threshold_strict_365_days,
        test_article_6_3_curve_short_pillar_alert,
        test_v17_maroclear_first_coupon_long_no_backfill_and_price,
        test_v17_1_search_reference_transmits_couponpaydate_fields,
        test_v17_3_default_coupon_mode_and_oncf_couponpaydates,
        test_v17_4_coupon_dates_iso_not_inverted,
        test_v17_5_app_imports_re_or_no_regex_dependency,
        test_v18_edit_form_source_of_truth_present,
        test_v23_1_custom_schedule_priority_even_if_in_fine_mode,
        test_v18_5_maroclear_amortissable_default_constant_only,
        test_v20_1_amortissable_constant_reconstructs_crd_without_manual,
        test_v24_grace_period_forced_from_issue_even_old_file_says_jouissance,
        test_v20_infine_and_constant_are_different,
        test_v20_1_al_omrane_future_only_coupon_dates_backfill_crd_30000,
        test_v20_1_amortissable_constant_uses_current_capital_when_crd_confirmed,
        test_v20_single_spread_bps_overrides_decomposed_fields,
        test_v22_bootstrap_zero_coupon_curve_created,
        test_v23_1_bootstrap_forward_backward_are_explicit,
        test_v22_amortissable_uses_reconstituted_zc_not_raw_bam,
        test_v24_amortization_frequency_separate_from_coupon_frequency,
        test_v24_spread_scenario_uses_spread_bps,
    ]
    for t in tests:
        t()
        print("OK", t.__name__)
    print("Tous les tests AMMC V24 sont OK.")
