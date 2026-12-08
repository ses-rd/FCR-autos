import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Retenciones de ITBIS que la instalacion dejo como 'No deducible'.

    La configuracion por nombre tomaba "-30%" / "-100%" como exentos porque
    contienen "0%", y el 606 salia con ITBIS retenido en 0. Solo se corrigen
    impuestos negativos con ITBIS en el nombre y tipo DGII vacio o 'none';
    despues se recalcula el ITBIS retenido de los asientos publicados que los usan.
    """
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Tax = env['account.tax'].with_context(active_test=False)
    taxes = Tax.search([
        ('amount', '<', 0),
        ('l10n_do_tax_type', 'in', (False, 'none')),
    ]).filtered(lambda t: 'itbis' in (t.name or '').lower())
    if not taxes:
        _logger.info("l10n_do_dgii_reports: ninguna retencion de ITBIS por corregir")
        return
    _logger.info("l10n_do_dgii_reports: retenciones de ITBIS 'none' -> 'ritbis': %s",
                 ', '.join('%s (%s)' % (t.name, t.company_id.name) for t in taxes))
    taxes.write({'l10n_do_tax_type': 'ritbis'})

    Move = env['account.move']
    moves = Move.search([('state', '=', 'posted'), ('line_ids.tax_line_id', 'in', taxes.ids)])
    if moves:
        env.add_to_compute(Move._fields['withholding_itbis'], moves)
        moves.flush_recordset(['withholding_itbis'])
    _logger.info("l10n_do_dgii_reports: ITBIS retenido recalculado en %s asientos", len(moves))
