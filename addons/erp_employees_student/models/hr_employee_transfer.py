
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class HrEmployeeTransfer(models.Model):
    _name = "hr.employee.transfer"
    _inherit = ["mail.thread"]
    _description = "Employee Transfer Request"
    _order = "create_date desc"

    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )

    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        ondelete="restrict",
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="employee_id.company_id",
        store=True,
        readonly=True,
    )

    change_type = fields.Selection(
        [
            ("department", "Department"),
            ("position", "Position"),
            ("manager", "Manager"),
            ("multiple", "Multiple Changes"),
        ],
        string="Change Type",
        required=True,
        default="department",
    )

    # Existing employee information
    old_department_id = fields.Many2one(
        "hr.department",
        string="Current Department",
        readonly=True,
    )

    old_job_id = fields.Many2one(
        "hr.job",
        string="Current Position",
        readonly=True,
    )

    old_manager_id = fields.Many2one(
        "hr.employee",
        string="Current Manager",
        readonly=True,
    )

    # Proposed employee information
    new_department_id = fields.Many2one(
        "hr.department",
        string="New Department",
    )

    new_job_id = fields.Many2one(
        "hr.job",
        string="New Position",
    )

    new_manager_id = fields.Many2one(
        "hr.employee",
        string="New Manager",
    )

    effective_date = fields.Date(
        string="Effective Date",
        required=True,
    )

    reason = fields.Text(
        string="Reason for Transfer",
        required=True,
    )

    attachment_ids = fields.Many2many(
        "ir.attachment",
        "hr_employee_transfer_attachment_rel",
        "transfer_id",
        "attachment_id",
        string="Supporting Documents",
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True,
    )

    approved_by = fields.Many2one(
        "res.users",
        string="Approved By",
        readonly=True,
        copy=False,
    )

    approved_date = fields.Datetime(
        string="Approval Date",
        readonly=True,
        copy=False,
    )

    approval_comment = fields.Text(
        string="Approval Comment",
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            employee = self.env["hr.employee"].browse(
                vals.get("employee_id")
            )

            if employee.exists():
                vals.setdefault(
                    "old_department_id",
                    employee.department_id.id,
                )
                vals.setdefault(
                    "old_job_id",
                    employee.job_id.id,
                )
                vals.setdefault(
                    "old_manager_id",
                    employee.parent_id.id,
                )

        return super().create(vals_list)

    @api.constrains("employee_id", "new_manager_id")
    def _check_manager(self):
        for record in self:
            if (
                record.employee_id
                and record.new_manager_id
                and record.employee_id == record.new_manager_id
            ):
                raise ValidationError(
                    _("An employee cannot be their own manager.")
                )

    def action_submit(self):
        for record in self:
            if record.state != "draft":
                raise UserError(
                    _("Only draft requests can be submitted.")
                )

            has_department = (
                record.new_department_id
                and record.new_department_id != record.old_department_id
            )
            has_position = (
                record.new_job_id
                and record.new_job_id != record.old_job_id
            )
            has_manager = (
                record.new_manager_id
                and record.new_manager_id != record.old_manager_id
            )

            if record.change_type == "department" and not has_department:
                raise UserError(
                    _("Please select a different department.")
                )

            if record.change_type == "position" and not has_position:
                raise UserError(
                    _("Please select a different position.")
                )

            if record.change_type == "manager" and not has_manager:
                raise UserError(
                    _("Please select a different manager.")
                )

            if record.change_type == "multiple":
                if not (has_department or has_position or has_manager):
                    raise UserError(
                        _("Please provide at least one proposed change.")
                    )

            record.state = "submitted"

    def action_approve(self):
        if not self.env.user.has_group("hr.group_hr_manager"):
            raise UserError(
                _("Only HR Managers can approve transfer requests.")
            )

        for record in self:
            if record.state != "submitted":
                raise UserError(
                    _("Only submitted requests can be approved.")
                )

            if record.effective_date < fields.Date.today():
                raise UserError(
                    _("Past-dated transfers are not supported yet.")
                )

            employee = record.employee_id

            # Only block manager changes when a manager change
            # is actually included in the transfer request.
            if (
                record.change_type in ("manager", "multiple")
                and record.new_manager_id
                and record.new_manager_id != record.old_manager_id
            ):
                raise UserError(
                    _(
                        "Manager changes cannot be applied automatically yet. "
                        "They require a separate effective-dated history mechanism."
                    )
                )

            version_values = {
                "date_version": record.effective_date,
            }

            # Include only the assignments that are actually changing.
            if (
                record.new_department_id
                and record.new_department_id != record.old_department_id
            ):
                version_values["department_id"] = (
                    record.new_department_id.id
                )

            if (
                record.new_job_id
                and record.new_job_id != record.old_job_id
            ):
                version_values["job_id"] = record.new_job_id.id

            if len(version_values) == 1:
                raise UserError(
                    _("There are no department or position changes to apply.")
                )

            # Avoid overwriting an existing version on the same date.
            existing_version = employee.version_ids.filtered(
                lambda version: version.date_version == record.effective_date
            )

            if existing_version:
                raise UserError(
                    _(
                        "This employee already has a version for the selected "
                        "effective date. Please review the existing history "
                        "before approving this request."
                    )
                )

            # Create a native Odoo employee version.
            employee.create_version(version_values)

            # Record approval after successfully creating the version.
            record.write({
                "state": "approved",
                "approved_by": self.env.user.id,
                "approved_date": fields.Datetime.now(),
            })

    def action_reject(self):
        for record in self:
            if record.state != "submitted":
                raise UserError(
                    _("Only submitted requests can be rejected.")
                )

            record.state = "rejected"

    def action_cancel(self):
        for record in self:
            if record.state not in ("draft", "submitted"):
                raise UserError(
                    _("Only draft or submitted requests can be cancelled.")
                )

            record.state = "cancelled"
