# Stake Sportsbook API — notes vérifiées

Source officielle : https://sportsbook-api.stake.com/

- Base URL : https://sportsbook-api.stake.com
- API en lecture seule pour sports, tournois, matchs et outrights.
- Authentification : en-tête `X-API-Key`.
- Sans clé : 4 requêtes/heure.
- Avec clé active : 100 requêtes/minute, jusqu’à 1 000/heure.
- La documentation indique de demander la clé à l’Affiliate Manager.
- Ne jamais envoyer d’identifiants de compte ni de session token.
- Endpoints utiles : `/fr/sports`, `/fr/sports/football/tournaments`, puis les matchs d’un tournoi.
- Les matchs incluent les offres, sélections et cotes décimales.
- Fraîcheur annoncée : cotes parfois jusqu’à environ 2 minutes ; `lastUpdatedAt` est fourni sur les pages de match.
- OpenAPI : https://sportsbook-api.stake.com/openapi.json

Intégration prévue dans le bot :
- secret GitHub : `STAKE_API_KEY`
- fournisseur prioritaire : Stake si la clé existe et renvoie des cotes
- repli : The Odds API
- ne jamais étiqueter une cote The Odds API comme une cote Stake
