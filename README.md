# bot-btts ⚽

Bot de pronostics football qui analyse les matchs du jour et publie ses
sélections sur Telegram. Données via [SportAPI.ai](https://sportapi.ai),
cotes via Stake si configuré et The Odds API pour les marchés couverts.

## Fonctionnalités

- **Analyse statistique** : modèle de Poisson sur les buts attendus
  (domicile/extérieur), pondéré sur les 10 derniers matchs (décroissance).
- **Filtre de forme** strict sur les 5 derniers matchs (séries de défaites,
  matchs sans marquer, seuils marqués/encaissés).
- **Marchés** : Domicile +0,5 but, Extérieur +0,5 but, Plus de 1,5 but,
  Plus de 2,5 buts, Victoire domicile/extérieur.
- **Tickets multiples** :
  - 🎟️ **Ticket du jour** — 4 matchs, cote visée ~10
  - 🎉 **Méga Fun** — cote ≥ 50, sélections solides (forme ≥ 60 %)
  - 🎯 **Fun Journée** — 10 à 15 matchs distincts, BTTS Oui ou plus de 2,5.
    Chaque jambe exige une cote réelle d'au moins 1,80 et 5 % de valeur.
    Aucun ticket si moins de 10 matchs passent les filtres.
- **Cotes réelles** : Stake en priorité; The Odds API en secours pour ses
  marchés couverts. BTTS n'est retenu que si Stake fournit une cote valide.
- **Journal & bilan** : `data/predictions.csv` (pronostics + résultats),
  `data/bilan.csv` (ROI, calibration, score de Brier sur 30 jours).
- **Gestion du quota API** : cache disque, lecture des en-têtes
  `X-RateLimit`, arrêt propre avant épuisement.
- **Ajustements** : fatigue (match récent, coupe d'Europe), enjeu de
  classement (vrais championnats uniquement).

## Prérequis

- Python 3.11+
- Une clé **SportAPI.ai**
- Un **bot Telegram** (token + chat_id du canal/chat cible)
- *(Optionnel)* `STAKE_API_KEY` pour les cotes BTTS de Stake
- *(Optionnel)* Une clé **The Odds API** pour les marchés couverts
- *(Optionnel)* `API_FOOTBALL_KEY` pour vérifier les matchs et la couverture
  d'une seconde source documentée.

## Installation

```bash
git clone https://github.com/Petskllm/bot-btts.git
cd bot-btts
pip install requests
```

Le mode `DRY_RUN=1` analyse et affiche le message sans l'envoyer sur Telegram. Les lancements manuels GitHub Actions utilisent ce mode par défaut ; les deux exécutions planifiées quotidiennes restent actives et publient comme auparavant.
La validation API-Football reste informative au début : elle compare les
matchs éligibles sans remplacer les probabilités SportAPI.ai. Les données ne
seront utilisées dans les décisions qu'après comparaison de la couverture et
des résultats réels par marché.
