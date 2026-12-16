# -*- coding: utf-8 -*-
{
    'name': 'Mantenimiento - Lista y Export a Excel',
    'version': '18.0.1.0.0',
    'category': 'Maintenance',
    'summary': 'Fecha de pedido/resolución, espacio/campus/edificio y columnas opcionales en la lista de solicitudes de mantenimiento',
    'description': """
Mejoras en la vista de lista de Solicitudes de Mantenimiento
=============================================================
* Fecha de Pedido (request_date) visible para todos los usuarios.
* Fecha de Resolución (close_date) agregada a la lista.
* Nuevos campos Espacio / Campus / Edificio, extraídos automáticamente
  de la descripción HTML generada por el formulario de reclamos
  (soporta formato nuevo "Espacio:" y formato viejo "Aula:").
* Backfill de registros existentes vía action_backfill_ubicacion().
* Resto de campos disponibles como columnas opcionales para la
  exportación a Excel (selector de columnas de la vista lista).
""",
    'author': 'DevMan',
    'website': '',
    'license': 'LGPL-3',
    'depends': ['maintenance'],
    'data': [
        'views/maintenance_request_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
