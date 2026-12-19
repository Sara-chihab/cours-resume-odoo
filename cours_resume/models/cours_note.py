from odoo import api, fields, models
from odoo.exceptions import ValidationError


class CoursNote(models.Model):
    _name = "cours.note"
    _description = "Note d'étudiant"
    _order = "date_evaluation desc, id desc"

    name = fields.Char(string="Intitulé de l'évaluation", required=True)
    etudiant_id = fields.Many2one(
        comodel_name="res.users",
        string="Étudiant",
        required=True,
        domain=lambda self: [("groups_id", "in", [self.env.ref("cours_resume.group_etudiant").id])],
    )
    cours_id = fields.Many2one(
        comodel_name="cours.support",
        string="Support / Module",
        ondelete="set null",
    )
    filiere = fields.Selection(
        selection=[
            ("SDBDIA", "SDBDIA"),
            ("SITCN", "SITCN"),
            ("IL", "IL"),
            ("MGSI", "MGSI"),
        ],
        string="Filière",
        required=True,
    )
    professeur_id = fields.Many2one(
        comodel_name="res.users",
        string="Professeur",
        default=lambda self: self.env.user,
        readonly=True,
    )
    note = fields.Float(string="Note (/20)", required=True, digits=(4, 2))
    coefficient = fields.Float(string="Coefficient", default=1.0, digits=(3, 2))
    date_evaluation = fields.Date(string="Date", default=fields.Date.context_today)
    mention = fields.Char(string="Mention", compute="_compute_mention", store=True)
    remarque = fields.Text(string="Remarque")

    @api.constrains("note", "coefficient")
    def _check_valeurs(self):
        for rec in self:
            if rec.note < 0 or rec.note > 20:
                raise ValidationError("La note doit être comprise entre 0 et 20.")
            if rec.coefficient <= 0:
                raise ValidationError("Le coefficient doit être strictement supérieur à 0.")

    @api.depends("note")
    def _compute_mention(self):
        for rec in self:
            if rec.note >= 16:
                rec.mention = "Très Bien"
            elif rec.note >= 14:
                rec.mention = "Bien"
            elif rec.note >= 12:
                rec.mention = "Assez Bien"
            elif rec.note >= 10:
                rec.mention = "Passable"
            else:
                rec.mention = "Ajourné / Insuffisant"
