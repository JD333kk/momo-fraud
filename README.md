# Détection de fraude sur les transactions Mobile Money

Pipeline complet de data science — de la base de données à l'application décisionnelle — pour
repérer les transactions frauduleuses dans un système de mobile money et présenter aux
décideurs une **file d'alertes priorisée**.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![LightGBM](https://img.shields.io/badge/LightGBM-ML-02457A)
![MySQL](https://img.shields.io/badge/MySQL-8-4479A1?logo=mysql&logoColor=white)
![PHP](https://img.shields.io/badge/PHP-8-777BB4?logo=php&logoColor=white)
![Licence](https://img.shields.io/badge/Licence-MIT-lightgrey)

> Le mobile money est un pilier de l'inclusion financière en Afrique de l'Ouest, et la fraude
> y représente un risque majeur pour les fintechs, les banques et le régulateur. Ce projet
> transforme **6,3 millions de transactions** brutes en un outil de surveillance exploitable.

## Aperçu

![Tableau de bord](docs/dashboard.png)

*Capture du tableau de bord — à ajouter dans `docs/dashboard.png`.*

## Le problème

Environ **0,13 %** des transactions sont frauduleuses : un problème de classification
fortement **déséquilibré**. L'enjeu n'est pas l'exactitude — un modèle qui ne prédit jamais
« fraude » atteint 99,9 % de réussite et ne sert à rien — mais de remonter aux équipes de
contrôle une **courte liste des transactions les plus risquées**, sans les noyer sous les
fausses alertes.

## Architecture

```mermaid
flowchart LR
    A["PaySim CSV<br/>6,3 M lignes"] --> B[("MySQL<br/>transactions")]
    B --> C["Exploration<br/>Notebook 01"]
    B --> D["Modèle LightGBM<br/>Notebook 02"]
    D --> E[("transaction_scores")]
    E --> F["API PHP"]
    F --> G["Tableau de bord<br/>HTML · JS"]
```

Le projet se découpe en quatre étapes :

- **Base de données (SQL)** — chargement des 6,3 M de transactions dans MySQL, indexées.
- **Exploration (Notebook 01)** — analyse à grande échelle via des agrégations poussées dans
  la base ; traitement des valeurs manquantes (soldes à 0) et aberrantes (outliers).
- **Modèle (Notebook 02)** — feature engineering, LightGBM, gestion du déséquilibre,
  explicabilité SHAP, puis scoring écrit en base.
- **Application (PHP · HTML · JS)** — tableau de bord d'alertes priorisées pour les décideurs.

## Données

Jeu **PaySim** ([Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1)) — 6 362 620
transactions mobile money simulées, avec montants, soldes avant/après et étiquette de fraude.
La fraude n'apparaît que pour les types `TRANSFER` et `CASH_OUT`.

## Le modèle

- **Variables** dérivées des signaux de fraude : compte émetteur vidé, incohérences de solde,
  montant relatif au solde, contexte temporel.
- **Déséquilibre** traité par poids de classe ; **évaluation** en PR-AUC plutôt qu'en exactitude.
- **Seuil par budget d'alertes** : « si je n'inspecte que 1 % des transactions, combien de
  fraudes est-ce que j'attrape ? »
- **SHAP** rend chaque score explicable — indispensable pour qu'un analyste ou un régulateur
  justifie un signalement.

## Stack technique

Python (Polars, pandas, scikit-learn, LightGBM, SHAP) · MySQL · PHP (PDO) ·
HTML / CSS / JavaScript (Chart.js) · DuckDB · Jupyter

## Structure du projet

```
momo-fraud/
├── sql/                       schéma, index, requêtes d'analyse
├── etl/
│   ├── setup_mysql.py         création + chargement + index en une commande
│   └── load_paysim.py         chargement seul (Polars → MySQL)
├── ml/
│   ├── 01_exploration.ipynb   exploration de la base (6 M+ lignes)
│   └── 02_modele_fraude.ipynb feature engineering, modèle, SHAP, scoring
├── app/                       application PHP / HTML / JS
└── data/                      (déposer ici le CSV PaySim)
```

## Reproduire le projet

```bash
# 1. Données : télécharger PaySim sur Kaggle, renommer en paysim.csv, placer dans data/
# 2. Dépendances
pip install -r requirements.txt -r ml/requirements.txt
# 3. Base : créer + charger + indexer en une commande
python etl/setup_mysql.py --csv data/paysim.csv --batch-size 2000
# 4. Notebooks : exécuter ml/01_exploration.ipynb puis ml/02_modele_fraude.ipynb
# 5. Application : copier app/ dans le htdocs de XAMPP, ouvrir http://localhost/momo/
```

Détails de déploiement de l'application : voir [`app/README.md`](app/README.md).

## Ce que le projet démontre

- **SQL & data engineering** : modélisation, chargement par lots et indexation de millions de lignes.
- **EDA à grande échelle** : analyse poussée dans la base, traitement raisonné des valeurs
  manquantes et aberrantes.
- **ML sur données déséquilibrées** : métriques adaptées, seuil métier, modèle explicable.
- **Développement full-stack** : back-end PHP/SQL et tableau de bord interactif.
- **Sens du produit** : traduction d'un modèle en un outil de décision concret.

## Auteur

*KOFFI KRABA* — économiste quantitatif.

## Licence

Distribué sous licence MIT.
