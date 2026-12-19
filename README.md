# Résumés de Cours IA & Gestion des Notes — Module Odoo (`cours_resume`)

Module Odoo 20.0 développé à l'**ENSIASD de Taroudant** pour la gestion des supports de cours, la génération automatique de résumés assistée par Intelligence Artificielle locale (**Ollama**) et la gestion des **notes des étudiants**.

## Fonctionnalités principales

* **Gestion des supports de cours** : ajout, organisation et consultation des supports pédagogiques (`cours.support`).
* **Classification par filière** : prise en charge des 4 filières de l'ENSIASD :
  * `SDBDIA`
  * `SITCN`
  * `IL`
  * `MGSI`
* **Résumés automatiques par IA locale** : génération de résumés de cours via **Ollama** (`llama3.2:1b`).
* **Gestion des notes (`cours.note`)** :
  * Saisie de la note sur 20 (contrainte `0–20`) et du coefficient (`> 0`).
  * Calcul automatique de la **mention** (*Très Bien*, *Bien*, *Assez Bien*, *Passable*, *Ajourné / Insuffisant*).
  * Association à un étudiant, un module/support, une filière et une date d'évaluation.
* **Gestion des rôles et sécurité (RBAC)** :
  * **Professeur (`group_prof`)** : accès complet (CRUD) aux supports, résumés IA et à l'ensemble des notes.
  * **Étudiant (`group_etudiant`)** : accès en lecture seule aux cours/résumés et **uniquement à ses propres notes**.
  * **Administrateur (`base.group_system`)** : gestion complète de toutes les données du module.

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
│   ├── cours_support.py
│   └── cours_note.py
├── security/
│   ├── security.xml
│   ├── note_security.xml
│   └── ir.model.access.csv
└── views/
    ├── cours_support_views.xml
    └── cours_note_views.xml
