# Résumés de Cours IA — Module Odoo (`cours_resume`)

Module Odoo 20.0 développé à l'**ENSIASD de Taroudant** pour la gestion des supports de cours et la génération automatique de résumés assistée par Intelligence Artificielle locale (**Ollama**).

## Fonctionnalités principales

* **Gestion des supports de cours** : ajout, organisation et consultation des supports pédagogiques.
* **Classification par filière** : prise en charge des 4 filières de l'ENSIASD :
  * `SDBDIA`
  * `SITCN`
  * `IL`
  * `MGSI`
* **Résumés automatiques par IA locale** : génération de résumés de cours via **Ollama** (`llama3.2:1b`).
* **Gestion des rôles et sécurité (RBAC)** :
  * **Professeur (`group_prof`)** : accès complet (création, modification, suppression des supports et génération des résumés IA).
  * **Étudiant (`group_etudiant`)** : accès en lecture seule pour consulter les cours et leurs résumés.

## Stack technique

* **ERP** : Odoo 20.0
* **Base de données** : PostgreSQL
* **Langages** : Python 3, XML
* **IA locale** : Ollama (`llama3.2:1b`)

## Structure du module

```text
cours_resume/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── cours_support.py
├── security/
│   ├── security.xml
│   └── ir.model.access.csv
└── views/
    └── cours_support_views.xml
