from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError

class TestOnboardingApproval(TransactionCase):
    def test_submit_and_approve(self):
        dept = self.env['hr.department'].create({'name': 'IT'})
        job = self.env['hr.job'].create({'name': 'Dev'})
        emp = self.env['hr.employee'].create({'name': 'Test 19', 'department_id': dept.id, 'job_id': job.id, 'parent_id': self.env.ref('base.user_admin').employee_id.id, 'employment_start_date': '2027-01-05'})
        with self.assertRaises(ValidationError):
            emp.action_submit_onboarding()
        emp.onboarding_doc_ids.write({'is_submitted': True})
        emp.action_submit_onboarding()
        self.assertEqual(emp.onboarding_review_state, 'submitted')
        emp.action_approve_onboarding()
        self.assertEqual(emp.onboarding_review_state, 'approved')
