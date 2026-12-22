
{
    'name': 'ERP Employees Student',
    'version': '19.0.1.0.0',
    'category': 'Human Resources/Employees',
    'summary': 'Custom employee management and HR workflows',

    'depends': [
        'base',
        'hr',
        'hr_holidays',
        'hr_skills',
    ],

      'data': [
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        'views/ai_proposal_views.xml',
    ],


    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}
