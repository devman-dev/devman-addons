# -*- coding: utf-8 -*-
import re
from html import unescape

from odoo import api, fields, models


class MaintenanceRequest(models.Model):
    _inherit = 'maintenance.request'

    espacio = fields.Char(
        string='Espacio',
        readonly=True,
        copy=False,
        help='Espacio físico informado en el reclamo. Se extrae automáticamente de la descripción.',
    )
    campus = fields.Char(
        string='Campus',
        readonly=True,
        copy=False,
        help='Campus informado en el reclamo. Se extrae automáticamente de la descripción.',
    )
    edificio = fields.Char(
        string='Edificio',
        readonly=True,
        copy=False,
        help='Edificio informado en el reclamo. Se extrae automáticamente de la descripción.',
    )

    # ------------------------------------------------------------------
    # Parseo de la descripción HTML generada por el formulario de reclamos.
    # Formatos históricos soportados (tras quitar etiquetas HTML):
    #   Nuevo: "... Campus: X Edificio: Y Espacio: Z Nombreo: N Tipo: ..."
    #   Viejo: "... Campus: X Edificio: Y Aula: Z Numero: N Tipo: ..."
    # ------------------------------------------------------------------
    def _parse_ubicacion_descripcion(self, html):
        """Devuelve dict con campus/edificio/espacio encontrados en el HTML."""
        if not html:
            return {}
        # 1) Quitar etiquetas HTML
        text = re.sub(r'<[^>]+>', ' ', html)
        # 2) Convertir entidades HTML (&nbsp; etc.)
        text = unescape(text)
        # 3) Normalizar espacios
        text = re.sub(r'\s+', ' ', text).strip()
        if not text:
            return {}

        result = {}
        patterns = {
            'campus': r'(?i)campus\s*:\s*(.*?)(?=\s*edificio\s*:|\s*espacio\s*:|\s*aula\s*:|\s*tipo\s*:|$)',
            'edificio': r'(?i)edificio\s*:\s*(.*?)(?=\s*espacio\s*:|\s*aula\s*:|\s*tipo\s*:|$)',
            'espacio': r'(?i)(?:espacio|aula)\s*:\s*(.*?)(?=\s*nombreo\s*:|\s*numero\s*:|\s*tipo\s*:|\s*descripcion\s*:|$)',
        }
        for field_name, pattern in patterns.items():
            match = re.search(pattern, text)
            if match:
                value = match.group(1).strip()
                if value:
                    result[field_name] = value[:128]
        return result

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Si viene descripción y no mandaron los campos ya resueltos,
            # extraer campus/edificio/espacio automáticamente.
            if vals.get('description'):
                parsed = self._parse_ubicacion_descripcion(vals['description'])
                for key, value in parsed.items():
                    vals.setdefault(key, value)
        return super().create(vals_list)

    def action_backfill_ubicacion(self):
        """Rellena espacio/campus/edificio desde la descripción en registros
        existentes. Solo completa campos vacíos, no pisa datos existentes.
        Uso: env['maintenance.request'].action_backfill_ubicacion()
        """
        records = self.sudo().search([('description', '!=', False)])
        updated = 0
        for rec in records:
            parsed = rec._parse_ubicacion_descripcion(rec.description)
            vals = {k: v for k, v in parsed.items() if not rec[k]}
            if vals:
                rec.write(vals)
                updated += 1
        return updated
