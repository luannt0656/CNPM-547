{
    'name': 'ERP Employees Student',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quan ly hop dong, nghi phep va ban giao nghi viec (CNPM-547)',
    'depends': ['hr', 'hr_holidays'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_views.xml',
    ],
    'installable': True,
    'license': 'LGPL-3',
}
