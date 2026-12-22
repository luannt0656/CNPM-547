
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class HrEmployeeSkillProposal(models.Model):
    _name = "hr.employee.skill.proposal"
    _description = "AI Employee Skill Proposal"
    _order = "create_date desc, id desc"

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        ondelete="cascade",
        index=True,
    )

    # Extracted and normalized skill information
    mention = fields.Char(
        string="Extracted Mention",
        required=True,
    )
    canonical_name = fields.Char(
        string="Normalized Skill",
        required=True,
    )
    category = fields.Char(
        string="Skill Category",
        required=True,
    )

    # Source and evidence
    source_document_id = fields.Many2one(
        "ir.attachment",
        string="Source Document",
        ondelete="set null",
    )
    evidence_text = fields.Text(
        string="Evidence / Context",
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
        default="other",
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
        default="unclear",
    )
    source_page = fields.Integer(string="Source Page")
    evidence_start = fields.Integer(string="Evidence Start Offset")
    evidence_end = fields.Integer(string="Evidence End Offset")

    confidence = fields.Float(
        string="AI Confidence",
        digits=(5, 4),
        help="Model confidence between 0.0 and 1.0.",
    )
    model_version = fields.Char(string="AI Model Version")

    # Employee decision
    employee_decision = fields.Selection(
        [
            ("pending", "Pending"),
            ("confirmed", "Confirmed"),
            ("rejected", "Rejected"),
        ],
        string="Employee Decision",
        default="pending",
        required=True,
        copy=False,
    )
    employee_decision_date = fields.Datetime(
        string="Employee Decision Date",
        readonly=True,
        copy=False,
    )
    employee_rejection_reason = fields.Text(
        string="Employee Rejection Reason",
    )

    # HR decision
    hr_decision = fields.Selection(
        [
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        string="HR Decision",
        default="pending",
        required=True,
        copy=False,
    )
    hr_reviewer_id = fields.Many2one(
        "res.users",
        string="HR Reviewer",
        readonly=True,
        copy=False,
    )
    hr_decision_date = fields.Datetime(
        string="HR Decision Date",
        readonly=True,
        copy=False,
    )
    hr_rejection_reason = fields.Text(
        string="HR Rejection Reason",
    )

    state = fields.Selection(
        [
            ("employee_review", "Employee Review"),
            ("hr_review", "HR Review"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        string="Overall Status",
        compute="_compute_state",
        store=True,
    )

    employee_skill_id = fields.Many2one(
        "hr.employee.skill",
        string="Created Employee Skill",
        readonly=True,
        copy=False,
    )

    @api.depends("employee_decision", "hr_decision")
    def _compute_state(self):
        for rec in self:
            if (
                rec.employee_decision == "rejected"
                or rec.hr_decision == "rejected"
            ):
                rec.state = "rejected"
            elif rec.hr_decision == "approved":
                rec.state = "approved"
            elif rec.employee_decision == "confirmed":
                rec.state = "hr_review"
            else:
                rec.state = "employee_review"

    @api.constrains("confidence")
    def _check_confidence(self):
        for rec in self:
            if rec.confidence < 0 or rec.confidence > 1:
                raise ValidationError(
                    "AI confidence must be between 0 and 1."
                )

    @api.constrains("source_page", "evidence_start", "evidence_end")
    def _check_evidence_positions(self):
        for rec in self:
            if rec.source_page and rec.source_page < 1:
                raise ValidationError(
                    "Source page must be greater than zero."
                )

            if (
                rec.evidence_start
                and rec.evidence_end
                and rec.evidence_end < rec.evidence_start
            ):
                raise ValidationError(
                    "Evidence end offset cannot be before start offset."
                )

    def _check_employee_owner(self):
        for rec in self:
            if not rec.employee_id.user_id:
                raise UserError(
                    "This employee does not have a linked user account."
                )

            if rec.employee_id.user_id != self.env.user:
                raise UserError(
                    "You can only review your own skill proposals."
                )

    def _check_hr_manager(self):
        if not self.env.user.has_group("hr.group_hr_manager"):
            raise UserError(
                "Only authorized HR managers can make the final decision."
            )

    def action_employee_confirm(self):
        self._check_employee_owner()

        for rec in self:
            if rec.employee_decision != "pending":
                raise UserError(
                    "This proposal has already been reviewed by the employee."
                )

            rec.write({
                "employee_decision": "confirmed",
                "employee_decision_date": fields.Datetime.now(),
                "employee_rejection_reason": False,
            })

        return True

    def action_employee_reject(self, reason=None):
        self._check_employee_owner()

        if not reason or not reason.strip():
            raise UserError(
                "Please provide a reason for rejecting this skill."
            )

        for rec in self:
            if rec.employee_decision != "pending":
                raise UserError(
                    "This proposal has already been reviewed by the employee."
                )

            rec.write({
                "employee_decision": "rejected",
                "employee_decision_date": fields.Datetime.now(),
                "employee_rejection_reason": reason.strip(),
            })

        return True

    def action_hr_approve(self):
        self._check_hr_manager()

        for rec in self:
            if rec.employee_decision != "confirmed":
                raise UserError(
                    "The employee must confirm the skill before HR approval."
                )

            if rec.hr_decision != "pending":
                raise UserError(
                    "This proposal has already received an HR decision."
                )

            if not rec.employee_skill_id:
                skill = self.env["hr.employee.skill"].sudo().create({
                    "employee_id": rec.employee_id.id,
                    "skill_name": rec.canonical_name,
                    "category": rec.category,
                    "source_proposal_id": rec.id,
                    "source_document_id": rec.source_document_id.id,
                    "evidence_text": rec.evidence_text,
                    "context_type": rec.context_type,
                    "proficiency_evidence": rec.proficiency_evidence,
                    "confirmed_by": self.env.user.id,
                    "confirmation_date": fields.Datetime.now(),
                })
                rec.sudo().write({
                    "employee_skill_id": skill.id,
                })

            rec.write({
                "hr_decision": "approved",
                "hr_reviewer_id": self.env.user.id,
                "hr_decision_date": fields.Datetime.now(),
                "hr_rejection_reason": False,
            })

        return True

    def action_hr_reject(self, reason=None):
        self._check_hr_manager()

        if not reason or not reason.strip():
            raise UserError(
                "Please provide a reason for rejecting this proposal."
            )

        for rec in self:
            if rec.employee_decision != "confirmed":
                raise UserError(
                    "Only employee-confirmed proposals can be reviewed by HR."
                )

            if rec.hr_decision != "pending":
                raise UserError(
                    "This proposal has already received an HR decision."
                )

            rec.write({
                "hr_decision": "rejected",
                "hr_reviewer_id": self.env.user.id,
                "hr_decision_date": fields.Datetime.now(),
                "hr_rejection_reason": reason.strip(),
            })

        return True
