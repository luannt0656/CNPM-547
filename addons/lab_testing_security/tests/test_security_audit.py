from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestLabSecurityAudit(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user_a = cls.env['res.users'].create({
            'name': 'Audit User A',
            'login': 'audit_user_a',
            'email': 'user_a@example.com',
            'group_ids': [(6, 0, [cls.env.ref('lab_testing_security.group_lab_audit_user').id])],
        })
        cls.user_b = cls.env['res.users'].create({
            'name': 'Audit User B',
            'login': 'audit_user_b',
            'email': 'user_b@example.com',
            'group_ids': [(6, 0, [cls.env.ref('lab_testing_security.group_lab_audit_user').id])],
        })
        cls.manager = cls.env['res.users'].create({
            'name': 'Audit Manager',
            'login': 'audit_manager',
            'email': 'manager@example.com',
            'group_ids': [(6, 0, [cls.env.ref('lab_testing_security.group_lab_audit_manager').id])],
        })

    def test_01_business_logic_and_constraints(self):
        """Test state transitions and budget validation."""
        record = self.env['lab.audit.record'].with_user(self.user_a).create({
            'name': 'Q1 Security Check',
            'budget': 5000.0,
            'owner_id': self.user_a.id,
        })
        self.assertEqual(record.state, 'draft')

        record.action_approve()
        self.assertEqual(record.state, 'approved')

        with self.assertRaises(UserError):
            record.action_cancel()

        with self.assertRaises(ValidationError):
            self.env['lab.audit.record'].with_user(self.user_a).create({
                'name': 'Invalid Budget',
                'budget': -100.0,
                'owner_id': self.user_a.id,
            })

    def test_02_access_rights_and_record_rules(self):
        """Test that regular users cannot edit others' records or delete any record."""
        record_a = self.env['lab.audit.record'].with_user(self.user_a).create({
            'name': 'User A Record',
            'budget': 1000.0,
            'owner_id': self.user_a.id,
        })

        record_as_b = record_a.with_user(self.user_b)
        self.assertEqual(record_as_b.name, 'User A Record')
        with self.assertRaises(AccessError):
            record_as_b.write({'name': 'Hacked by B'})

        with self.assertRaises(AccessError):
            record_a.unlink()

        record_as_mgr = record_a.with_user(self.manager)
        record_as_mgr.write({'name': 'Reviewed by Manager'})
        self.assertEqual(record_as_mgr.name, 'Reviewed by Manager')
        record_as_mgr.unlink()
