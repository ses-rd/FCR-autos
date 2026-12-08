import logging

from odoo import SUPERUSER_ID, api
from odoo.tools import parse_version

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Solo al venir de 19.0.1.5.x (sin IR-17).

    * Casilla y monto imponible IR-17 en las facturas de compra publicadas con
      retencion ISR / pagos al exterior, o con NCF del exterior (B17 / E47).
    * Las facturas con impuestos 'rext' (pagos al exterior) ahora cuentan en la
      retencion ISR del 606: se recalculan esos dos campos solo en ellas.
    """
    if not version or parse_version(version) >= parse_version('19.0.1.6.0'):
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Move = env['account.move']
    Tax = env['account.tax'].with_context(active_test=False)

    isr_taxes = Tax.search([('l10n_do_tax_type', 'in', ('isr', 'rext'))])
    rext_taxes = isr_taxes.filtered(lambda t: t.l10n_do_tax_type == 'rext')
    bills = [('move_type', 'in', ('in_invoice', 'in_refund')), ('state', '=', 'posted')]

    if rext_taxes:
        rext_moves = Move.search(bills + [('line_ids.tax_line_id', 'in', rext_taxes.ids)])
        if rext_moves:
            env.add_to_compute(Move._fields['income_withholding'], rext_moves)
            env.add_to_compute(Move._fields['isr_withholding_type'], rext_moves)
            rext_moves.flush_recordset(['income_withholding', 'isr_withholding_type'])
        _logger.info("l10n_do_dgii_reports: retencion ISR recalculada en %s facturas con 'rext'", len(rext_moves))

    exterior = ('l10n_latam_document_type_id.doc_code_prefix', 'in', ('B17', 'E47'))
    domain = bills + ['|', exterior]
    if isr_taxes:
        domain += [('line_ids.tax_line_id', 'in', isr_taxes.ids)]
    else:
        domain = bills + [exterior]
    moves = Move.search(domain)
    if moves:
        env.add_to_compute(Move._fields['ir17_box'], moves)
        env.add_to_compute(Move._fields['ir17_taxable_amount'], moves)
        moves.flush_recordset(['ir17_box', 'ir17_taxable_amount'])
    _logger.info("l10n_do_dgii_reports: casilla IR-17 calculada en %s facturas de compra", len(moves))
