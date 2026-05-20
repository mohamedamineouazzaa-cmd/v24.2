# Streamlit Obligations Maroc — V24 CLEAN — V23.1

## V24 CLEAN — corrections anti-biais

- Grâce amortissable forcée depuis la date d'émission, y compris pour anciens portefeuilles.
- Fréquence d'amortissement séparée de la fréquence coupon.
- Stress crédit corrigé sur `spread_bps`.
- Alertes fortes pour courbe mélangée et extrapolation au-delà du dernier pilier.
- Bootstrap ZC forward/backward sans alpha ni calibrage titre.


## Corrections V23.1
- Bootstrap zéro-coupon sans coefficient caché, avec choix explicite `forward` / `backward` par titre.
- Défaut demandé : bootstrap `forward`.
- Échéancier personnalisé prioritaire dès qu'il est activé, même si le mode affiché est `In fine` ou `Amortissement constant`.
- Pour les amortissables, le début de grâce est forcé automatiquement sur la date d'émission.
- Export amortissable : taux du premier flux avec principal, taux du dernier flux et moyenne PV séparés.



## V23 CLEAN — bootstrap ZC sans biais caché

- Suppression du coefficient `ZC_BOOTSTRAP_BLEND_ALPHA` : plus aucun coefficient calibré sur ONCF ou sur un résultat cible.
- Bootstrap zéro-coupon refait avec des dates de coupons réelles entre la date de valeur BAM et l’échéance du point de courbe.
- Interpolation des facteurs d’actualisation en log-DF pendant la reconstitution de la courbe.
- Méthode de courbe par défaut : `Strict : dernière date commune`, pour éviter de mélanger des points du 13/05/2026 avec des points du 18/05/2026.
- Correction Maroclear : `PRMYDTLSDUMMYDATE1` n’écrase plus la date d’émission lorsqu’elle est antérieure à `ISSUEDT`. Pour ONCF MA0000095002, la date de jouissance retenue redevient 03/05/2021.
- Les exports V23 gardent la séparation `taux_bam_brut_interpole`, `taux_zc_reconstitue`, `spread_total`, `taux_actualisation`.

# Valorisation Obligataire Maroc - Valorisation Obligataire Maroc avec Référentiel Maroclear

## Nouveautés V5
- Intégration du fichier REP MCL Maroclear.
- Recherche par ISIN, mnémonique, émetteur, catégorie et type de taux.
- Mapping automatique Maroclear → type d'obligation dans l'application.
- Ajout direct d'un titre Maroclear au portefeuille.
- Import d'un portefeuille simple par ISIN puis enrichissement via Maroclear.
- Contrôles qualité du référentiel.
- Courbe BAM automatique + cache + historique.
- Spreads décomposés : crédit, liquidité, subordination, spécifique, ajustement marché.
- Échéancier personnalisé.
- Taux variables par table période par période.
- Dashboard portefeuille, buckets de maturité, contributions duration / PVBP.
- Stress tests : parallèle, steepening, flattening.
- Exports Excel et PDF.

## Lancement

Depuis le dossier qui contient app.py :

```cmd
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Avec Python 3.13 :

```cmd
C:\Users\pc\AppData\Local\Programs\Python\Python313\python.exe -m pip install -r requirements.txt
C:\Users\pc\AppData\Local\Programs\Python\Python313\python.exe -m streamlit run app.py
```

## Workflow recommandé
1. Onglet Courbe BAM : récupérer la courbe ou uploader une courbe.
2. Onglet Référentiel Maroclear : uploader le fichier REP MCL.
3. Onglet Recherche & ajout titre : chercher ISIN / mnémonique / émetteur.
4. Ajouter le titre au portefeuille.
5. Compléter quantité, spread et prix marché.
6. Analyser valorisation, risques, stress tests et exports.

## Fichiers modèles inclus
- modele_portefeuille_simple_isin.csv
- modele_echeancier_personnalise.csv
- modele_taux_variables.csv
- sample_courbe_bam.csv


## Correction V5.1
- Correction de l'erreur `AttributeError: 'float' object has no attribute 'pie'`.
- Protection contre l'ajout accidentel de titres déjà échus depuis Maroclear.
- Intérêts courus mis à zéro pour les titres déjà échus à la date de règlement.


## Optimisation V5.2
- Création d'une colonne `search_blob` pré-calculée dans le référentiel Maroclear.
- Recherche vectorisée avec `str.contains(..., regex=False)` au lieu de `apply()` ligne par ligne.
- Cache Streamlit de la lecture du fichier REP MCL.
- Suppression du gros menu déroulant des émetteurs, remplacé par un filtre texte rapide.
- Filtre `Non échus seulement` pour éviter les titres arrivés à maturité.
- Limitation paramétrable du nombre de résultats affichés.

## Nouveautés V6
- Gestion intelligente des nominaux Maroclear : PARVALUE, NEWPARVALUE, ISSUESIZE, ISSUECAPITAL.
- Séparation entre nominal Maroclear et nominal utilisé dans la valorisation.
- Choix du nominal lors de l'ajout Maroclear : Auto, PARVALUE, NEWPARVALUE, 100 000 MAD, ou manuel.
- Alertes pour nominal atypique sans bloquer la valorisation.
- Traitement spécial FPCT, obligations convertibles, amortissables et titres échus.
- Ajout du nominal total détenu = nominal utilisé × quantité.
- Nouvel onglet Calcul & formules avec les formules de valorisation par type d'obligation.
- Export Excel enrichi avec une feuille Formules.


## Correction V6.1
- Correction critique de la génération des coupons futurs.
- Le premier coupon futur utilise maintenant la date de coupon précédente réelle, pas la date d'émission.
- Ajout de contrôles `max_yf_coupon`, `first_coupon_yf`, `first_coupon_brut`.
- Correction du calcul `market_dirty_value` : le prix marché n'est utilisé que si le prix clean marché est strictement positif.
- Ajout d'alertes si le clean price dépasse 130% du nominal sur des obligations classiques.
- Rubrique Calcul & formules enrichie avec les formules réglementaires de référence AMMC/CDVM.


## Nouveautés V7
- Valorisation taux variable plus fiable sans import d'échéancier Excel.
- Ajout des dates avancées : date de jouissance, premier coupon, coupon précédent saisi, prochain coupon saisi.
- Gestion des cas : règlement avant jouissance, premier coupon court/long, coupon courant connu, titre échu.
- Ajout des dates de fixing : dernier fixing, prochain fixing.
- Ajout des modes de projection taux variable :
  1. Coupon courant fixé puis projection courbe
  2. Coupon courant constant jusqu'échéance
  3. Taux Maroclear/coupon facial constant
  4. Taux référence manuel constant + marge
  5. Courbe BAM + marge
- Le coupon Maroclear est utilisé comme coupon courant fixé par défaut pour les titres à taux variable importés depuis Maroclear.
- Formules enrichies dans la rubrique Calcul & formules.


## Nouveautés V8
- Nouveau mode recommandé pour les obligations à taux variable : `FRN par au prochain reset recommandé`.
- Ce mode valorise le coupon courant jusqu’au prochain reset et suppose un retour proche du pair au reset.
- Le prix clean d’une FRN devient naturellement proche de 100% si la marge contractuelle est cohérente avec le spread exigé.
- Conservation des autres modes : projection courbe, coupon courant constant, taux Maroclear constant, taux manuel + marge.
- Ajout d’alertes si une FRN sort trop loin du pair (<90% ou >110%).
- Formules enrichies dans l’onglet Calcul & formules.


## Nouveautés V9
- Nom d'application simplifié : Valorisation Obligataire Maroc.
- Suppression des messages explicatifs de version dans l'interface.
- Ajout d'une rubrique d'échéancier directement dans l'application.
- Construction d'un échéancier sans Excel : in fine, amortissement constant, zéro coupon ou manuel.
- Tableau éditable Streamlit : date_flux, coupon, principal, type_flux.
- Activation/suppression d'un échéancier personnalisé par obligation.
- Alerte FPCT reformulée avec une action claire : confirmer la structure dans la rubrique Saisie & échéancier.


## Correctifs V9.1
- Sélection Maroclear rendue plus robuste.
- Amortissement constant corrigé : basé sur le nombre total de périodes contractuelles, pas seulement les flux futurs.
- Capital restant dû ajusté pour les obligations amortissables déjà en vie.
- Intérêts courus FRN corrigés avec la table de taux variable lorsqu’elle est fournie.
- ACT/ACT traité en approche ICMA pour les périodes coupon.
- Remplacement de `pd.io.common.StringIO` par `io.StringIO`.
- Conversion des taux BAM plus robuste avec analyse de colonne.
- Alerte forte si la courbe utilisée est l’échantillon local et non une courbe BAM confirmée.
- Stress-tests ajustés pour les titres callable, puttable et convertibles de manière simplifiée.
- Ajout du mode d’actualisation dans le formulaire.


## Nouveautés V10
- Ergonomie simplifiée de l’échéancier.
- L’échéancier n’est plus saisi dans un bloc séparé encombrant.
- Les paramètres de taux variable se modifient directement après sélection du titre dans l’onglet Valorisation détaillée.
- Chaque titre dispose de sa propre table de taux variables et de son propre échéancier.
- Pré-remplissage automatique depuis les flux calculés ou les paramètres du titre.
- Édition contextuelle des FPCT, amortissables, structurés et FRN.
- Audit des intérêts courus ajouté dans la fiche de valorisation détaillée.


## V10.1
- Rubrique Calcul & formules réécrite dans un style plus naturel et plus orienté utilisateur.
- Suppression des formulations de version dans le bouton d’export.
- Le bouton Excel devient : Télécharger l’export Excel complet.
- Le rapport PDF est plus détaillé :
  - paramètres de valorisation ;
  - méthodologie ;
  - KPIs ;
  - résumé des titres ;
  - contributions au risque ;
  - scénarios ;
  - courbe utilisée ;
  - extrait des cash-flows ;
  - alertes, erreurs et points de contrôle.


## V10.2
- Correction de la gestion des courbes BAM uploadées.
- La courbe uploadée est maintenant stockée en session et prioritaire si activée.
- Ajout d'un statut clair : courbe uploadée active, courbe BAM automatique ou échantillon local.
- Ajout d'un modèle CSV de courbe BAM téléchargeable.
- Si le fichier uploadé n'est pas reconnu, l'application affiche les colonnes détectées.
- L'application ne revient plus silencieusement à l'échantillon local quand l'upload échoue.
- Export Excel/PDF bloqué si la courbe active est l'échantillon local.


## V10.3
- Lecture corrigée du CSV officiel BAM contenant deux lignes de titre avant l’en-tête.
- Détection automatique de la ligne d’en-tête `Date d'échéance;Transaction;Taux moyen pondéré;Date de la valeur`.
- Suppression automatique de la ligne `Total`.
- Support renforcé des taux au format `2,210 %`.


## V11
- Ajout d'une méthode réglementaire AMMC stricte pour les cas standards.
- Correction BDT court terme : numérateur = N*(1+tf*Mi/360).
- Correction obligations in fine avec maturité résiduelle <= 1 an : coupon annuel complet si Mi > 1 an.
- Correction lignes postérieures <= 1 an : coupon calculé sur Mi/A.
- Pour in fine > 1 an : prix AMMC avec taux unique interpolé à la maturité du titre.
- Ajout des colonnes de contrôle : prix_ammc, dirty_price_dcf, ecart_app_vs_dcf, formule_ammc, taux_ammc.
- Affichage de la méthode appliquée dans Valorisation détaillée.

## V11.1
- Correction de la formule AMMC (4) pour les obligations in fine de maturité résiduelle > 1 an.
- Utilise un taux unique, un premier décalage nj/A jusqu'au prochain coupon, puis des périodes annuelles entières.


## V12 — Conformité AMMC renforcée
- Ajout du champ `nature_ligne` : ligne normale / ligne postérieure.
- Ajout du champ `structure_flux_confirmee`.
- Ajout des formules AMMC pour lignes postérieures :
  - formule 4.2 : ligne postérieure avec un seul flux ;
  - formule 4.3 : ligne postérieure avant premier coupon avec plusieurs flux.
- Ajout d’un statut de conformité par titre :
  - Conforme AMMC ;
  - Conforme avec hypothèses contractuelles ;
  - Conforme avec échéancier utilisateur ;
  - Indicatif / hors périmètre.
- Scénarios de stress alignés avec la méthode de pricing active via `compute_metrics`.
- Stress crédit séparé via `credit_bps`.
- Ajout du mode FRN `Projection forwards + marge`.
- FPCT sans échéancier confirmé marqué comme indicatif / non conforme strict.


## V12.1
- Correction du coupon unitaire AMMC pour les obligations fixes in fine.
- Le coupon d'une obligation fixe in fine est désormais constant par période :
  `coupon = nominal × taux facial / fréquence`.
- Les années bissextiles ne gonflent plus le coupon annuel à 366/365.
- La formule AMMC 4.1 utilise directement le coupon unitaire constant.
- Test de référence MA0002008029 : dirty ≈ 113 234,2532 et clean % ≈ 111,2740%.


## V12.2
- Seuil court terme corrigé : l'application utilise maintenant une année calendaire avec `relativedelta(years=1)`, pas un simple seuil de 366 jours.
- Prix net fiscal AMMC corrigé : le net suit la même formule AMMC que le brut, avec fiscalité appliquée aux coupons/intérêts.
- Alerte opérationnelle si une ligne semble postérieure mais que le champ Nature de ligne reste à Ligne normale.
- Spread crédit par défaut mis à 0 bps pour les nouveaux titres et les ajouts Maroclear.
- Suppression de l'onglet Calcul & formules.
- Suppression de l'affichage comparatif DCF vs AMMC dans l'interface : l'app affiche les valeurs retenues.


## V12.3
- Correction ergonomique : dans l'ajout Maroclear, le champ `Spread crédit bps` vaut maintenant 0 par défaut.
- Correction ergonomique : dans la saisie manuelle, le fallback du spread crédit vaut maintenant 0 par défaut.
- Les titres nouvellement ajoutés ne prennent plus 40 bps automatiquement.


## V12.4
- Interpolation des taux arrondie à 3 chiffres après la virgule en pourcentage.
  Exemple : 3,221987% devient 3,222%.
- Le taux AMMC final après spread est également arrondi à 3 décimales en pourcentage.
- Les taux affichés dans l'interface utilisent 3 décimales.


## V13
- Détection automatique des lignes postérieures quand le premier coupon est supérieur à une période normale × 1,1.
- Ajout d'un fichier `tests.py` avec 5 cas AMMC de référence.
- Parallélisation de la valorisation ligne par ligne avec ThreadPoolExecutor.
- Cache Streamlit de la valorisation du portefeuille par hash JSON du portefeuille, dates, courbe et échéanciers.
- Détection dynamique de l'URL CSV BAM dans le HTML au lieu de dépendre uniquement du hash hardcodé.
- Stockage local SQLite des courbes BAM récupérées via `bam_db.py`.
- Fallback sur la dernière courbe SQLite si BAM est indisponible.
- Helpers de courbe de prime de risque par émetteur dans `maroclear_ref.py`.
- Ajout des métriques `zspread_market_bps` et `oas_bps`.
- Validation dates plus visible dans le formulaire.
- Rapport PDF enrichi avec traçabilité AMMC : formule, taux, Mi/Mr/nj, comparaison AMMC/DCF pour audit.
- Dossier `pages/` ajouté comme structure de migration multipage Streamlit.


## V13.1
- Correction du comptage des points de courbe BAM.
- Ajout du choix `Base de calcul des maturités` :
  - Date valeur BAM : conserve les points de la courbe tels que publiés par BAM.
  - Date de valeur souhaitée : mode strict/backtesting pouvant exclure les maturités très courtes.
- Suppression du `drop_duplicates` sur tenor_years seul.
- Ajout d'un diagnostic de sélection de courbe : lignes brutes, lignes après mode, points utilisés, lignes exclues.


## V13.3
- Correction fondamentale de l’interpolation AMMC : interpolation linéaire en jours de maturité, pas en fractions d’années.
  Formule : tr = t1 + (t2 - t1) × (M - M1) / (M2 - M1).
- Les appels AMMC utilisent maintenant target_days = maturité résiduelle exacte en jours.
- Les cash-flows DCF utilisent aussi target_days = date_flux - date_règlement pour l’interpolation.
- Correction ACT/ACT fallback : passage à ACT/ACT ISDA multi-années.
- Correction du reste de logique cash-flow : le test `<= 366 jours` est remplacé par `within_one_calendar_year(...)`.
- Ajout de tests unitaires pour interpolation en jours et ACT/ACT ISDA.


## V14
- Correction critique FRN : `taux_actu` est maintenant défini dans `build_frn_reset_proxy_cashflow`.
- Correction AMMC 4.1 pour coupons non annuels : exposants en `first_offset + (k-1)/fréquence`.
- Correction AMMC 4.3 ligne postérieure : coupon périodique = `N*tf/fréquence` et exposants corrigés.
- Sensibilités : calcul sur ±10 bps et désactivation de l’arrondi de taux dans `price_from_cf` pour éviter les effets d’arrondi.
- Amortissables : intérêts courus calculés sur le capital restant dû, avec support d’un `CRD manuel amortissable`.
- Amortissables sans échéancier contractuel : statut `Non conforme — échéancier contractuel requis`.
- Saisie : affichage immédiat des résultats dans le même onglet après ajout/modification du titre.
- Tests V14 ajoutés : FRN reset, in fine semestriel, IC amortissable sur CRD.


## V14.1
- Correction amortissables : le `CRD manuel amortissable` pilote désormais tout l'échéancier futur.
- Si CRD manuel > 0 :
  - capital_debut du premier flux = CRD manuel ;
  - amortissement futur = CRD manuel / nombre de flux futurs restants ;
  - coupons futurs calculés sur le CRD restant ;
  - somme des principaux futurs = CRD manuel ;
  - intérêts courus calculés sur le même CRD.
- Ajout de diagnostics : `capital_restant_du_manuel`, `crd_manuel_pilote_cashflows`, `crd_manuel_utilise`.
- Ajout d'un test unitaire dédié : `test_amortissable_crd_manuel_pilote_cashflows`.


## V14.2
- Correction coupon long : si `premier coupon - jouissance` dépasse une période normale × 1,10 et que le coupon long n'est pas autorisé, l'app insère des dates intermédiaires régulières.
- Ajout du champ `Autoriser coupon long contractuel` : à cocher uniquement si la note d'information confirme le coupon long.
- Ajout des diagnostics : `coupon_long_count`, `coupon_long_non_confirme_count`, `yf_coupon_normal`.
- Si un coupon long non confirmé reste détecté, la conformité passe à `Non conforme — coupon long non confirmé`.
- Ajout du mode amortissable `Annuités constantes`.
- Tests ajoutés : coupon long non autorisé, coupon long autorisé, annuités constantes.


## V15
- Recheck complet du fichier Maroclear `REP MCL 04-05-2026`.
- Correction centrale : le référentiel Maroclear ne supprime plus les lignes multiples par ISIN liées à `CouponPayDate`.
- Les dates `CouponPayDate` sont maintenant agrégées dans `maroclear_coupon_dates` et utilisées par le moteur de cash-flows.
- Le calendrier de coupon utilise `Maroclear CouponPayDate` et reconstruit automatiquement le coupon précédent par rétro-propagation pour les intérêts courus.
- Les champs Maroclear intégrés et traçables incluent :
  - INSTRID, INSTRTYPE, INSTRCTGRY, ISSUEDT, MATURITYDT_L, PARVALUE, NEWPARVALUE,
  - INTERESTTYPE, INTERESTPERIODCTY, INTERESTRATE,
  - REDEMPTIONTYPE, AMORTFREQ, CouponPayDate, PRMYDTLSDUMMYDATE1.
- Correction du mapping TCN : les TCN sont traités en court terme 360 jours.
- Correction des codes fréquence Maroclear : ANLY, HFLY, QTLY.
- Spread par défaut corrigé à 0 bps aussi dans l'import portefeuille simplifié.
- Ajout d'un mode de pricing `YTM fourni / gérant` pour la réconciliation sans ajustement artificiel de spread.
- Correction de la fausse détection ligne postérieure quand le calendrier Maroclear est disponible.
- Tests V15 ajoutés pour :
  - agrégation CouponPayDate Maroclear ;
  - mapping TCN ;
  - rétro-propagation du coupon précédent depuis les dates Maroclear.


## V15.1
- Correction amortissables : coupon constant par période sur CRD (`CRD × taux / fréquence`) au lieu de `CRD × taux × yf_coupon`.
- Correction audit : `taux_actualisation` affiché dans les cash-flows stocke désormais le taux arrondi réellement utilisé (`taux_actu`).
- Contrôle amortissables avec différé :
  - nouveau mode `Différé d’amortissement / CRD obligatoire` ;
  - si aucun CRD manuel n’est renseigné, la valorisation passe en non conforme.
- Vérification post-calcul :
  - `amortissement_crd_initial_calcule`
  - `amortissement_principal_sum`
  - `amortissement_principal_gap`
- Export simplifié ajouté :
  - Excel simplifié : ISIN, émetteur, type, dirty price, taux utilisé ;
  - PDF simplifié : dirty price et taux utilisé par titre.
- Le rapport détaillé garde les cash-flows, mais la section est renommée `cash-flows indicatifs` pour éviter la confusion avec le prix AMMC réglementaire.


## V15.2
- Contrôle spread explicite :
  1. interpolation du taux courbe ;
  2. arrondi du taux courbe à 3 décimales en pourcentage ;
  3. ajout du spread ;
  4. arrondi du taux total à 3 décimales en pourcentage.
- Exemple validé : 3,221987% -> 3,222% ; +80 bps -> 4,022%.
- `taux_actualisation` des cash-flows stocke le taux total réellement utilisé.
- `price_from_cf` utilise le taux affiché/arrondi comme base pour éviter une différence entre affichage et calcul.
- Tests ajoutés :
  - `test_spread_added_after_curve_rounding`
  - `test_cashflow_taux_actualisation_spread_after_rounding`


## V16
Cette V16 repart de la dernière version disponible, pas de V12.1.
Elle conserve les corrections récentes :
- intégration Maroclear / CouponPayDate ;
- export simplifié Excel + PDF ;
- coupon amortissable régulier = CRD × taux / fréquence ;
- contrôle différé d’amortissement / CRD obligatoire ;
- vérification Σ amortissements futurs vs CRD ;
- spread ajouté après arrondi du taux courbe.


## V16.1
- Ajout d'une option globale dans la sidebar :
  `Arrondir le taux interpolé à 3 décimales (%)`.
- Si l'option est cochée :
  taux interpolé -> arrondi à 3 décimales en % -> spread -> arrondi du taux total.
- Si l'option est décochée :
  le taux interpolé brut est utilisé sans modification, puis le spread est ajouté sans arrondi final.
- La colonne `arrondi_taux_interpole` est ajoutée aux cash-flows pour tracer le mode utilisé.
- Ajout de la signature dans la sidebar :
  Réalisé par Ouazzaa Mohamed Amine
  Contact : 0684795086
  mohamed.amine.ouazzaa@gmail.com


## V16.2
Corrections de conformité par rapport à la circulaire 02/04 :
- Remplacement du seuil "1 an calendaire" par le seuil strict `<= 365 jours`.
- Contrôle Article 6.3 :
  - premier pilier attendu dans l'intervalle [8, 13] semaines ;
  - alerte si le premier pilier de courbe est hors intervalle.
- Les titres à coupons non annuels sont marqués :
  `Hors AMMC strict — coupon non annuel`.
- Les amortissables, taux variables, perpétuelles et FPCT sont marqués comme méthodes financières reconnues / hors formules AMMC standards.
- Ajout d'un suivi Article 7 :
  - `article_7_prime_mode`
  - `article_7_prime_bps`
  - `article_7_message`
- Ajout de tests :
  - seuil strict 365 jours ;
  - alerte article 6.3 sur premier pilier hors [8-13] semaines.


## V17
Correction centrale : détection automatique du premier coupon long à partir de Maroclear.

Changements :
- Si `CouponPayDate` Maroclear existe et que le premier CouponPayDate officiel est après la date de règlement :
  - on calcule `D1c - DEm` ;
  - si l'écart dépasse une période normale × 1,10, le titre est traité en ligne postérieure / premier coupon long.
- Dans ce cas, le calendrier ne rétro-propage plus un faux coupon précédent.
  Exemple : on ne crée plus artificiellement `18/06/2025` si le premier CouponPayDate Maroclear est `18/06/2026`.
- La formule AMMC (4.3) est corrigée :
  - premier coupon = `N × tf × (D1c - DEm) / A` ;
  - coupons suivants = `N × tf / fréquence` ;
  - principal à l'échéance.
- Les cash-flows indicatifs affichent aussi le premier coupon long.
- Ajout des métriques :
  - `first_coupon_long_detected`
  - `first_coupon_long_days`
  - `first_coupon_long_amount`
- Test ajouté sur MA0002018655 :
  - DEm = 31/07/2024
  - D1c = 18/06/2026
  - D1c-DEm = 687 jours
  - premier coupon long = 6 681,78 MAD
  - dirty price ≈ 109 804,18 MAD avec tr = 3,110%.


## V17.1
Correction de l'ajout depuis la recherche Maroclear :
- `search_reference()` conserve maintenant les champs `maroclear_coupon_dates`, `coupon_dates_count`, `coupon_pay_date` et `prmy_date`.
- Quand un titre est ajouté depuis l'onglet Recherche & ajout titre, la ligne portefeuille reçoit automatiquement :
  - `mode_calendrier_coupon = Maroclear CouponPayDate` si les dates CouponPayDate existent ;
  - `maroclear_coupon_dates` ;
  - `maroclear_coupon_dates_count` ;
  - `date_premier_coupon`.
- Le mode calendrier dans la saisie accepte maintenant `Maroclear CouponPayDate`.
- Le mode par défaut devient `Depuis premier coupon vers avant` quand aucune date Maroclear n'est disponible.
- Test réel validé sur MA0002018655 :
  - 10 CouponPayDate transmis au portefeuille ;
  - date_premier_coupon = 2026-06-18 ;
  - mode_calendrier_coupon = Maroclear CouponPayDate.


## V17.2
Correction du problème d'ancienne courbe BAM/SQLite :
- Le bouton `Obtenir les données BAM maintenant` force une vraie récupération BAM.
- Si BAM échoue, l'app ne revient plus silencieusement à l'ancienne courbe SQLite.
- Le fallback SQLite devient optionnel via la case :
  `Autoriser l'ancienne courbe SQLite si BAM échoue`.
- Ajout du bouton :
  `Réinitialiser cache courbe BAM`
  qui nettoie le cache CSV local, l'historique local et le SQLite.
- Ajout d'un expander `Cache courbe BAM / SQLite` dans l'onglet Courbe BAM pour voir le chemin et l'état du cache.
- Les échantillons locaux ne sont plus sauvegardés comme une vraie courbe locale.
- Les corrections V17.1 sont conservées : transmission automatique des CouponPayDate Maroclear et mode `Maroclear CouponPayDate`.


## V17.3
Corrections robustesse dates Maroclear + formulaire :
- Plusieurs lignes Maroclear pour le même titre avec `CouponPayDate` différents sont agrégées en une seule ligne portefeuille avec la liste complète des dates.
- Exemple ONCF `MA0000095002` :
  - 30 CouponPayDate agrégées de 2022-05-03 à 2051-05-03.
  - `mode_calendrier_coupon = Maroclear CouponPayDate`.
  - `date_premier_coupon = 2022-05-03`.
- `PRMYDTLSDUMMYDATE1` antérieur à `ISSUEDT` est conservé en diagnostic, mais il n'écrase pas la date de jouissance.
- Le mode calendrier par défaut devient `Depuis premier coupon vers avant`.
- La rubrique Saisie instrument conserve maintenant :
  - `maroclear_coupon_dates`
  - `maroclear_coupon_dates_count`
  - `maroclear_prmy_date`
  - `date_premier_coupon`
  lors d'une modification.
- Ajout d'une zone `CouponPayDate Maroclear / calendrier coupon` dans la saisie pour voir/modifier la liste des dates.
- En mode modification, le bouton `Mettre à jour` reste actif après chaque changement.
- Ajout d'un bouton `Quitter le mode modification`.

## V17.4
- Correction critique de parsing date UI : les CouponPayDate ISO `YYYY-MM-DD` ne sont plus inversées par `dayfirst=True`.
  Exemple corrigé : `2022-05-03` reste le 03/05/2022 et ne devient plus 05/03/2022.
- La date `PRMYDTLSDUMMYDATE1` est maintenant reprise comme date de jouissance quand elle existe, même si elle est antérieure à `ISSUEDT`.
  Ce cas est signalé comme ligne assimilée/postérieure possible.
- Ajout d'une alerte si les CouponPayDate semblent en mars alors que l'échéance est en mai.
- Corrections V17.3 conservées : agrégation des multiples lignes CouponPayDate, formulaire qui reste en mode modification, cache BAM V17.2.


## V17.5
Correctif urgent de la rubrique Saisie / Modification :
- Correction du crash `NameError: re is not defined` dans `parse_coupon_date_ui`.
- Le parser CouponPayDate ne dépend plus de `re.match` pour reconnaître les dates ISO.
- Les corrections V17.4 sont conservées :
  - les dates ISO `YYYY-MM-DD` ne sont plus inversées ;
  - `PRMYDTLSDUMMYDATE1` est repris comme date de jouissance quand disponible ;
  - agrégation des multiples `CouponPayDate` Maroclear ;
  - le bouton `Mettre à jour` reste actif en mode modification.


## V18
Objectif : corriger les obligations amortissables Maroclear sans échéancier de principal.

Corrections principales :
- `CouponPayDate` n'est plus interprété comme une date de remboursement de principal.
- Nouveau mode automatique :
  `Différé automatique Maroclear`.
- Pour une obligation Maroclear amortissable sans échéancier contractuel :
  - l'app conserve `NEWPARVALUE` / nominal comme capital courant ;
  - elle ne déduit plus les remboursements passés à partir des dates de coupon ;
  - elle amortit automatiquement le capital sur les dernières années comme approximation interne.
- Pour les titres amortissables Maroclear ajoutés depuis le référentiel :
  `mode_amortissement = Différé automatique Maroclear` par défaut.
- La saisie/modification est plus robuste :
  - le formulaire lit directement la ligne portefeuille comme source de vérité ;
  - ajout d'un sélecteur dans l'onglet Saisie instrument pour charger une ligne à modifier ;
  - date de jouissance reprise depuis `maroclear_prmy_date` si disponible ;
  - premier coupon repris depuis la première `CouponPayDate` ;
  - le bouton `Mettre à jour` reste actif tant que l'utilisateur ne quitte pas le mode modification.
- Les corrections V17.5 sont conservées.

## V18.1
Correctif sur V18 :
- Le mode `Différé automatique Maroclear` n'est plus appliqué à tous les amortissables.
- Il est réservé aux amortissables longs : beaucoup de CouponPayDate, maturité longue, nominal courant significatif.
- Les lignes résiduelles/courtes comme MA0000093833 ne sont plus transformées en quasi bullet 100k.
  Elles reviennent en amortissement du capital courant restant.
- Pour ONCF MA0000095002, l'amortissement différé automatique passe sur 11 dernières années,
  pour se rapprocher davantage du prix système autour de 92 114.
- Ajout de la colonne diagnostic `mode_amortissement_effectif` dans les cash-flows.


## V18.2
Correction du mode de taux utilisé pour les amortissables :
- Ajout du mode de pricing : `Taux unique interpolé à maturité`.
- Dans ce mode, l'app interpole une seule fois le taux à l'échéance du titre, puis applique ce taux à tous les flux.
- Les amortissables Maroclear sont ajoutés par défaut avec :
  `mode_pricing = Taux unique interpolé à maturité`.
- Les cash-flows affichent maintenant :
  - `taux_interpole_maturite`
  - `taux_unique_applique`
- Le YTM affiché en mode taux unique correspond au taux unique appliqué.
- L'export simplifié affiche `taux_unique_applique` au lieu d'un taux de dernier flux.
- Corrections V18.1 conservées :
  - MA0000093833 reste en amortissement courant restant ;
  - MA0000095002 reste en différé automatique Maroclear.


## V18.3
Correctif du biais V18.2 :
- Le mode `Taux unique interpolé à maturité` n'est plus appliqué automatiquement à toutes les obligations amortissables.
- Il reste automatique uniquement pour les amortissables longs avec beaucoup de CouponPayDate et un nominal courant significatif.
- Les lignes résiduelles/courtes comme `MA0000093833` reviennent par défaut en `Courbe BAM / AMMC`.
- Objectif : éviter que `MA0000093833` sorte avec un taux artificiel proche de 3,67% alors que la référence gérant est 3,59%.
- ONCF `MA0000095002` conserve le mode taux unique + différé automatique.


## V18.4 CLEAN
Version non biaisée du moteur amortissable :
- Suppression du différé automatique Maroclear.
- Aucune règle cachée de type "amortissement sur les 11 dernières années".
- `CouponPayDate` est utilisé uniquement comme calendrier coupon.
- Les amortissables Maroclear sans échéancier/CRD confirmé sont créés avec :
  `mode_amortissement = Différé d’amortissement / CRD obligatoire`.
- Le mode `Différé automatique Maroclear` est retiré de l'interface.
- Si un ancien portefeuille contient ce mode, il est neutralisé : aucun principal n'est inventé.
- Le mode de pricing automatique redevient `Courbe BAM / AMMC`, sans forçage en taux unique à maturité.
- Pour obtenir un prix comparable, l'utilisateur doit choisir explicitement :
  `Amortissement constant`, `Annuités constantes`, `In fine`, ou importer/confirmer un échéancier réel.


## V18.5 CLEAN
Correction demandée sur les obligations amortissables :
- Le choix automatique est limité à deux conventions :
  1. `Amortissement constant`
  2. `In fine`
- Le mode `Différé d’amortissement / CRD obligatoire` n'est plus proposé dans l'interface pour l'amortissement courant.
- Les titres amortissables Maroclear sont créés par défaut en `Amortissement constant`.
- Si l'utilisateur choisit `In fine`, tout ancien échéancier personnalisé est ignoré.
  Le principal est alors remboursé en une seule fois au dernier flux.
- Si l'utilisateur choisit `Amortissement constant`, tout ancien échéancier personnalisé est aussi ignoré.
  Le principal est amorti régulièrement selon le capital courant et les flux futurs.
- Correction du problème où un mode `In fine` affichait encore des remboursements par blocs à cause d'un ancien échéancier utilisateur.


## V19 CLEAN
Correction de calcul amortissable sans biais :
- Amortissement constant utilise désormais un calendrier de principal séparé du calendrier coupon.
- Avec CouponPayDate Maroclear 2022..2051 : total=30, dates passées=5 au 18/05/2026, CRD=83 333,33.
- Suppression de l'erreur 31 périodes / 6 remboursements fictifs qui donnait CRD=80 645,16.
- Si la liste CouponPayDate est absente mais que Date premier coupon existe, l'amortissement est construit vers l'avant depuis cette date, sans date artificielle avant le premier coupon.
- IC amortissable cohérent avec coupon constant par période sur le CRD.
- Si Maroclear NEWPARVALUE < PARVALUE sur un amortissable, NEWPARVALUE est transmis comme CRD confirmé pour éviter la double-déduction des amortissements passés.
- Modes conservés : Amortissement constant et In fine uniquement dans l'interface.


## V20.1 CLEAN

Changements principaux :
- Obligations amortissables valorisées par taux zéro/BAM interpolé par flux + spread unique.
- Ajout de la période de grâce en années pour les obligations amortissables.
  - Début par défaut : Date de jouissance.
  - Option disponible : Date d'émission.
- Spread simplifié : un seul champ `spread_bps`.
  Les anciens champs crédit/liquidité/subordination/spécifique/ajustement sont conservés uniquement pour compatibilité des vieux portefeuilles.
- Le spread du formulaire d'ajout est remis à 0 après ajout d'un titre.
- Modes d'amortissement automatiques strictement limités à :
  - Amortissement constant ;
  - In fine.
- Correction du moteur :
  - Amortissement constant = remboursement régulier du capital courant / NEWPARVALUE / CRD utilisé sur les flux futurs après grâce.
  - In fine = principal nul sur tous les flux sauf le dernier.
  - Plus de soustraction automatique des remboursements passés depuis l'émission.
  - Plus de remboursement inventé à partir de CouponPayDate.
- Tests ajoutés :
  - amortissement constant sur capital courant ;
  - période de grâce depuis date de jouissance ;
  - constant et in fine donnent des flux différents ;
  - spread unique `spread_bps` prioritaire.


## V22 CLEAN
- Correction centrale : les obligations amortissables n'utilisent plus directement les taux BAM bruts comme s'ils étaient des zéro-coupon.
- Ajout d'une reconstitution zéro-coupon simplifiée par bootstrap à partir de la courbe BAM brute.
- Valorisation amortissable : interpolation du taux ZC reconstitué pour chaque flux, puis ajout du spread unique.
- Les colonnes cash-flow distinguent maintenant `taux_bam_brut_interpole`, `taux_zc_reconstitue`, `taux_source` et `taux_actualisation`.
- L'export simplifié utilise `taux_ammc_pct` / `taux_ammc_export` plutôt qu'un YTM équivalent lorsque c'est possible.
- Les règles V20.1 restent conservées : spread unique, période de grâce, amortissement constant/in fine sans échéancier inventé depuis CouponPayDate.

## V22.1
Correctifs :
- Après ajout d'un titre Maroclear, le spread ET la période de grâce reviennent à 0 / Date de jouissance.
- L'export simplifié des obligations amortissables n'utilise plus `tr_ammc` brut AMMC.
  Il affiche le taux d'actualisation ZC reconstitué + spread du dernier flux.
- Objectif : éviter le cas ONCF où l'export affichait 4,479% alors que le calcul était fait en ZC par flux.

## V22.2
Export simplifié :
- Le taux demandé est désormais affiché dans une colonne nommée `ammc`.
- Pour les obligations amortissables, `ammc` correspond au taux d'actualisation ZC reconstitué + spread du dernier flux.
- `ammc` est distinct du YTM équivalent.

## V22.3
Hotfix Streamlit Cloud / Python 3.14 / pandas 3 :
- Remplace `Series.fillna(method="ffill").fillna(method="bfill")`
  par `Series.ffill().bfill()`.
- Corrige le crash TypeError dans `compute_metrics` ligne taux_actualisation_moyen_pv.
