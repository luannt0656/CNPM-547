{
    'name': 'ERP Employees Student',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quy trÃ¬nh tiáº¿p nháº­n nhÃ¢n viÃªn má»›i (HR01-US04, US05, US06)',
    'depends': ['base', 'hr', 'hr_holidays', 'hr_skills'],
    'data': [
        'security/ir.model.access.csv',
        'security/hr_onboarding_security.xml',
        'views/hr_employee_onboarding_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
