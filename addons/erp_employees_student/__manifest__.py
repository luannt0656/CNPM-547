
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
        'mail',
    ],

    'data': [
        'security/ir.model.access.csv',
        'views/hr_employee_transfer_views.xml',
    ],

    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}
