
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrEmployeeSkill(models.Model):
    _name = "hr.employee.skill"
    _description = "Confirmed Employee Skill"
    _order = "employee_id, skill_name"

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        ondelete="cascade",
        index=True,
    )

    skill_name = fields.Char(
        string="Skill",
        required=True,
        index=True,
    )

    category = fields.Char(
        string="Skill Category",
        required=True,
    )

    source_proposal_id = fields.Many2one(
        "hr.employee.skill.proposal",
        string="Approved Proposal",
        required=True,
        ondelete="restrict",
        readonly=True,
    )

    source_document_id = fields.Many2one(
        "ir.attachment",
        string="Source Document",
        ondelete="set null",
    )

    evidence_text = fields.Text(
        string="Evidence",
        required=True,
    )

    context_type = fields.Selection(
        [
            ("work_experience", "Work Experience"),
            ("project", "Project"),
            ("technical_background", "Technical Background"),
            ("education", "Education"),
            ("profile", "Profile"),
            ("other", "Other"),
        ],
        string="Context Type",
        required=True,
    )

    proficiency_evidence = fields.Selection(
        [
            ("used", "Used"),
            ("currently_learning", "Currently Learning"),
            ("claimed", "Claimed"),
            ("interest_only", "Interest Only"),
            ("unclear", "Unclear"),
        ],
        string="Proficiency Evidence",
        required=True,
    )

    confirmed_by = fields.Many2one(
        "res.users",
        string="Confirmed By (HR)",
        required=True,
        readonly=True,
    )

    confirmation_date = fields.Datetime(
        string="Confirmation Date",
        required=True,
        readonly=True,
    )

    active = fields.Boolean(default=True)

    _sql_constraints = [
        (
            "unique_employee_skill",
            "UNIQUE(employee_id, skill_name)",
            "This employee already has this confirmed skill.",
        ),
        (
            "unique_source_proposal",
            "UNIQUE(source_proposal_id)",
            "A proposal can create only one confirmed skill record.",
        ),
    ]

    @api.constrains("skill_name")
    def _check_skill_name(self):
        for rec in self:
            if not rec.skill_name or not rec.skill_name.strip():
                raise ValidationError(
                    "Skill name cannot be empty."
                )
