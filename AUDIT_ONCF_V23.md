# Audit ONCF V23 — 13/05/2026, spread 60 bps

Paramètres utilisés :
- ISIN : MA0000095002 / ONCF21
- Valorisation / règlement : 13/05/2026
- Courbe BAM : points stricts de date de valeur 13/05/2026 uniquement
- Coupon : 3,59 % annuel
- Nominal : 100 000 MAD
- Période de grâce : 15 ans depuis la date d’émission 03/05/2021
- Premier amortissement : 03/05/2037
- Amortissement annuel : 6 666,67 MAD
- Spread : 60 bps
- Bootstrap : V23 sans alpha, coupons réels, interpolation log-DF pendant reconstitution

Résultat V23 sans biais caché :
- Dirty price : 91 838,91 MAD
- Intérêts courus : 98,36 MAD
- Clean price : 91 740,55 MAD
- Taux ZC reconstitué premier flux principal 03/05/2037 : 3,339 %
- Taux d’actualisation premier flux principal après spread : 3,939 %

Comparaison :
- La valeur cible 92 114,14 MAD n’est pas obtenue avec un bootstrap pur sans coefficient de régularisation.
- La V22.3 régularisée rapprochait le résultat par coefficient alpha caché, ce qui a été supprimé en V23 conformément à la demande “aucun biais”.
- Pour obtenir environ 92 114 avec le même échéancier et la même courbe, il faut une méthode de reconstitution/régularisation différente ou une courbe zéro-coupon officielle/fournie par la société de gestion.
