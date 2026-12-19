# -*- coding: utf-8 -*-
import base64
import io
import logging
import re

import requests

from odoo import fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    from pypdf import PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        PdfReader = None

CHUNK_SIZE = 12000   # caractères par morceau envoyé à l'IA
MAX_CHUNKS = 8       # au-delà, le document est tronqué (limite documentée)

SYSTEM_PROMPT = (
    "Tu es un assistant pédagogique pour des étudiants ingénieurs. "
    "Tu résumes des supports de cours de façon fidèle, claire et structurée. "
    "N'invente aucune information absente du texte. Réponds en français."
)
PROMPT_RESUME = (
    "Résume le cours suivant pour des étudiants. Structure ta réponse ainsi :\n"
    "1. Idées principales (3 à 5 phrases)\n"
    "2. Définitions et notions clés\n"
    "3. À retenir (5 à 8 puces)\n\nCOURS :\n"
)
PROMPT_PARTIE = (
    "Voici une partie d'un cours. Résume-la fidèlement en conservant les "
    "définitions, formules et exemples importants (250 mots maximum).\n\nPARTIE :\n"
)
PROMPT_FUSION = (
    "Voici les résumés successifs des parties d'un même cours. Fusionne-les en un "
    "seul résumé cohérent, structuré ainsi :\n"
    "1. Idées principales (3 à 5 phrases)\n"
    "2. Définitions et notions clés\n"
    "3. À retenir (5 à 8 puces)\n\nRÉSUMÉS :\n"
)


class CoursSupport(models.Model):
    _name = "cours.support"
    _description = "Support de cours avec résumé IA"
    _order = "create_date desc"

    name = fields.Char("Titre du cours", required=True)
    module_code = fields.Char("Code module")
    filiere = fields.Selection(
        [("SDBDIA", "SDBDIA"), ("SITCN", "SITCN"), ("IL", "IL")], string="Filière")
    professeur_id = fields.Many2one(
        "res.users", string="Professeur", default=lambda self: self.env.user)
    fichier = fields.Binary("Support (PDF ou TXT)", attachment=True)
    fichier_nom = fields.Char("Nom du fichier")
    resume = fields.Text("Résumé généré", readonly=True)
    state = fields.Selection(
        [("draft", "Brouillon"), ("done", "Résumé prêt")],
        default="draft", readonly=True)
    date_resume = fields.Datetime("Généré le", readonly=True)
    modele_ia = fields.Char("Modèle utilisé", readonly=True)
    nb_caracteres = fields.Integer("Caractères analysés", readonly=True)

    # ------------------------------------------------------------------
    def _config(self):
        icp = self.env["ir.config_parameter"].sudo()
        return {
            "provider": icp.get_param("cours_resume.provider", "anthropic"),
            "model": icp.get_param("cours_resume.model", "claude-haiku-5-5"),
            "api_key": icp.get_param("cours_resume.api_key", ""),
            "ollama_url": icp.get_param("cours_resume.ollama_url", "http://localhost:11434"),
        }

    def _extraire_texte(self):
        self.ensure_one()
        if not self.fichier:
            raise UserError(_("Dépose d'abord un support de cours."))
        contenu = base64.b64decode(self.fichier)
        nom = (self.fichier_nom or "").lower()
        if nom.endswith(".pdf") or contenu[:4] == b"%PDF":
            if PdfReader is None:
                raise UserError(_("Bibliothèque PDF manquante : pip install pypdf"))
            lecteur = PdfReader(io.BytesIO(contenu))
            texte = "\n".join((page.extract_text() or "") for page in lecteur.pages)
        else:
            texte = contenu.decode("utf-8", errors="ignore")
        texte = re.sub(r"[ \t]+", " ", texte)
        texte = re.sub(r"\n{3,}", "\n\n", texte).strip()
        if not texte:
            raise UserError(_(
                "Aucun texte extractible (PDF scanné ?). Cette version ne fait pas d'OCR."))
        return texte

    @staticmethod
    def _decouper(texte):
        morceaux, courant = [], ""
        for ligne in texte.split("\n"):
            while len(ligne) > CHUNK_SIZE:
                if courant:
                    morceaux.append(courant)
                    courant = ""
                morceaux.append(ligne[:CHUNK_SIZE])
                ligne = ligne[CHUNK_SIZE:]
            if len(courant) + len(ligne) > CHUNK_SIZE and courant:
                morceaux.append(courant)
                courant = ""
            courant += ligne + "\n"
        if courant.strip():
            morceaux.append(courant)
        return morceaux[:MAX_CHUNKS], len(morceaux) > MAX_CHUNKS

    def _appeler_ia(self, prompt, cfg):
        try:
            if cfg["provider"] == "ollama":
                r = requests.post(
                    cfg["ollama_url"].rstrip("/") + "/api/chat",
                    json={"model": cfg["model"], "stream": False,
                          "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                       {"role": "user", "content": prompt}]},
                    timeout=300)
                if r.status_code != 200:
                    raise UserError(_("Erreur Ollama (%s) : %s") % (r.status_code, r.text[:300]))
                return r.json()["message"]["content"].strip()
            key = cfg["api_key"]
            if not key or key == "A_REMPLACER":
                raise UserError(_(
                    "Clé API manquante : renseigne le paramètre système cours_resume.api_key"))
            r = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                         "content-type": "application/json"},
                json={"model": cfg["model"], "max_tokens": 1500,
                      "system": SYSTEM_PROMPT,
                      "messages": [{"role": "user", "content": prompt}]},
                timeout=120)
            if r.status_code != 200:
                raise UserError(_("Erreur API (%s) : %s") % (r.status_code, r.text[:300]))
            blocs = r.json().get("content", [])
            return "".join(b.get("text", "") for b in blocs if b.get("type") == "text").strip()
        except requests.RequestException as e:
            raise UserError(_("Connexion à l'IA impossible : %s") % e)

    # ------------------------------------------------------------------
    def action_generer_resume(self):
        for rec in self:
            cfg = rec._config()
            texte = rec._extraire_texte()
            morceaux, tronque = rec._decouper(texte)
            if len(morceaux) == 1:
                resume = rec._appeler_ia(PROMPT_RESUME + morceaux[0], cfg)
            else:
                partiels = [rec._appeler_ia(PROMPT_PARTIE + m, cfg) for m in morceaux]
                resume = rec._appeler_ia(PROMPT_FUSION + "\n\n---\n\n".join(partiels), cfg)
            if tronque:
                resume += ("\n\n⚠ Document très long : seules les %d premières parties "
                           "ont été résumées.") % MAX_CHUNKS
            rec.write({
                "resume": resume,
                "state": "done",
                "date_resume": fields.Datetime.now(),
                "modele_ia": "%s : %s" % (cfg["provider"], cfg["model"]),
                "nb_caracteres": len(texte),
            })
        return True
