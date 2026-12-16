# -*- coding: utf-8 -*-
{
    'name': 'Mantenimiento - Notificación al reparar',
    'version': '18.0.1.0.0',
    'category': 'Maintenance',
    'summary': 'Notifica por correo al solicitante cuando su solicitud de mantenimiento pasa a la etapa Reparado',
    'description': """
Notificación por correo al pasar a «Reparado»
=============================================
* Campos solicitante (nombre/email) extraídos de la descripción del reclamo
  (tickets entrados por API como usuario public) con fallback al usuario
  creador real (tickets de website).
* Al cambiar stage_id a la etapa «Reparado» (es_AR / Repaired en_US) se envía
  un correo al solicitante con los datos del ticket.
* Un solo correo por ticket (flag repaired_notified); «Desechar» no notifica.
* Backfill de solicitantes existentes vía action_backfill_requester().
""",
    'author': 'DevMan',
    'license': 'LGPL-3',
    'depends': ['maintenance', 'maintenance_list_excel'],
    'data': [
        'data/mail_template.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
