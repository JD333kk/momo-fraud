# Phase 3 — Application de surveillance (PHP · SQL · HTML · JS)

Tableau de bord qui lit les scores du modèle (table `transaction_scores`) et présente aux
décideurs la **file des transactions les plus risquées**, les KPIs et le détail explicable
de chaque cas.

## Pré-requis
La base MySQL doit contenir les données **et** les scores :
1. `sql/schema.sql` exécuté, puis `etl/load_paysim.py` (table `transactions` remplie) ;
2. notebook `ml/02_modele_fraude.ipynb` lancé **avec MySQL comme source** (il remplit
   `transaction_scores`).

## Déploiement sous XAMPP
1. Copie le contenu du dossier `app/` dans `C:\xampp\htdocs\momo\`.
2. Démarre **Apache** et **MySQL** dans le XAMPP Control Panel.
3. Si tes identifiants diffèrent des réglages XAMPP par défaut (`root`, sans mot de passe),
   modifie `api/config.php`.
4. Ouvre `http://localhost/momo/`.

## Structure
```
app/
├── index.html        tableau de bord
├── app.js            logique front (fetch, table, graphique, détail)
├── styles.css        thème
└── api/
    ├── config.php        identifiants base + seuil d'alerte
    ├── db.php            connexion PDO + utilitaire JSON
    ├── kpis.php          GET  -> volume, alertes, exposition, taux
    ├── alerts.php        GET  -> file des transactions les plus risquées
    ├── stats.php         GET  -> montant à risque par type (graphique)
    └── transaction.php   GET ?id= -> détail + signaux explicatifs
```

## Utilisation
Le curseur **Seuil de score** ajuste le niveau au-delà duquel une transaction devient une
alerte : on arbitre ainsi entre nombre d'alertes à traiter et fraudes capturées. Un clic sur
une ligne ouvre le détail et les signaux qui expliquent le score (compte vidé, incohérence
de solde, montant relatif).
