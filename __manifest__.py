# -*- coding: utf-8 -*-
{
    'name': 'ISD HR Advanced',
    'version': '18.0.1.0.0',
    'category': 'ISD Modules',
    'summary': 'Extra features for the Employees app: department rates through an API',
    'description': """
ISD HR Advanced
===============
Adds features to the Employees app (it is not a separate app).

Department rates
----------------
* Tick "Rate" on a department to collect rates (title, description, score)
* Each department has its own API token: generate one or type your own
* Another website sends rates to the API link shown on the department
* The Rates button on the department lists them, with the average score
    """,
    'author': 'ISD Development Team',
    'website': 'https://intellisyncdata.com',
    'license': 'LGPL-3',
    'depends': ['hr'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_department_rate_views.xml',
        'views/hr_department_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
