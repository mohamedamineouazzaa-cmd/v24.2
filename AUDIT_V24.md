# Audit V24 — valorisation obligataire Maroc / AMMC

## Objectif
Supprimer les biais cachés et corriger les bugs restants identifiés dans V23.1, surtout bootstrap ZC, interpolation, amortissement et scénarios.

## Corrections réalisées

### 1. Grâce amortissable forcée depuis l'émission
- `dict_to_inputs()` force `grace_start_basis = "Date d'émission"` pour toute obligation amortissable.
- `grace_end_date()` ignore désormais les anciens fichiers contenant `debut_grace = Date de jouissance`.
- Test ajouté : `test_v24_grace_period_forced_from_issue_even_old_file_says_jouissance`.

### 2. Fréquence d'amortissement séparée de la fréquence coupon
- Nouveau champ `amortization_frequency` dans `BondInputs`.
- Nouveau champ portefeuille `frequence_amortissement`.
- Les lignes Maroclear reprennent `amort_frequency` dans `frequence_amortissement`.
- Si coupon semestriel mais amortissement annuel, le principal n'est plus remboursé à chaque coupon.
- Test ajouté : `test_v24_amortization_frequency_separate_from_coupon_frequency`.

### 3. Stress crédit corrigé
- `scenario_portfolio()` modifie maintenant `spread_bps` en priorité.
- L'ancien champ `spread_credit_bps` est encore mis à jour uniquement pour traçabilité.
- Test ajouté : `test_v24_spread_scenario_uses_spread_bps`.

### 4. Import `re` corrigé dans `bam_data.py`
- La détection dynamique d'URL CSV BAM n'a plus de dépendance manquante.

### 5. Alertes fortes anti-biais
- Les cash-flows tracent maintenant : `extrapolation_courbe`, `courbe_dates_melangees`, `courbe_max_days`, `jours_flux_actualisation`.
- `validate_valuation_summary()` remonte une ERREUR si :
  - la courbe contient plusieurs dates de valeur ;
  - un flux dépasse le dernier pilier de courbe.

### 6. Export / libellés
- L'export synthétique conserve `ammc` comme taux utile.
- Pour les amortissables, ce taux est le taux du premier flux avec principal, pas le YTM ni le dernier flux.

## Bootstrap ZC
- Aucun `ZC_BOOTSTRAP_BLEND_ALPHA`.
- Aucun coefficient calibré sur ONCF ou une valeur cible.
- Bootstrap forward/backward sélectionnable par titre.
- Hypothèse explicitement tracée : taux BAM traités comme taux de référence/par rates annuels, faute de prix/coupons exacts des BDT dans le CSV BAM.

## Tests exécutés
- `python -m py_compile *.py` : OK
- `python tests.py` : OK, tous les tests AMMC V24 passent.

## Smoke test ONCF 13/05/2026, spread 60 bps, grâce 15 ans depuis émission
Avec le fichier BAM fourni et mode strict 13/05/2026 :

- Forward : dirty ≈ 91 838,91 MAD ; taux 1er principal ≈ 3,939 %.
- Backward : dirty ≈ 91 899,73 MAD ; taux 1er principal ≈ 3,930 %.

Ces résultats ne forcent pas 92 114 MAD. L'écart indique une différence de convention/méthode de reconstitution ZC avec l'outil du gérant, pas un calibrage caché dans V24.
