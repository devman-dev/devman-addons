# -*- coding: utf-8 -*-
import logging
import re
from html import unescape

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class MaintenanceRequest(models.Model):
    _inherit = 'maintenance.request'

    requester_name = fields.Char(
        string='Solicitante',
        readonly=True,
        copy=False,
        help='Nombre de quien reportó el ticket (extraído de la descripción o del usuario creador).',
    )
    requester_email = fields.Char(
        string='Email del solicitante',
        readonly=True,
        copy=False,
        help='Email de quien reportó el ticket. Se usa para notificar cuando el pedido pasa a Reparado.',
    )
    repaired_notified = fields.Boolean(
        string='Notificado reparado',
        copy=False,
        default=False,
        help='Indica que ya se envió el correo de notificación de reparación de este ticket.',
    )

    # ------------------------------------------------------------------
    # Parseo del solicitante desde la descripción HTML del reclamo
    # ------------------------------------------------------------------
    def _parse_requester_descripcion(self, html):
        """Devuelve dict con requester_name/requester_email hallados en el HTML."""
        if not html:
            return {}
        text = re.sub(r'<[^>]+>', ' ', html)
        text = unescape(text)
        text = re.sub(r'\s+', ' ', text).strip()
        if not text:
            return {}

        result = {}
        m = re.search(r'(?i)usuario\s*:\s*(.*?)(?=\s*email\s*:|\s*campus\s*:|$)', text)
        if m and m.group(1).strip():
            result['requester_name'] = m.group(1).strip()[:128]
        m = re.search(
            r'(?i)email\s*:\s*(.*?)(?=\s*campus\s*:|\s*edificio\s*:|\s*espacio\s*:'
            r'|\s*aula\s*:|\s*tipo\s*:|\s*descripcion\s*:|$)', text)
        if m and m.group(1).strip():
            result['requester_email'] = m.group(1).strip()[:128]
        return result

    def _requester_fallback_user(self):
        """Usuario creador real (descarta public/sin email) o None."""
        user = self.env.user
        if user.email and user.login not in ('public',):
            return user
        return None

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('description') and not vals.get('requester_email'):
                parsed = self._parse_requester_descripcion(vals['description'])
                for key, value in parsed.items():
                    vals.setdefault(key, value)
            if not vals.get('requester_email'):
                user = self._requester_fallback_user()
                if user:
                    vals.setdefault('requester_email', user.email)
                    vals.setdefault('requester_name', user.name)
        return super().create(vals_list)

    def action_backfill_requester(self):
        """Rellena requester_name/requester_email desde la descripción (o el
        usuario creador) en registros existentes. Solo completa campos vacíos.
        Uso: env['maintenance.request'].action_backfill_requester()
        """
        records = self.sudo().search([('description', '!=', False)])
        updated = 0
        for rec in records:
            parsed = rec._parse_requester_descripcion(rec.description)
            vals = {k: v for k, v in parsed.items() if not rec[k]}
            if not vals.get('requester_email') and not rec.requester_email:
                creator = rec.create_uid
                if creator and creator.email and creator.login not in ('public',):
                    vals['requester_email'] = creator.email
                    vals.setdefault('requester_name', creator.name)
            if vals:
                rec.write(vals)
                updated += 1
        return updated

    # ------------------------------------------------------------------
    # Notificación al pasar a «Reparado»
    # ------------------------------------------------------------------
    def _get_repaired_stage(self):
        """Etapa «Reparado» (es_AR) / «Repaired» (en_US). No usa done=True
        porque «Desechar» también cierra y no debe notificar."""
        stages = self.env['maintenance.stage'].search([('done', '=', True)])
        for stage in stages:
            if (stage.with_context(lang='es_AR').name == 'Reparado'
                    or stage.with_context(lang='en_US').name == 'Repaired'):
                return stage
        return self.env['maintenance.stage'].browse()

    def write(self, vals):
        old_stages = {rec.id: rec.stage_id.id for rec in self} if 'stage_id' in vals else {}
        res = super().write(vals)
        if 'stage_id' in vals:
            repaired = self._get_repaired_stage()
            if repaired:
                for rec in self:
                    if (rec.stage_id.id == repaired.id
                            and old_stages.get(rec.id) != repaired.id
                            and not rec.repaired_notified):
                        rec._send_repaired_notification()
        return res

    def _send_repaired_notification(self):
        self.ensure_one()
        email_to = self.requester_email or (
            self.create_uid.partner_id.email if self.create_uid else False)
        if not email_to:
            _logger.info(
                'maintenance_notify_repaired: solicitud %s sin email de solicitante; '
                'se marca notificada y no se envía correo.', self.id)
            self.repaired_notified = True
            return
        template = self.env.ref(
            'maintenance_notify_repaired.mail_template_request_repaired',
            raise_if_not_found=False)
        if not template:
            _logger.error('maintenance_notify_repaired: plantilla de correo no encontrada.')
            return
        try:
            template.send_mail(self.id, force_send=True, raise_exception=True)
            self.repaired_notified = True
            _logger.info(
                'maintenance_notify_repaired: solicitud %s notificada a %s.',
                self.id, email_to)
        except Exception as exc:  # no romper la operación de cambio de etapa
            _logger.error(
                'maintenance_notify_repaired: fallo al notificar solicitud %s a %s: %s',
                self.id, email_to, exc)
