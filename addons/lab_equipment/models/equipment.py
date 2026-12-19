from odoo import api, fields, models
from odoo.exceptions import ValidationError


class LabEquipmentCategory(models.Model):
    _name = 'lab.equipment.category'
    _description = 'Lab Equipment Category'
    _order = 'name'

    name = fields.Char(string='Category Name', required=True)
    active = fields.Boolean(string='Active', default=True)
    equipment_ids = fields.One2many(
        comodel_name='lab.equipment',
        inverse_name='category_id',
        string='Equipment',
    )

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Category name must be unique!'),
    ]


class LabEquipment(models.Model):
    _name = 'lab.equipment'
    _description = 'Lab Equipment'
    _order = 'code, name'

    name = fields.Char(string='Equipment Name', required=True)
    code = fields.Char(string='Equipment Code', required=True)
    category_id = fields.Many2one(
        comodel_name='lab.equipment.category',
        string='Category',
        required=True,
        ondelete='restrict',
    )
    purchase_date = fields.Date(string='Purchase Date', default=fields.Date.context_today)
    quantity = fields.Integer(string='Quantity', default=1, required=True)
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        default=lambda self: self.env.ref('base.VND', raise_if_not_found=False) or self.env.company.currency_id,
        required=True,
    )
    unit_price = fields.Monetary(
        string='Unit Price',
        currency_field='currency_id',
        default=0.0,
        required=True,
    )
    total_value = fields.Monetary(
        string='Total Value',
        currency_field='currency_id',
        compute='_compute_total_value',
        store=True,
    )
    state = fields.Selection(
        selection=[
            ('available', 'Available'),
            ('in_use', 'In Use'),
            ('maintenance', 'Maintenance'),
        ],
        string='Status',
        default='available',
        required=True,
    )
    note = fields.Text(string='Notes')
    active = fields.Boolean(string='Active', default=True)

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'Equipment code must be unique!'),
    ]

    @api.constrains('quantity')
    def _check_quantity(self):
        for rec in self:
            if rec.quantity <= 0:
                raise ValidationError('Quantity must be greater than 0.')

    @api.constrains('unit_price')
    def _check_unit_price(self):
        for rec in self:
            if rec.unit_price < 0:
                raise ValidationError('Unit price cannot be negative.')

    @api.depends('quantity', 'unit_price')
    def _compute_total_value(self):
        for rec in self:
            rec.total_value = (rec.quantity or 0) * (rec.unit_price or 0.0)

    def action_start_use(self):
        for rec in self:
            rec.state = 'in_use'

    def action_maintenance(self):
        for rec in self:
            rec.state = 'maintenance'

    def action_available(self):
        for rec in self:
            rec.state = 'available'
