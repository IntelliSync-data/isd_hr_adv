# -*- coding: utf-8 -*-
{
    'name': 'ISD HR Advanced',
    'version': '18.0.1.2.0',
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
* Connect Area: the area ID of the PhotoApp portal (for example 123). The app
  sends rates to the area link and they land in this department; the department
  name is added to the title ("Booth 01" becomes "Booth 01 - <department>")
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
