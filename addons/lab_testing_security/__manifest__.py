{
    'name': 'Lab Testing & Security',
    'version': '19.0.1.0.0',
    'summary': 'Security access rights, record rules, and automated tests for Chapter 12',
    'license': 'LGPL-3',
    'depends': ['base'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/project_task_audit_views.xml',
    ],
    'application': False,
    'installable': True,
}
