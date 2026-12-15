{
    'name': 'Lab Equipment',
    'version': '19.0.1.0.0',
    'category': 'Inventory/Equipment',
    'summary': 'Manage laboratory equipment, categories, status, and total value',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'data/category_data.xml',
        'views/equipment_views.xml',
    ],
    'application': True,
    'installable': True,
    'license': 'LGPL-3',
}
