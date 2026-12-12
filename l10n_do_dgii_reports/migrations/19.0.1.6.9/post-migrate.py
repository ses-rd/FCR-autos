import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

# Impuestos "18% Cost Good" y "18% Cost Serv." del plan de cuentas dominicano
COST_TAX_XMLIDS = ('tax_18_property_cost', 'tax_18_serv_cost')
TAX_FIELDS = ('invoiced_itbis', 'cost_itbis', 'advance_itbis', 'proportionality_tax')


def migrate(cr, version):
    """ITBIS llevado al costo: nuevo tipo DGII 'itbis_cost'.

    Los impuestos de ITBIS llevado al costo del plan de cuentas quedaban como
    'No deducible' y su ITBIS no salia en el 606 (ni como ITBIS facturado ni
    en la columna 16). Solo se cambian si siguen en 'none' o vacio; despues se
    recalculan los campos de impuestos de los asientos publicados que los usan.
    Otros impuestos de costo creados a mano se configuran en el impuesto.
    """
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    taxes = env['account.tax']
    for company in env['res.company'].search([]):
        for xmlid in COST_TAX_XMLIDS:
            tax = env.ref('account.%s_%s' % (company.id, xmlid), raise_if_not_found=False)
            if tax and tax._name == 'account.tax':
                taxes |= tax
    taxes = taxes.filtered(lambda t: t.l10n_do_tax_type in (False, 'none'))
    if not taxes:
        _logger.info("l10n_do_dgii_reports: ningun impuesto de ITBIS llevado al costo por configurar")
        return
    _logger.info("l10n_do_dgii_reports: impuestos 'none' -> 'itbis_cost': %s",
                 ', '.join('%s (%s)' % (t.name, t.company_id.name) for t in taxes))
    taxes.write({'l10n_do_tax_type': 'itbis_cost'})

    Move = env['account.move']
    moves = Move.search([('state', '=', 'posted'), ('line_ids.tax_line_id', 'in', taxes.ids)])
    if moves:
        for fname in TAX_FIELDS:
            env.add_to_compute(Move._fields[fname], moves)
        moves.flush_recordset(list(TAX_FIELDS))
    _logger.info("l10n_do_dgii_reports: ITBIS llevado al costo recalculado en %s asientos", len(moves))
